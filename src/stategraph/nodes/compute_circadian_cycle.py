"""Circadian cycle node: day/night light curve, temperature and RH targets.

Models a 16h photoperiod / 8h dark cycle typical for microgreens, with
sinusoidal light, temperature (warmer by day, cooler at night) and RH
(anti-correlated with temperature).
"""

from __future__ import annotations

import math

from stategraph.state.state import State


def compute_circadian_cycle(state: State) -> State:
    steps = []
    events = []

    # Simulated hour (0-24)
    sim_ts = state.get("simulated_ts")
    hour = 6.0  # default: start at 06:00
    if sim_ts is not None:
        try:
            hour = sim_ts.hour + sim_ts.minute / 60.0 + sim_ts.second / 3600.0
        except Exception:
            hour = 6.0

    env = state.get("env", {})
    photoperiod_h = 16.0
    light_start = 6.0
    light_end = light_start + photoperiod_h

    # ---- Light klux (sinusoidal during photoperiod, 0 at night) ----
    if light_start <= hour < light_end:
        phase = (hour - light_start) / photoperiod_h
        light_klux = 20.0 * math.sin(math.pi * phase)
    else:
        light_klux = 0.0

    # ---- Temperature target ----
    temp_base = 22.0
    temp_amp = env.get("circadian_temp_amplitude", 5.0)
    temp_cycle = math.sin(2 * math.pi * (hour - 4.0) / 24.0)
    air_temp_target = temp_base + temp_amp * temp_cycle

    # ---- RH target (anti-correlated with temp) ----
    rh_base = 65.0
    rh_amp = env.get("circadian_rh_amplitude", 12.0)
    rh_cycle = math.sin(2 * math.pi * (hour - 16.0) / 24.0)
    rh_target = max(20.0, min(100.0, rh_base + rh_amp * rh_cycle))

    steps.append(
        f"[compute_circadian_cycle] hour={hour:.1f} light_klux={light_klux:.1f} "
        f"temp_target={air_temp_target:.1f} rh_target={rh_target:.1f}"
    )

    return {
        "light_klux": light_klux,
        "light_delta": 0.0,
        "air_temp_c": state.get(
            "air_temp_c", 22.0
        ),  # carried over, adjusted by physics nodes
        "env": {
            **env,
            "light_klux_target": light_klux,
            "air_temp_target": air_temp_target,
            "rh_target": rh_target,
        },
        "steps": steps,
        "events": events,
    }
