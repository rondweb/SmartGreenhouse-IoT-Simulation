from __future__ import annotations
from stategraph.state.state import State


def on_air_quality_data(state: State) -> State:
    steps = []
    events = []

    co2 = state.get("co2_ppm", 600.0)
    payload = state.get("payload", 0.0)
    if payload is None or not isinstance(payload, (int, float)) or payload < 400.0:
        events.append("invalid_payload_air_quality")

    steps.append(f"[on_air_quality_data] co2_ppm={co2:.0f}")

    return {
        "co2_ppm": float(co2),
        "steps": steps,
        "events": events,
    }
