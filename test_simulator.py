"""Test script: runs the Leaftix simulator with a mock MQTT manager
and validates canonical payloads, scenarios, faults."""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from canonical_payload import (
    build_payload,
    default_device,
    default_quality_flags,
    default_telemetry,
)
from fault_injector import FaultInjector
from scenario_runner import ScenarioRunner
from stategraph.connection.route_sensor_data import initialized_states
from stategraph.stategraph_builder import build_stategraph
from zones_generator import create_zones


class MockMqttManager:
    def __init__(self):
        self.published = []

    def setup(self):
        print("[MOCK] Connected")

    def start_async_loop(self):
        pass

    def receive_zones_map(self, zones):
        self.zones = zones

    def register_actuator_cmd_callback(self, zone_id, callback):
        pass

    def subscribe_actuator_commands(self):
        pass

    def publish(self, topic, message):
        self.published.append((topic, message))
        return True

    def publish_telemetry(self, zone_id, payload):
        topic = f"leaftix/leaftix/gaia-farm-01/{zone_id}/telemetry"
        self.publish(topic, json.dumps(payload))

    def publish_status(self, zone_id, payload):
        topic = f"leaftix/leaftix/gaia-farm-01/{zone_id}/status"
        self.publish(topic, json.dumps(payload))

    def publish_ack(self, zone_id, payload):
        topic = f"leaftix/leaftix/gaia-farm-01/{zone_id}/actuators/ack"
        self.publish(topic, json.dumps(payload))

    def disconnect(self):
        pass


def run_simulation(scenario_id, cycles=5, time_scale=60.0):
    zones = create_zones()
    graph = build_stategraph()
    for zone_id, zone in zones.items():
        config = {"configurable": {"thread_id": zone_id}}
        zone.set_graph(graph, config)

    mqtt = MockMqttManager()
    mqtt.setup()

    runner = ScenarioRunner("src/scenarios.yaml")
    scenario = runner.get(scenario_id)
    fault_injector = FaultInjector(scenario.faults)

    for cycle in range(cycles):
        for zone_id, zone in zones.items():
            zone.time_scale = time_scale
            zone.mode = "local_rules"
            zone._current_scenario_id = scenario_id
            zone.fault_injector = fault_injector
            result = zone.step(
                cycle_seconds=1.0, mqtt_manager=mqtt, scenario_id=scenario_id
            )

            device = default_device(
                device_id=zone.device_id,
                zone_id=zone.zone_id,
                crop_profile=zone.crop_profile,
                firmware_version=zone.firmware_version,
                rssi_dbm=zone.rssi_dbm,
                battery_pct=zone.battery_pct,
            )
            payload = build_payload(
                scenario_id=scenario_id,
                device=device,
                timestamp=zone.simulated_ts,
                telemetry=result["telemetry"],
                actuators=result["actuators"],
                quality_flags=default_quality_flags(),
            )
            mqtt.publish_telemetry(zone.zone_id, payload)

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
                "scenario_id": scenario_id,
            }
            mqtt.publish_status(zone.zone_id, status)

    return mqtt.published, scenario


