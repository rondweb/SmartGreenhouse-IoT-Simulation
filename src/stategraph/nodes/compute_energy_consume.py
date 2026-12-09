"""Energy consumption: idle + vent + pump + curtain."""

from __future__ import annotations

from stategraph.state.state import State


def compute_energy_consume(state: State) -> State:
    steps = []
    events = []

    try:
        energy = state.get("env", {}).get("idle_power", 6.3)
        if state.get("ventilation_on", False):
            energy += state.get("env", {}).get("power_rating_vent", 8.0)
        if state.get("irrigation_pump_on", False):
            energy += state.get("env", {}).get("power_rating_pump", 12.0)
        if state.get("curtain_pct", 0) > 0:
            energy += 2.0 * (state.get("curtain_pct", 0) / 100.0)

        state["energy_wh"] = energy
    except Exception as e:
        events.append(f"compute_energy_consume error: {e}")

    steps.append(f"[compute_energy_consume] energy={state.get('energy_wh', 6.3):.1f}Wh")

    return {
        "energy_wh": state.get("energy_wh", 6.3),
        "steps": steps,
        "events": events,
    }
