"""Leaftix Simulator — main orchestrator.

Runs a time-warped simulation loop over all zones, publishing canonical
BioStick/BioPulse telemetry to MQTT.  Supports:

* Deterministic scenarios (scenarios.yaml) with fixed random_seed
* Fault injection (stuck sensor, spike, network dropout, actuator ineffectiveness)
* Two actuator modes: local_rules | gaiaos_controlled
* Lightweight FastAPI control API (port 8085) for QA / iOS remote control
"""

from __future__ import annotations

import json
import os
import signal
import sys
import threading
import time
from datetime import datetime, timezone
from typing import Dict, Optional

# Ensure src is on the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from canonical_payload import (
    default_actuators,
    default_device,
    default_quality_flags,
    default_telemetry,
)
from fault_injector import FaultInjector
from mqtt_manager import MqttManager
from scenario_runner import ScenarioRunner
from stategraph.stategraph_builder import build_stategraph
from zones_generator import create_zones


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def iso_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


# --------------------------------------------------------------------------- #
# Simulator core
# --------------------------------------------------------------------------- #
class LeaftixSimulator:
    def __init__(
        self,
        scenario_id: str = "01_nominal_microgreens",
        time_scale: float = 60.0,
        cycle_seconds: float = 1.0,
        broker_address: str = "localhost",
        broker_port: int = 1883,
    ):
        self.scenario_id = scenario_id
        self.time_scale = time_scale
        self.cycle_seconds = cycle_seconds
        self.running = False

        # Zones & graph
        self.zones: Dict[str, object] = create_zones()
        self.graph = build_stategraph()
        # Wire graph into each zone
        from stategraph.connection.route_sensor_data import initialized_states

        for zone_id, zone in self.zones.items():
            config = {"configurable": {"thread_id": zone_id}}
            zone.set_graph(self.graph, config)

        # Scenario engine
        self.runner = ScenarioRunner("scenarios.yaml")
        self.scenario = self.runner.get(scenario_id)
        if self.scenario is None:
            print(f"[WARN] Scenario '{scenario_id}' not found, using nominal")
            self.scenario = self.runner.get("01_nominal_microgreens")

        # Fault injector
        self.fault_injector = FaultInjector(self.scenario.faults)

        # MQTT
        self.mqtt = MqttManager(
            broker_address=broker_address,
            broker_port=broker_port,
            tenant_id=self.runner.global_cfg.get("tenant_id", "leaftix"),
            site_id=self.runner.global_cfg.get("site_id", "gaia-farm-01"),
        )
        self.mqtt.receive_zones_map(self.zones)

        # Register actuator command callbacks (gaiaos_controlled mode)
        for zone_id, zone in self.zones.items():
            self.mqtt.register_actuator_cmd_callback(
                zone_id, self._make_cmd_callback(zone)
            )

        # Simulated clock
        self.sim_t_min = 0.0  # simulated minutes since scenario start
        self._start_wall = time.time()

    # ------------------------------------------------------------------ cmd
    def _make_cmd_callback(self, zone):
        def callback(cmd: Dict):
            zone_id = zone.zone_id
            print(f"[CMD] {zone_id} <- {cmd}")
            zone.apply_actuator_command(cmd)
            # Publish acknowledgment
            self.mqtt.publish_ack(zone_id, cmd, accepted=True)

        return callback

    # ------------------------------------------------------------------ lifecycle
    def start_mqtt(self):
        self.mqtt.setup()
        self.mqtt.start_async_loop()
        # Give the connect/subscribe a moment
        time.sleep(0.5)
        self.mqtt.subscribe_actuator_commands()

    def stop_mqtt(self):
        self.mqtt.disconnect()

    # ------------------------------------------------------------------ one cycle
    def run_cycle(self) -> None:
        """One simulation cycle across all zones."""
        now = datetime.now(timezone.utc)
        due_events = self.runner.due_events(self.scenario, self.sim_t_min)
        for ev in due_events:
            self._apply_event(ev)

        # Update fault injector with current simulated time
        self.fault_injector.update(self.sim_t_min)

        # Simulated time advance for next cycle (minutes)
        self.sim_t_min += (self.cycle_seconds * self.time_scale) / 60.0

        for zone_id, zone in self.zones.items():
            zone._current_scenario_id = self.scenario_id
            zone.time_scale = self.time_scale
            zone.mode = getattr(self, "_mode", "local_rules")
            zone.fault_injector = self.fault_injector

            result = zone.step(
                cycle_seconds=self.cycle_seconds,
                mqtt_manager=self.mqtt,
                scenario_id=self.scenario_id,
            )

            # Build & publish canonical telemetry
            device = default_device(
                device_id=zone.device_id,
                zone_id=zone.zone_id,
                crop_profile=zone.crop_profile,
                firmware_version=zone.firmware_version,
                rssi_dbm=zone.rssi_dbm,
                battery_pct=zone.battery_pct,
            )
            from canonical_payload import build_payload

            payload = build_payload(
                scenario_id=self.scenario_id,
                device=device,
                timestamp=zone.simulated_ts,
                telemetry=result["telemetry"],
                actuators=result["actuators"],
                quality_flags=default_quality_flags(),
            )
            self.mqtt.publish_telemetry(zone.zone_id, payload)

            # Publish status (heartbeat)
            status = {
                "schema_version": "1.0.0",
                "source": "simulator",
                "device_id": zone.device_id,
                "zone_id": zone.zone_id,
                "online": True,
                "timestamp": zone.simulated_ts.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]
                + "Z",
                "rssi_dbm": zone.rssi_dbm,
                "battery_pct": zone.battery_pct,
                "mode": zone.mode,
                "scenario_id": self.scenario_id,
            }
            self.mqtt.publish_status(zone.zone_id, status)

    def _apply_event(self, event) -> None:
        """Apply a scheduled scenario event."""
        etype = event.type
        p = event.payload
        print(f"[EVENT] t+{event.t_min:.0f}min {etype} {p}")

        if etype == "set_weather_profile":
            for zone in self.zones.values():
                zone.weather.profile = p.get("profile", "mediterranean")

        elif etype == "force_high_humidity":
            zone_id = self.scenario.zone_id
            if zone_id in self.zones:
                self.zones[zone_id].env["rh_target"] = p.get("rh_pct", 90.0)

        elif etype == "light_spike":
            zone_id = self.scenario.zone_id
            if zone_id in self.zones:
                self.zones[zone_id].env["light_klux_target"] = p.get("klux", 40.0)

        # Faults are handled via self.fault_injector (declared in scenario)

    # ------------------------------------------------------------------ run loop
    def run(self, cycles: Optional[int] = None) -> None:
        """Main simulation loop. Runs forever unless cycles is set."""
        self.start_mqtt()
        self.running = True
        cycle_count = 0

        print(
            f"[INFO] Simulator started: scenario={self.scenario_id} "
            f"time_scale={self.time_scale}x cycle={self.cycle_seconds}s"
        )

        def signal_handler(signum, frame):
            self.running = False

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

        try:
            while self.running:
                self.run_cycle()
                cycle_count += 1
                if cycles and cycle_count >= cycles:
                    break
                time.sleep(self.cycle_seconds)
        finally:
            self.stop_mqtt()
            print(f"[INFO] Simulator stopped after {cycle_count} cycles")

    # ------------------------------------------------------------------ control API hooks
    def set_scenario(self, scenario_id: str) -> bool:
        s = self.runner.get(scenario_id)
        if s is None:
            return False
        self.scenario_id = scenario_id
        self.scenario = s
        self.fault_injector = FaultInjector(s.faults)
        self.sim_t_min = 0.0
        print(f"[CTRL] Scenario switched to {scenario_id}")
        return True

    def set_mode(self, mode: str) -> bool:
        if mode not in ("local_rules", "gaiaos_controlled"):
            return False
        self._mode = mode
        for zone in self.zones.values():
            zone.mode = mode
        print(f"[CTRL] Mode set to {mode}")
        return True

    def set_time_scale(self, scale: float) -> bool:
        if scale <= 0:
            return False
        self.time_scale = scale
        print(f"[CTRL] Time scale set to {scale}x")
        return True

    def inject_fault(self, fault: Dict) -> bool:
        self.fault_injector.faults.append(FaultInjector._fault_from_dict(fault))
        print(f"[CTRL] Fault injected: {fault}")
        return True


