"""Leaf temperature and VPD computation.

Leaf temperature = air_temp + radiative gain (light) - evaporative cooling
(transpiration when light > 0 and substrate moisture adequate).

VPD = SVP(leaf_temp) - actual vapor pressure (from air_temp & RH).
"""

from __future__ import annotations

import math

from stategraph.state.state import State


def _svp(temp_c: float) -> float:
    return 0.61078 * math.exp((17.27 * temp_c) / (temp_c + 237.3))


def compute_leaf_and_vpd(state: State) -> State:
    steps = []
    events = []

    air_temp = state.get("air_temp_c", 22.0)
    rh = state.get("relative_humidity_pct", 65.0)
    light_klux = state.get("light_klux", 0.0)
    substrate = state.get("substrate_moisture_pct", 65.0)

    env = state.get("env", {})
    leaf_coeff = env.get("leaf_temp_coeff", 0.15)
    transp_coeff = env.get("transpiration_coeff", 0.05)

    # Radiative gain from light
    radiative_gain = light_klux * leaf_coeff

    # Evaporative cooling when stomata open (light + adequate moisture)
    evaporative_cooling = 0.0
    if light_klux > 0 and substrate > 30.0:
        evaporative_cooling = light_klux * transp_coeff

    leaf_temp = air_temp + radiative_gain - evaporative_cooling
    if light_klux == 0:
        leaf_temp = air_temp

    # VPD
    svp_leaf = _svp(leaf_temp)
    svp_air = _svp(air_temp)
    actual_vp = svp_air * (rh / 100.0)
    vpd = max(0.0, svp_leaf - actual_vp)

    steps.append(f"[compute_leaf_and_vpd] leaf_temp={leaf_temp:.2f} vpd={vpd:.3f}")

    return {
        "leaf_temp_c": round(leaf_temp, 2),
        "vpd_kpa": round(vpd, 3),
        "steps": steps,
        "events": events,
    }
