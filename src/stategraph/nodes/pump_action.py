"""Irrigation pump action node. Supports local_rules and gaiaos_controlled modes."""

from __future__ import annotations

from stategraph.state.state import State


def pump_action(state: State) -> State:
    steps = []
    mode = state.get("mode", "local_rules")

    if mode == "gaiaos_controlled":
        pump_on = state.get("irrigation_pump_on", False)
        steps.append(f"[pump_action] gaiaos_controlled pump_on={pump_on}")
        return {"irrigation_pump_on": pump_on, "steps": steps}

    # --- local_rules: autonomous ---
    if state.get("irrigation_pump_on", False):
        steps.append("[pump_action] pump already on")
        return {"irrigation_pump_on": True, "steps": steps}

    rh = state.get("relative_humidity_pct", 65.0)
    min_rh = state.get("env", {}).get("act_threshold_humidity", 60.0)
    substrate = state.get("substrate_moisture_pct", 65.0)

    need_pump = (rh < min_rh) or (substrate < 40.0)
    steps.append(
        f"[pump_action] local_rules pump_on={need_pump} "
        f"(RH={rh:.0f}/{min_rh:.0f}, substrate={substrate:.0f})"
    )

    return {"irrigation_pump_on": need_pump, "steps": steps}
