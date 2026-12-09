"""Dew point via Magnus-Tetens from air temperature and relative humidity."""

from __future__ import annotations

import math

from stategraph.state.state import State


def _svp(temp_c: float) -> float:
    return 0.61078 * math.exp((17.27 * temp_c) / (temp_c + 237.3))


def compute_dew_point(state: State) -> State:
    steps = []
    events = []

    air_temp = state.get("air_temp_c", 22.0)
    rh = state.get("relative_humidity_pct", 65.0)

    svp = _svp(air_temp)
    actual_vp = svp * (rh / 100.0)
    if actual_vp <= 0:
        dew_point = air_temp - 20.0
    else:
        dew_point = (237.3 * math.log(actual_vp / 0.61078)) / (
            17.27 - math.log(actual_vp / 0.61078)
        )

    steps.append(f"[compute_dew_point] dew_point={dew_point:.2f}")

    return {
        "dew_point_c": round(dew_point, 2),
        "steps": steps,
        "events": events,
    }
