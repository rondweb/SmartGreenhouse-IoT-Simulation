"""External weather node: merges outside conditions and computes the
thermal/humidity/CO2 gradient between the zone and the external environment.

This drives passive diffusion and the effect of ventilation.
"""

from __future__ import annotations

from stategraph.state.state import State


def apply_external_weather(state: State) -> State:
    steps = []
    events = []

    env = state.get("env", {})
    ext_temp = env.get("external_temp_c", 18.0)
    ext_rh = env.get("external_rh_pct", 60.0)
    ext_co2 = env.get("external_co2_ppm", 420.0)

    # Store for passive diffusion / ventilation nodes
    state["external_temp_c"] = ext_temp
    state["external_rh_pct"] = ext_rh
    state["external_co2_ppm"] = ext_co2

    steps.append(f"[apply_external_weather] ext T={ext_temp} RH={ext_rh} CO2={ext_co2}")

    return {
        "external_temp_c": ext_temp,
        "external_rh_pct": ext_rh,
        "external_co2_ppm": ext_co2,
        "steps": steps,
        "events": events,
    }
