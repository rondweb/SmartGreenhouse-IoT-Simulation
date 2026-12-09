"""Convert light_klux to PPFD (umol/m2/s) using a configurable spectral factor."""

from __future__ import annotations

from stategraph.state.state import State


def compute_ppfd(state: State) -> State:
    steps = []
    events = []

    light_klux = state.get("light_klux", 0.0)
    env = state.get("env", {})
    ppfd_per_klux = env.get("ppfd_per_klux", 18.0)  # white LED default

    ppfd = light_klux * ppfd_per_klux

    steps.append(f"[compute_ppfd] ppfd={ppfd:.1f}")

    return {
        "ppfd_umol_m2_s": round(ppfd, 1),
        "steps": steps,
        "events": events,
    }