def validate_payload(payload):
    errors = []
    for key in (
        "schema_version",
        "source",
        "scenario_id",
        "device",
        "timestamp",
        "telemetry",
        "actuators",
        "quality_flags",
    ):
        if key not in payload:
            errors.append(f"Missing {key}")
    if payload.get("schema_version") != "1.0.0":
        errors.append(f"Wrong schema_version")
    dev = payload.get("device", {})
    for key in (
        "device_id",
        "zone_id",
        "crop_profile",
        "firmware_version",
        "rssi_dbm",
        "battery_pct",
    ):
        if key not in dev:
            errors.append(f"Missing device.{key}")
    tel = payload.get("telemetry", {})
    for key in (
        "air_temp_c",
        "leaf_temp_c",
        "relative_humidity_pct",
        "substrate_moisture_pct",
        "vpd_kpa",
        "dew_point_c",
        "co2_ppm",
        "light_klux",
        "ppfd_umol_m2_s",
        "energy_wh",
    ):
        if key not in tel:
            errors.append(f"Missing telemetry.{key}")
        elif not isinstance(tel[key], (int, float)):
            errors.append(f"telemetry.{key} not numeric")
    act = payload.get("actuators", {})
    for key in ("ventilation_on", "irrigation_pump_on", "curtain_pct"):
        if key not in act:
            errors.append(f"Missing actuators.{key}")
    qf = payload.get("quality_flags", {})
    for key in ("is_interpolated", "sensor_fault"):
        if key not in qf:
            errors.append(f"Missing quality_flags.{key}")
    ts = payload.get("timestamp", "")
    if "T" not in ts or "Z" not in ts:
        errors.append(f"Timestamp not ISO-8601: {ts}")
    return errors


print("=" * 60)
print("TEST 1: Canonical payload validation (nominal scenario)")
print("=" * 60)
published, scenario = run_simulation("01_nominal_microgreens", cycles=5)
tel_msgs = [(t, p) for t, p in published if "/telemetry" in t]
print(f"Published {len(tel_msgs)} telemetry messages across zones")

all_ok = True
for topic, msg in tel_msgs:
    payload = json.loads(msg)
    errors = validate_payload(payload)
    if errors:
        all_ok = False
        print(f"  FAIL {topic}: {errors}")
    else:
        t = payload["telemetry"]
        a = payload["actuators"]
        zid = payload["device"]["zone_id"]
        print(
            f"  OK {zid}: T={t['air_temp_c']}C RH={t['relative_humidity_pct']}% "
            f"VPD={t['vpd_kpa']:.3f}kPa Dew={t['dew_point_c']}C "
            f"Substrate={t['substrate_moisture_pct']}% PPFD={t['ppfd_umol_m2_s']} "
            f"Vent={a['ventilation_on']} Pump={a['irrigation_pump_on']}"
        )

print(f"\nPayload validation: {'PASS' if all_ok else 'FAIL'}")

print()
print("=" * 60)
print("TEST 2: All 7 scenarios load correctly")
print("=" * 60)
runner = ScenarioRunner("src/scenarios.yaml")
for sid in runner.list_ids():
    s = runner.get(sid)
    print(
        f"  {sid}: seed={s.random_seed}, crop={s.crop_profile}, "
        f"duration={s.duration_minutes}min, events={len(s.events)}, faults={len(s.faults)}"
    )
print("Scenario loading: PASS")

print()
print("=" * 60)
print("TEST 3: Fault injection")
print("=" * 60)
scenario = runner.get("04_sensor_stuck_freeze")
fi = FaultInjector(scenario.faults)
print(
    f"  Faults: {[(f.kind, f.target, f.value, f.start_t_min, f.end_t_min) for f in fi.faults]}"
)
tel = default_telemetry()
tel["relative_humidity_pct"] = 50.0
fi.faults[0].activate(50.0)
fi.apply_to_telemetry(tel)
print(f"  Stuck sensor: RH={tel['relative_humidity_pct']} (should be 62.4)")
assert tel["relative_humidity_pct"] == 62.4, "Stuck sensor failed!"
print("Fault injection: PASS")

print()
print("=" * 60)
print("TEST 4: All scenarios produce valid payloads")
print("=" * 60)
all_ok = True
for sid in runner.list_ids():
    pubs, _ = run_simulation(sid, cycles=3)
    for topic, msg in pubs:
        if "/telemetry" in topic:
            errors = validate_payload(json.loads(msg))
            if errors:
                all_ok = False
                print(f"  FAIL {sid}: {errors}")
print(f"All scenarios payload validation: {'PASS' if all_ok else 'FAIL'}")

print()
print("=" * 60)
print("ALL TESTS COMPLETE")
print("=" * 60)
