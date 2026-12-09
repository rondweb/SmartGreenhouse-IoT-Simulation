"""Temperature physics: light-driven warming, circadian target, ventilation
cooling toward external temperature."""

from __future__ import annotations

from stategraph.state.state import State


def compute_new_temperature(state: State) -> State:
    steps = []
    events = []

    try:
        air_temp = state.get("air_temp_c", 22.0)
        light_klux = state.get("light_klux", 0.0)
        vent_on = state.get("ventilation_on", False)
        env = state.get("env", {})

        # Light-driven warming: delta = (light_klux / 10) * k_temp
        k_temp = env.get("k_temp", 0.4)
        delta = (light_klux / 10.0) * k_temp
        air_temp += delta

        # Circadian pull toward target
        temp_target = env.get("air_temp_target", air_temp)
        air_temp += 0.1 * (temp_target - air_temp)

        # Ventilation: pull toward external temperature
        if vent_on:
            ext_temp = env.get("external_temp_c", 18.0)
            vent_coeff = env.get("vent_temp_coeff", 0.25)
            air_temp += vent_coeff * (ext_temp - air_temp)

        # Clamp to physical bounds
        air_temp = max(-10.0, min(50.0, air_temp))
        state["air_temp_c"] = air_temp
        state["delta_temp"] = delta

    except Exception as e:
        events.append(f"compute_new_temperature error: {e}")

    steps.append(
        f"[compute_new_temperature] air_temp={state.get('air_temp_c', 22.0):.2f}"
    )

    return {
        "air_temp_c": state.get("air_temp_c", 22.0),
        "delta_temp": state.get("delta_temp", 0.0),
        "steps": steps,
        "events": events,
    }
