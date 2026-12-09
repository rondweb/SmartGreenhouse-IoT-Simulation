"""Ventilation action node. Supports local_rules and gaiaos_controlled modes."""

from __future__ import annotations

from stategraph.state.state import State


def vent_action(state: State) -> State:
    steps = []
    mode = state.get("mode", "local_rules")

    if mode == "gaiaos_controlled":
        vent_on = state.get("ventilation_on", False)
        steps.append(f"[vent_action] gaiaos_controlled vent_on={vent_on}")
        return {"ventilation_on": vent_on, "steps": steps}

    # --- local_rules: autonomous ---
    if state.get("ventilation_on", False):
        steps.append("[vent_action] vent already on")
        return {"ventilation_on": True, "steps": steps}

    co2 = state.get("co2_ppm", 600.0)
    max_air = state.get("env", {}).get("max_ppm", 900.0)
    temperature = state.get("air_temp_c", 22.0)
    max_temp = state.get("env", {}).get("act_threshold_temp", 30.0)

    vent_on = (co2 > max_air) or (temperature > max_temp)
    steps.append(
        f"[vent_action] local_rules vent_on={vent_on} "
        f"(T={temperature:.1f}/{max_temp:.1f}, CO2={co2:.0f}/{max_air:.0f})"
    )

    return {"ventilation_on": vent_on, "steps": steps}
