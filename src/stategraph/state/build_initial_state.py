from stategraph.state.load_zones import load_zones_data


def build_initial_state(zone_name: str) -> dict:
    zones_data = load_zones_data(zone_name)
    sensors = zones_data.get("sensors", {})
    actuators = zones_data.get("actuators", {})
    neighbors = zones_data.get("neighbors", [])
    env = zones_data.get("env", {})

    initial_state = {
        "zone": zones_data.get("name", zone_name),
        "zone_id": zones_data.get("zone_id", zone_name),
        "tenant_id": zones_data.get("tenant_id", "leaftix"),
        "site_id": zones_data.get("site_id", "gaia-farm-01"),
        "device_id": zones_data.get("device_id", f"biostick-sim-{zone_name}"),
        "crop_profile": zones_data.get("crop_profile", "microgreens_sunflower"),
        "scenario_id": "nominal",
        "mode": "local_rules",
        "time_scale": 1.0,
        "simulated_ts": None,
        "timestamp": "",
        "light_klux": sensors.get("light", {}).get("state", 10.0),
        "light_delta": 0.0,
        "ppfd_umol_m2_s": 180.0,
        "air_temp_c": sensors.get("thermometer", {}).get("state", 22.0),
        "delta_temp": 0.0,
        "leaf_temp_c": 22.0,
        "co2_ppm": sensors.get("air_quality", {}).get("state", 650.0),
        "relative_humidity_pct": sensors.get("humidity", {}).get("state", 65.0),
        "substrate_moisture_pct": sensors.get("substrate_moisture", {}).get(
            "state", 65.0
        ),
        "evaporation_rate": 0.0,
        "dew_point_c": 12.0,
        "vpd_kpa": 0.8,
        "energy_wh": 6.3,
        "ventilation_on": actuators.get("vent", {}).get("powered", False),
        "irrigation_pump_on": actuators.get("pump", {}).get("powered", False),
        "curtain_pct": actuators.get("curtain", {}).get("pct", 0),
        "external_temp_c": env.get("external_temp_c", 18.0),
        "external_rh_pct": env.get("external_rh_pct", 60.0),
        "external_co2_ppm": env.get("external_co2_ppm", 420.0),
        "neighbors": neighbors,
        "env": env,
        "steps": [],
        "events": [],
        "payload": 0.0,
        "type": "",
        "quality_flags": {"is_interpolated": False, "sensor_fault": None},
        "is_interpolated": False,
        "sensor_fault": None,
    }
    return initial_state
