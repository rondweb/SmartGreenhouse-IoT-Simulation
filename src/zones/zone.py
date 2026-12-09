from __future__ import annotations

import json
import math
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from actuators.actuator import Actuator
from canonical_payload import (
    build_payload,
    default_actuators,
    default_device,
    default_quality_flags,
    default_telemetry,
)
from sensors.sensor import Sensor
from stategraph.nodes import register_zone_state
from weather_provider import WeatherProvider, WeatherSnapshot


class Zone:
    """Leaftix zone: BioStick-equipped microgreens cell with full agronomic
    model, circadian cycle, canonical MQTT telemetry, and bidirectional
    actuator control (local_rules | gaiaos_controlled)."""

    # ------------------------------------------------------------------ init
    def __init__(
        self,
        name: str,
        zone_id: str,
        tenant_id: str,
        site_id: str,
        device_id: str,
        crop_profile: str,
        firmware_version: str,
        sensors: List[Sensor],
        actuators: List[Actuator],
        neighbors: List[str],
        rssi_dbm: int = -62,
        battery_pct: float = 94.5,
    ):
        # Device / topology metadata
        self.name = name
        self.zone_id = zone_id
        self.tenant_id = tenant_id
        self.site_id = site_id
        self.device_id = device_id
        self.crop_profile = crop_profile
        self.firmware_version = firmware_version
        self.rssi_dbm = rssi_dbm
        self.battery_pct = battery_pct
        self.neighbors = list(neighbors)

        # Sensor / actuator dictionaries
        self.sensors: Dict[str, Sensor] = {s.get_sensortype(): s for s in sensors}
        self.actuators: Dict[str, Actuator] = {
            a.get_actuatortype(): a for a in actuators
        }

        # Simulation clock & control mode
        self.simulated_ts: datetime = datetime.now(timezone.utc).replace(
            hour=6, minute=0, second=0, microsecond=0
        )
        self.time_scale: float = 1.0
        self.mode: str = "local_rules"

        # Actuator command overrides (gaiaos_controlled mode)
        self._cmd_ventilation: Optional[bool] = None
        self._cmd_irrigation: Optional[bool] = None
        self._cmd_curtain: Optional[int] = None

        # Weather provider
        self.weather: WeatherProvider = WeatherProvider(
            mode="synthetic", profile="mediterranean"
        )

        # Fault injector (set externally by scenario runner)
        self.fault_injector = None

        # State history (simple lists, mirroring original design)
        self.state: Dict[str, List[float]] = {}
        for s in sensors:
            self.state[s.get_sensortype()] = []

        # Substrate moisture initial state (virtual sensor)
        sm = self.sensors.get("substrate_moisture")
        self.substrate_moisture_pct = sm.get_state() if sm else 65.0

        # Env coefficients (merged from sensor configs + agronomic defaults)
        self.env: Dict[str, float] = {}
        self._build_env()

        # Last derived values (computed by physics step)
        self._last_derived: Dict[str, Any] = default_telemetry()

        # Last actuator ack
        self._last_ack: Optional[Dict[str, Any]] = None

        # Scenario id (set by main loop)
        self._current_scenario_id: str = "nominal"

        # LangGraph reference (set externally)
        self._graph = None
        self._graph_config = None

    # -------------------------------------------------------------- env
    def _build_env(self):
        """Merge agronomic coefficients from sensor configs."""
        self.env = {
            # Thermal
            "k_temp": 0.4,
            "k_fan": 0.02,
            "act_threshold_temp": 30.0,
            "min_temp": 18.0,
            "max_temp": 32.0,
            # Humidity
            "evap_coeff": 0.10,
            "evap_offset": 1.5,
            "act_threshold_humidity": 60.0,
            "min_hum": 50.0,
            "max_hum": 80.0,
            # CO2 / air
            "min_ppm": 400.0,
            "max_ppm": 1300.0,
            "k_air": 0.03,
            "k_fan_air": 0.015,
            "act_threshold_air": 900.0,
            # Energy
            "idle_power": 6.3,
            "power_rating_vent": 8.0,
            "power_rating_pump": 12.0,
            # Agronomic
            "ppfd_per_klux": 18.0,
            "leaf_temp_coeff": 0.15,
            "transpiration_coeff": 0.05,
            "substrate_drain_coeff": 0.02,
            "substrate_evap_coeff": 0.01,
            "pump_moisture_gain": 15.0,
            "vent_rh_reduction": 4.0,
            "vent_co2_reduction": 30.0,
            "vent_temp_coeff": 0.25,
            "circadian_temp_amplitude": 5.0,
            "circadian_rh_amplitude": 12.0,
        }
        # Override from actual sensor configs if present
        for stype, sensor in self.sensors.items():
            sd = sensor.to_dict()
            for key in (
                "k",
                "k_fan",
                "act_threshold",
                "min_temp",
                "max_temp",
                "evap_coeff",
                "evap_offset",
                "pump_gain",
                "min_hum",
                "max_hum",
                "min_ppm",
                "max_ppm",
                "k_fan_air",
                "act_threshold_air",
                "idle_power",
            ):
                if key in sd:
                    self.env[key] = sd[key]
        # Actuator power ratings
        for atype, actuator in self.actuators.items():
            ad = actuator.to_dict()
            if "power_rating" in ad:
                self.env[f"power_rating_{atype}"] = ad["power_rating"]

    # -------------------------------------------------------------- graph
    def set_graph(self, graph, config):
        self._graph = graph
        self._graph_config = config

    # -------------------------------------------------------------- time / clock
    def advance_time(self, cycle_seconds: float) -> None:
        self.simulated_ts += timedelta(seconds=cycle_seconds * self.time_scale)

    # -------------------------------------------------------------- circadian
    def apply_circadian_cycle(self) -> Dict[str, float]:
        hour = (
            self.simulated_ts.hour
            + self.simulated_ts.minute / 60.0
            + self.simulated_ts.second / 3600.0
        )
        env = self.env
        photoperiod_h = 16.0
        light_start = 6.0
        light_end = light_start + photoperiod_h

        if light_start <= hour < light_end:
            phase = (hour - light_start) / photoperiod_h
            light_klux = 20.0 * math.sin(math.pi * phase)
        else:
            light_klux = 0.0

        temp_base = 22.0
        temp_amp = env.get("circadian_temp_amplitude", 5.0)
        temp_cycle = math.sin(2 * math.pi * (hour - 4.0) / 24.0)
        air_temp_target = temp_base + temp_amp * temp_cycle

        rh_base = 65.0
        rh_amp = env.get("circadian_rh_amplitude", 12.0)
        rh_cycle = math.sin(2 * math.pi * (hour - 16.0) / 24.0)
        rh_target = max(20.0, min(100.0, rh_base + rh_amp * rh_cycle))

        self.env["light_klux_target"] = light_klux
        self.env["air_temp_target"] = air_temp_target
        self.env["rh_target"] = rh_target

        return {
            "light_klux": light_klux,
            "air_temp_target": air_temp_target,
            "rh_target": rh_target,
            "hour": hour,
        }

    # -------------------------------------------------------------- weather
    def apply_external_weather(self, weather: WeatherSnapshot) -> None:
        self.env["external_temp_c"] = weather.temp_c
        self.env["external_rh_pct"] = weather.rh_pct
        self.env["external_co2_ppm"] = weather.co2_ppm

    # -------------------------------------------------------------- actuators
    def apply_actuator_command(self, command: Dict[str, Any]) -> None:
        if self.mode != "gaiaos_controlled":
            return
        if "ventilation_on" in command:
            self._cmd_ventilation = bool(command["ventilation_on"])
        if "irrigation_pump_on" in command:
            self._cmd_irrigation = bool(command["irrigation_pump_on"])
        if "curtain_pct" in command:
            self._cmd_curtain = int(command["curtain_pct"])

    def _get_actuator_states(self) -> Dict[str, Any]:
        vent = self.actuators["vent"].actuator_type.is_on()
        pump = self.actuators["pump"].actuator_type.is_on()
        curtain = self.actuators["curtain"].actuator_type.pct

        if self.mode == "gaiaos_controlled":
            if self._cmd_ventilation is not None:
                vent = self._cmd_ventilation
                self.actuators["vent"].actuator_type.powered = vent
            if self._cmd_irrigation is not None:
                pump = self._cmd_irrigation
                self.actuators["pump"].actuator_type.powered = pump
            if self._cmd_curtain is not None:
                curtain = self._cmd_curtain
                self.actuators["curtain"].actuator_type.pct = curtain

        return {
            "ventilation_on": vent,
            "irrigation_pump_on": pump,
            "curtain_pct": curtain,
        }

    def clear_commands(self) -> None:
        self._cmd_ventilation = None
        self._cmd_irrigation = None
        self._cmd_curtain = None

    # -------------------------------------------------------------- physics step
    def step(
        self, cycle_seconds: float, mqtt_manager=None, scenario_id: str = "nominal"
    ) -> Dict[str, Any]:
        self.advance_time(cycle_seconds)
        circadian = self.apply_circadian_cycle()
        self.env["light_klux"] = circadian["light_klux"]

        weather = self.weather.get_weather(self.simulated_ts)
        self.apply_external_weather(weather)

        # Run LangGraph
        graph_state = self._run_graph(circadian, weather)

        # Compute derived agronomic variables
        self._compute_derived(graph_state)

        # Apply faults
        telemetry = dict(self._last_derived)
        if self.fault_injector is not None:
            self.fault_injector.apply_to_telemetry(telemetry)
            actuator_states = self._get_actuator_states()
            self.fault_injector.apply_to_actuators(actuator_states)
        else:
            actuator_states = self._get_actuator_states()

        self.clear_commands()
        self._last_publish_ts = self.simulated_ts

        # Register state for passive diffusion neighbor lookups
        register_zone_state(
            self.zone_id,
            {
                "air_temp_c": self._last_derived.get("air_temp_c", 22.0),
                "relative_humidity_pct": self._last_derived.get(
                    "relative_humidity_pct", 65.0
                ),
                "co2_ppm": self._last_derived.get("co2_ppm", 600.0),
            },
        )

        return {
            "telemetry": telemetry,
            "actuators": actuator_states,
            "weather": {
                "temp_c": weather.temp_c,
                "rh_pct": weather.rh_pct,
                "co2_ppm": weather.co2_ppm,
            },
        }

    def _run_graph(
        self, circadian: Dict[str, float], weather: WeatherSnapshot
    ) -> Dict[str, Any]:
        """Invoke the LangGraph physics for this zone."""
        if self._graph is None:
            return {}

        from stategraph.connection.route_sensor_data import initialized_states

        thread_id = self.zone_id
        config = {"configurable": {"thread_id": thread_id}}

        # Build initial state from zone metadata
        initial_state = {
            "zone": self.name,
            "zone_id": self.zone_id,
            "tenant_id": self.tenant_id,
            "site_id": self.site_id,
            "device_id": self.device_id,
            "crop_profile": self.crop_profile,
            "scenario_id": self._current_scenario_id,
            "mode": self.mode,
            "time_scale": self.time_scale,
            "simulated_ts": self.simulated_ts,
            "timestamp": self.simulated_ts.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z",
            "light_klux": circadian["light_klux"],
            "light_delta": 0.0,
            "ppfd_umol_m2_s": self.env.get("ppfd_per_klux", 18.0)
            * circadian["light_klux"],
            "air_temp_c": (
                self.state.get("thermometer", [22.0])[-1]
                if self.state.get("thermometer")
                else 22.0
            ),
            "delta_temp": 0.0,
            "leaf_temp_c": 22.0,
            "co2_ppm": (
                self.state.get("air_quality", [650.0])[-1]
                if self.state.get("air_quality")
                else 650.0
            ),
            "relative_humidity_pct": (
                self.state.get("humidity", [65.0])[-1]
                if self.state.get("humidity")
                else 65.0
            ),
            "substrate_moisture_pct": self.substrate_moisture_pct,
            "evaporation_rate": 0.0,
            "dew_point_c": 12.0,
            "vpd_kpa": 0.8,
            "energy_wh": 6.3,
            "ventilation_on": self.actuators["vent"].actuator_type.is_on(),
            "irrigation_pump_on": self.actuators["pump"].actuator_type.is_on(),
            "curtain_pct": self.actuators["curtain"].actuator_type.pct,
            "external_temp_c": weather.temp_c,
            "external_rh_pct": weather.rh_pct,
            "external_co2_ppm": weather.co2_ppm,
            "neighbors": self.neighbors,
            "env": self.env,
            "steps": [],
            "events": [],
            "payload": 0.0,
            "type": "",
            "quality_flags": {"is_interpolated": False, "sensor_fault": None},
            "is_interpolated": False,
            "sensor_fault": None,
        }

        # Merge with any persisted state
        if (
            thread_id in initialized_states
            and initialized_states[thread_id] is not None
        ):
            prev = initialized_states[thread_id]
            for k, v in initial_state.items():
                if k not in prev or prev[k] in (None, "", 0.0, 0, [], {}):
                    prev[k] = v
            initial_state = prev
        initialized_states[thread_id] = initial_state

        # Invoke graph
        try:
            result = self._graph.invoke(
                initial_state, self._graph_config, stream_mode="values"
            )
        except Exception as e:
            print(f"[GRAPH] invoke error for {self.zone_id}: {e}")
            result = initial_state

        return dict(result)

    # -------------------------------------------------------------- derived
    def _compute_derived(self, graph_result: Dict[str, Any]) -> None:
        air_temp = graph_result.get(
            "air_temp_c",
            (
                self.state.get("thermometer", [22.0])[-1]
                if self.state.get("thermometer")
                else 22.0
            ),
        )
        rh = graph_result.get(
            "relative_humidity_pct",
            (
                self.state.get("humidity", [65.0])[-1]
                if self.state.get("humidity")
                else 65.0
            ),
        )
        light_klux = graph_result.get("light_klux", self.env.get("light_klux", 10.0))
        co2 = graph_result.get(
            "co2_ppm",
            (
                self.state.get("air_quality", [650.0])[-1]
                if self.state.get("air_quality")
                else 650.0
            ),
        )
        substrate = graph_result.get(
            "substrate_moisture_pct", self.substrate_moisture_pct
        )
        ventilation = graph_result.get(
            "ventilation_on", self.actuators["vent"].actuator_type.is_on()
        )
        pump = graph_result.get(
            "irrigation_pump_on", self.actuators["pump"].actuator_type.is_on()
        )
        curtain = graph_result.get(
            "curtain_pct", self.actuators["curtain"].actuator_type.pct
        )

        env = self.env
        ppfd_per_klux = env.get("ppfd_per_klux", 18.0)
        ppfd = light_klux * ppfd_per_klux

        leaf_coeff = env.get("leaf_temp_coeff", 0.15)
        transp_coeff = env.get("transpiration_coeff", 0.05)
        radiative_gain = light_klux * leaf_coeff
        evaporative_cooling = 0.0
        if light_klux > 0 and substrate > 30.0:
            evaporative_cooling = light_klux * transp_coeff
        leaf_temp = air_temp + radiative_gain - evaporative_cooling
        if light_klux == 0:
            leaf_temp = air_temp

        dew_point = self._magnus_tetens_dew_point(air_temp, rh)
        svp_leaf = self._saturation_vapor_pressure(leaf_temp)
        svp_air = self._saturation_vapor_pressure(air_temp)
        actual_vp = svp_air * (rh / 100.0)
        vpd = max(0.0, svp_leaf - actual_vp)

        energy = env.get("idle_power", 6.3)
        if ventilation:
            energy += env.get("power_rating_vent", 8.0)
        if pump:
            energy += env.get("power_rating_pump", 12.0)
        if curtain > 0:
            energy += 2.0 * (curtain / 100.0)

        # Update history
        self.state.setdefault("thermometer", []).append(air_temp)
        self.state.setdefault("humidity", []).append(rh)
        self.state.setdefault("air_quality", []).append(co2)
        self.state.setdefault("light", []).append(light_klux)
        self.state.setdefault("energy_consume", []).append(energy)

        # Update substrate moisture
        self._update_substrate_moisture(pump, ventilation, rh, air_temp)

        self._last_derived = {
            "air_temp_c": round(air_temp, 2),
            "leaf_temp_c": round(leaf_temp, 2),
            "relative_humidity_pct": round(rh, 2),
            "substrate_moisture_pct": round(self.substrate_moisture_pct, 2),
            "vpd_kpa": round(vpd, 3),
            "dew_point_c": round(dew_point, 2),
            "co2_ppm": round(co2, 1),
            "light_klux": round(light_klux, 2),
            "ppfd_umol_m2_s": round(ppfd, 1),
            "energy_wh": round(energy, 2),
        }
        # Actuator states stored separately
        self._last_actuators = {
            "ventilation_on": bool(ventilation),
            "irrigation_pump_on": bool(pump),
            "curtain_pct": int(curtain),
        }

    def _update_substrate_moisture(
        self, pump_on: bool, vent_on: bool, rh: float, temp: float
    ) -> None:
        env = self.env
        drain = env.get("substrate_drain_coeff", 0.02)
        evap_coeff = env.get("substrate_evap_coeff", 0.01)
        pump_gain = env.get("pump_moisture_gain", 15.0)

        moisture = self.substrate_moisture_pct
        moisture -= moisture * drain
        et_loss = evap_coeff * temp * (1.0 + 0.5 * (100.0 - rh) / 100.0)
        if vent_on:
            et_loss *= 1.5
        moisture -= et_loss
        if pump_on:
            moisture += pump_gain
        self.substrate_moisture_pct = max(0.0, min(100.0, moisture))
        sm = self.sensors.get("substrate_moisture")
        if sm:
            sm.receive_data(self.substrate_moisture_pct)

    @staticmethod
    def _saturation_vapor_pressure(temp_c: float) -> float:
        return 0.61078 * math.exp((17.27 * temp_c) / (temp_c + 237.3))

    @staticmethod
    def _magnus_tetens_dew_point(air_temp_c: float, rh_pct: float) -> float:
        svp = Zone._saturation_vapor_pressure(air_temp_c)
        actual_vp = svp * (rh_pct / 100.0)
        if actual_vp <= 0:
            return air_temp_c - 20.0
        return (237.3 * math.log(actual_vp / 0.61078)) / (
            17.27 - math.log(actual_vp / 0.61078)
        )

    # -------------------------------------------------------------- telemetry
    def publish_telemetry(self, mqtt_manager, scenario_id: str = "nominal") -> None:
        topic = f"leaftix/{self.tenant_id}/{self.site_id}/{self.zone_id}/telemetry"
        device = default_device(
            device_id=self.device_id,
            zone_id=self.zone_id,
            crop_profile=self.crop_profile,
            firmware_version=self.firmware_version,
            rssi_dbm=self.rssi_dbm,
            battery_pct=self.battery_pct,
        )
        payload = build_payload(
            scenario_id=scenario_id,
            device=device,
            timestamp=self.simulated_ts,
            telemetry=self._last_derived,
            actuators=(
                self._last_actuators
                if hasattr(self, "_last_actuators")
                else self._get_actuator_states()
            ),
            quality_flags=default_quality_flags(),
        )
        mqtt_manager.publish(topic, json.dumps(payload))

    def publish_status(self, mqtt_manager) -> None:
        topic = f"leaftix/{self.tenant_id}/{self.site_id}/{self.zone_id}/status"
        status = {
            "schema_version": "1.0.0",
            "source": "simulator",
            "device_id": self.device_id,
            "zone_id": self.zone_id,
            "online": True,
            "timestamp": self.simulated_ts.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z",
            "rssi_dbm": self.rssi_dbm,
            "battery_pct": self.battery_pct,
            "mode": self.mode,
            "scenario_id": self._current_scenario_id,
        }
        mqtt_manager.publish(topic, json.dumps(status))

    def publish_ack(
        self, mqtt_manager, command: Dict[str, Any], accepted: bool = True
    ) -> None:
        topic = f"leaftix/{self.tenant_id}/{self.site_id}/{self.zone_id}/actuators/ack"
        ack = {
            "schema_version": "1.0.0",
            "source": "simulator",
            "device_id": self.device_id,
            "zone_id": self.zone_id,
            "command": command,
            "accepted": accepted,
            "timestamp": self.simulated_ts.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z",
            "actuators": self._get_actuator_states(),
        }
        mqtt_manager.publish(topic, json.dumps(ack))

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "zone_id": self.zone_id,
            "tenant_id": self.tenant_id,
            "site_id": self.site_id,
            "device_id": self.device_id,
            "crop_profile": self.crop_profile,
            "firmware_version": self.firmware_version,
            "rssi_dbm": self.rssi_dbm,
            "battery_pct": self.battery_pct,
            "mode": self.mode,
            "time_scale": self.time_scale,
            "neighbors": self.neighbors,
            "sensors": {sn: s.to_dict() for sn, s in self.sensors.items()},
            "actuators": {an: a.to_dict() for an, a in self.actuators.items()},
            "substratemoisture_pct": self.substrate_moisture_pct,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Zone":
        from actuators.actuator import Actuator
        from factories.actuator_factory import ACTUATOR_REGISTRY
        from factories.sensor_factory import SENSOR_REGISTRY
        from sensors.sensor import Sensor

        sensors = [
            Sensor(SENSOR_REGISTRY[s["sensor_type"]].from_dict(s["state"]))
            for s in data["sensors"].values()
        ]
        actuators = [
            Actuator(ACTUATOR_REGISTRY[a["actuator_type"]].from_dict(a["state"]))
            for a in data["actuators"].values()
        ]

        return cls(
            name=data["name"],
            zone_id=data.get("zone_id", data["name"]),
            tenant_id=data.get("tenant_id", "leaftix"),
            site_id=data.get("site_id", "gaia-farm-01"),
            device_id=data.get("device_id", f"biostick-sim-{data['name']}-01"),
            crop_profile=data.get("crop_profile", "microgreens_sunflower"),
            firmware_version=data.get("firmware_version", "sim-0.1.0"),
            sensors=sensors,
            actuators=actuators,
            neighbors=data.get("neighbors", []),
            rssi_dbm=data.get("rssi_dbm", -62),
            battery_pct=data.get("battery_pct", 94.5),
        )
