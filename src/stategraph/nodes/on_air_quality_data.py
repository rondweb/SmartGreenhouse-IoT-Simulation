from __future__ import annotations

from stategraph.state.state import State


def on_air_quality_data(state: State) -> State:
    steps = []
    events = []

    co2 = state.get("co2_ppm", 600.0)
    # co2_ppm vem do estado persistente do grafo, não do payload MQTT.
    # Não há validação de payload necessária aqui.

    steps.append(f"[on_air_quality_data] co2_ppm={co2:.0f}")

    return {
        "co2_ppm": float(co2),
        "steps": steps,
        "events": events,
    }