# --------------------------------------------------------------------------- #
# FastAPI control API
# --------------------------------------------------------------------------- #
def start_control_api(sim: LeaftixSimulator, port: int = 8085):
    """Start a FastAPI control API on a background thread."""
    import uvicorn
    from fastapi import FastAPI

    app = FastAPI(title="Leaftix Simulator Control API")

    @app.get("/status")
    def status():
        return {
            "scenario": sim.scenario_id,
            "mode": getattr(sim, "_mode", "local_rules"),
            "time_scale": sim.time_scale,
            "sim_t_min": sim.sim_t_min,
            "running": sim.running,
        }

    @app.post("/control/scenario")
    def set_scenario(body: dict):
        ok = sim.set_scenario(body.get("scenario_id", ""))
        return {"ok": ok}

    @app.post("/control/mode")
    def set_mode(body: dict):
        ok = sim.set_mode(body.get("mode", "local_rules"))
        return {"ok": ok}

    @app.post("/control/time_scale")
    def set_time_scale(body: dict):
        ok = sim.set_time_scale(float(body.get("time_scale", 1.0)))
        return {"ok": ok}

    @app.post("/control/fault")
    def inject_fault(body: dict):
        ok = sim.inject_fault(body)
        return {"ok": ok}

    @app.get("/scenarios")
    def list_scenarios():
        return {"scenarios": sim.runner.list_ids()}

    def run_server():
        uvicorn.run(app, host="0.0.0.0", port=port, log_level="warning")

    t = threading.Thread(target=run_server, daemon=True)
    t.start()
    print(f"[CTRL API] Listening on :{port}")
    return t


# --------------------------------------------------------------------------- #
# Entry point
# --------------------------------------------------------------------------- #
def main():
    import argparse

    parser = argparse.ArgumentParser(description="Leaftix IoT Simulator")
    parser.add_argument(
        "--scenario", default="01_nominal_microgreens", help="Scenario ID to run"
    )
    parser.add_argument(
        "--time-scale",
        type=float,
        default=60.0,
        help="Time acceleration factor (1=realtime)",
    )
    parser.add_argument(
        "--cycle", type=float, default=1.0, help="Real seconds between publish cycles"
    )
    parser.add_argument("--broker", default="localhost", help="MQTT broker host")
    parser.add_argument("--port", type=int, default=1883, help="MQTT broker port")
    parser.add_argument("--api-port", type=int, default=8085, help="Control API port")
    parser.add_argument(
        "--cycles",
        type=int,
        default=None,
        help="Number of cycles then exit (default: run forever)",
    )
    parser.add_argument("--no-api", action="store_true", help="Disable control API")
    args = parser.parse_args()

    sim = LeaftixSimulator(
        scenario_id=args.scenario,
        time_scale=args.time_scale,
        cycle_seconds=args.cycle,
        broker_address=args.broker,
        broker_port=args.port,
    )

    if not args.no_api:
        start_control_api(sim, port=args.api_port)

    sim.run(cycles=args.cycles)


if __name__ == "__main__":
    main()
