"""Curtain (shade) action node. Adjusts curtain_pct based on light level."""

from __future__ import annotations

from stategraph.state.state import State


def curtain_action(state: State) -> State:
    steps = []
    events = []

    light_klux = state.get("light_klux", 0.0)
    curtain_pct = state.get("curtain_pct", 0)

    # Simple rule: close curtain when light > 30 klux to prevent overheating
    if light_klux > 30.0:
        curtain_pct = min(100, curtain_pct + 10)
    elif light_klux < 5.0:
        curtain_pct = max(0, curtain_pct - 10)

    state["curtain_pct"] = curtain_pct
    steps.append(f"[curtain_action] curtain_pct={curtain_pct}")

    return {
        "curtain_pct": curtain_pct,
        "steps": steps,
        "events": events,
    }
