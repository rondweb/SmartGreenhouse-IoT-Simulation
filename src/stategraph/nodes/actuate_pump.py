"""Actuate pump: applies physical effect of irrigation on substrate moisture
and a small RH gain."""

from __future__ import annotations

from stategraph.state.state import State


def actuate_pump(state: State) -> State:
    steps = []
    events = []

    pump_on = state.get("irrigation_pump_on", False)
    env = state.get("env", {})

    rh = state.get("relative_humidity_pct", 65.0)
    substrate = state.get("substrate_moisture_pct", 65.0)

    if pump_on:
        pump_gain = env.get("pump_moisture_gain", 15.0)
        substrate += pump_gain
        rh += 0.5  # small secondary air RH gain

    substrate = max(0.0, min(100.0, substrate))
    rh = max(10.0, min(100.0, rh))

    state["substrate_moisture_pct"] = substrate
    state["relative_humidity_pct"] = rh

    steps.append(f"[actuate_pump] pump={pump_on} substrate={substrate:.1f} RH={rh:.1f}")

    return {
        "substrate_moisture_pct": substrate,
        "relative_humidity_pct": rh,
        "irrigation_pump_on": pump_on,
        "steps": steps,
        "events": events,
    }
