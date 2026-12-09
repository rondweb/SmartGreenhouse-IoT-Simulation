from __future__ import annotations

from stategraph.state.state import State


def on_light_data(state: State) -> State:
    steps = []
    events = []

    # Light is driven by the circadian cycle; payload from MQTT is legacy.
    # Just ensure light_klux is present and non-negative.
    light = state.get("light_klux", 0.0)
    if light is None:
        light = 0.0
        events.append("invalid_payload_light")

    steps.append(f"[on_light_data] light_klux={light:.2f}")

    return {
        "light_klux": max(0.0, light),
        "light_delta": 0.0,
        "steps": steps,
        "events": events,
    }
