"""External weather provider for the Leaftix simulator.

Supports two modes:

* ``synthetic`` — parametric climatic profiles (e.g. Montreal winter, summer
  heatwave, sudden cold front) driven by the simulation clock.
* ``replay`` — reads a historical series from a CSV/JSON file (or could be
  wired to a live API such as Open-Meteo in production).

The provider is consulted every cycle so that ventilation and passive diffusion
react to the gradient between the zone interior and the outside environment.
"""

from __future__ import annotations

import csv
import json
import math
import os
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional


@dataclass
class WeatherSnapshot:
    temp_c: float
    rh_pct: float
    co2_ppm: float
    timestamp: datetime


class WeatherProvider:
    """Produces external weather conditions for a given simulated timestamp."""

    # ------------------------------------------------------------------ init
    def __init__(
        self,
        mode: str = "synthetic",
        profile: str = "montreal_winter",
        replay_path: Optional[str] = None,
        base_timestamp: Optional[datetime] = None,
    ):
        self.mode = mode
        self.profile = profile
        self.replay_path = replay_path
        self.base_timestamp = base_timestamp or datetime.now(timezone.utc).replace(
            hour=6, minute=0, second=0, microsecond=0
        )
        self._replay_series: List[Dict] = []
        self._replay_index = 0

        if mode == "replay" and replay_path and os.path.exists(replay_path):
            self._load_replay(replay_path)

    # ---------------------------------------------------------------- replay
    def _load_replay(self, path: str) -> None:
        if path.endswith(".json"):
            with open(path, "r") as f:
                self._replay_series = json.load(f)
        else:  # csv
            with open(path, newline="") as f:
                reader = csv.DictReader(f)
                self._replay_series = list(reader)

    # ---------------------------------------------------------------- public
    def get_weather(self, simulated_ts: datetime) -> WeatherSnapshot:
        if self.mode == "replay":
            return self._get_replay(simulated_ts)
        return self._get_synthetic(simulated_ts)

    def _get_replay(self, simulated_ts: datetime) -> WeatherSnapshot:
        if not self._replay_series:
            return WeatherSnapshot(
                temp_c=20.0, rh_pct=60.0, co2_ppm=420.0, timestamp=simulated_ts
            )
        # Round-robin / nearest match by epoch seconds offset
        offset = int((simulated_ts - self.base_timestamp).total_seconds())
        idx = offset % len(self._replay_series)
        row = self._replay_series[idx]
        return WeatherSnapshot(
            temp_c=float(row.get("temp_c", 20.0)),
            rh_pct=float(row.get("rh_pct", 60.0)),
            co2_ppm=float(row.get("co2_ppm", 420.0)),
            timestamp=simulated_ts,
        )

    def _get_synthetic(self, simulated_ts: datetime) -> WeatherSnapshot:
        """Parametric climatic profiles keyed by time-of-day and season."""
        # Normalize to a 24-hour cycle for the diurnal component
        hour = (
            simulated_ts.hour
            + simulated_ts.minute / 60.0
            + simulated_ts.second / 3600.0
        )

        profiles = {
            "montreal_winter": {
                "temp_base": -5.0,
                "temp_amp": 8.0,  # cold, dry
                "rh_base": 65.0,
                "rh_amp": 15.0,
                "co2_base": 420.0,
                "temp_phase": 14.0,  # coldest around dawn, warmest mid-afternoon
                "rh_phase": 2.0,
            },
            "summer_humid": {
                "temp_base": 26.0,
                "temp_amp": 7.0,
                "rh_base": 75.0,
                "rh_amp": 12.0,
                "co2_base": 430.0,
                "temp_phase": 15.0,
                "rh_phase": 3.0,
            },
            "cold_front": {
                "temp_base": 0.0,
                "temp_amp": 5.0,
                "rh_base": 85.0,
                "rh_amp": 10.0,
                "co2_base": 410.0,
                "temp_phase": 14.0,
                "rh_phase": 2.0,
            },
            "mediterranean": {
                "temp_base": 18.0,
                "temp_amp": 10.0,
                "rh_base": 55.0,
                "rh_amp": 20.0,
                "co2_base": 420.0,
                "temp_phase": 15.0,
                "rh_phase": 3.0,
            },
            # --- Brasil (localidades reais) ---
            "sao_paulo": {
                "temp_base": 21.0,
                "temp_amp": 8.0,
                "rh_base": 70.0,
                "rh_amp": 18.0,
                "co2_base": 430.0,
                "temp_phase": 15.0,
                "rh_phase": 3.0,
            },
            "rio_de_janeiro": {
                "temp_base": 25.0,
                "temp_amp": 6.0,
                "rh_base": 78.0,
                "rh_amp": 12.0,
                "co2_base": 430.0,
                "temp_phase": 15.0,
                "rh_phase": 3.0,
            },
            "manaus": {
                "temp_base": 27.0,
                "temp_amp": 3.0,
                "rh_base": 85.0,
                "rh_amp": 8.0,
                "co2_base": 420.0,
                "temp_phase": 14.0,
                "rh_phase": 2.0,
            },
            "porto_alegre": {
                "temp_base": 17.0,
                "temp_amp": 9.0,
                "rh_base": 75.0,
                "rh_amp": 20.0,
                "co2_base": 420.0,
                "temp_phase": 14.0,
                "rh_phase": 2.0,
            },
            "salvador": {
                "temp_base": 26.0,
                "temp_amp": 4.0,
                "rh_base": 80.0,
                "rh_amp": 10.0,
                "co2_base": 430.0,
                "temp_phase": 15.0,
                "rh_phase": 3.0,
            },
            "brasilia": {
                "temp_base": 20.0,
                "temp_amp": 11.0,
                "rh_base": 60.0,
                "rh_amp": 25.0,
                "co2_base": 430.0,
                "temp_phase": 15.0,
                "rh_phase": 3.0,
            },
            # --- Canadá (localidades reais) ---
            "toronto": {
                "temp_base": 10.0,
                "temp_amp": 10.0,
                "rh_base": 70.0,
                "rh_amp": 15.0,
                "co2_base": 420.0,
                "temp_phase": 14.0,
                "rh_phase": 2.0,
            },
            "vancouver": {
                "temp_base": 11.0,
                "temp_amp": 6.0,
                "rh_base": 80.0,
                "rh_amp": 10.0,
                "co2_base": 420.0,
                "temp_phase": 14.0,
                "rh_phase": 2.0,
            },
            "winnipeg": {
                "temp_base": -8.0,
                "temp_amp": 10.0,
                "rh_base": 70.0,
                "rh_amp": 15.0,
                "co2_base": 410.0,
                "temp_phase": 14.0,
                "rh_phase": 2.0,
            },
            "yellowknife": {
                "temp_base": -15.0,
                "temp_amp": 8.0,
                "rh_base": 65.0,
                "rh_amp": 12.0,
                "co2_base": 410.0,
                "temp_phase": 14.0,
                "rh_phase": 2.0,
            },
        }

        prof = profiles.get(self.profile, profiles["montreal_winter"])

        # Diurnal sine wave: peak at temp_phase, trough 12h away
        temp = prof["temp_base"] + prof["temp_amp"] * math.sin(
            2 * math.pi * (hour - prof["temp_phase"]) / 24.0
        )
        rh = prof["rh_base"] + prof["rh_amp"] * math.sin(
            2 * math.pi * (hour - prof["rh_phase"]) / 24.0 + math.pi
        )  # RH anti-correlated with temp
        rh = max(20.0, min(100.0, rh))
        co2 = prof["co2_base"] + 20.0 * math.sin(2 * math.pi * hour / 24.0)

        return WeatherSnapshot(
            temp_c=round(temp, 2),
            rh_pct=round(rh, 2),
            co2_ppm=round(co2, 1),
            timestamp=simulated_ts,
        )
