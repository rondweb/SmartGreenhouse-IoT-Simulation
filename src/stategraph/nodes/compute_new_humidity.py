"""Relative humidity physics: evapotranspiration from air, ventilation
reduction toward external RH, small secondary gain from irrigation."""

from __future__ import annotations

from stategraph.state.state import State


def compute_new_humidity(state: State) -> State:
    steps = []
    events = []

    try:
        rh = state.get("relative_humidity_pct", 65.0)
        temp = state.get("air_temp_c", 22.0)
        pump_on = state.get("irrigation_pump_on", False)
        vent_on = state.get("ventilation_on", False)
        env = state.get("env", {})

        # Evapotranspiration: rate = evap_coeff * temp - evap_offset
        rate = env.get("evap_coeff", 0.10) * temp - env.get("evap_offset", 1.5)
        rate = max(rate, 0.0)
        rh -= rate

        # Secondary RH gain from irrigation (small)
        if pump_on:
            rh += 0.5

        # Ventilation: pull RH toward external RH
        if vent_on:
            ext_rh = env.get("external_rh_pct", 60.0)
            vent_coeff = env.get("vent_rh_reduction", 4.0) / 100.0
            rh += vent_coeff * (ext_rh - rh)

        rh = max(10.0, min(100.0, rh))
        state["relative_humidity_pct"] = rh
        state["evaporation_rate"] = rate

    except Exception as e:
        events.append(f"compute_new_humidity error: {e}")

    steps.append(
        f"[compute_new_humidity] rh={state.get('relative_humidity_pct', 65.0):.1f}"
    )

    return {
        "relative_humidity_pct": state.get("relative_humidity_pct", 65.0),
        "evaporation_rate": state.get("evaporation_rate", 0.0),
        "steps": steps,
        "events": events,
    }
