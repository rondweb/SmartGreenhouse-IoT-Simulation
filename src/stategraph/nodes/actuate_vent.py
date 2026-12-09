"""Actuate vent: applies physical effect of ventilation on temperature,
CO2 and RH when the vent is on."""

from __future__ import annotations

from stategraph.state.state import State


def actuate_vent(state: State) -> State:
    steps = []
    events = []

    vent_on = state.get("ventilation_on", False)
    env = state.get("env", {})

    air_temp = state.get("air_temp_c", 22.0)
    co2 = state.get("co2_ppm", 600.0)
    rh = state.get("relative_humidity_pct", 65.0)

    if vent_on:
        # Cooling toward external temp
        ext_temp = env.get("external_temp_c", 18.0)
        k_fan_temp = env.get("k_fan_temp", 0.02)
        air_temp += k_fan_temp * (ext_temp - air_temp)

        # CO2 reduction toward external
        ext_co2 = env.get("external_co2_ppm", 420.0)
        k_fan_air = env.get("k_fan_air", 0.015)
        co2 += k_fan_air * (ext_co2 - co2)

        # RH reduction toward external
        ext_rh = env.get("external_rh_pct", 60.0)
        rh += k_fan_temp * (ext_rh - rh)

    air_temp = max(-10.0, min(50.0, air_temp))
    co2 = max(350.0, min(2000.0, co2))
    rh = max(10.0, min(100.0, rh))

    state["air_temp_c"] = air_temp
    state["co2_ppm"] = co2
    state["relative_humidity_pct"] = rh

    steps.append(
        f"[actuate_vent] vent={vent_on} T={air_temp:.2f} CO2={co2:.0f} RH={rh:.1f}"
    )

    return {
        "air_temp_c": air_temp,
        "co2_ppm": co2,
        "relative_humidity_pct": rh,
        "ventilation_on": vent_on,
        "steps": steps,
        "events": events,
    }
