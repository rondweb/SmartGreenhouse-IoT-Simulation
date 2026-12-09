"""Deterministic scenario engine for the Leaftix simulator.

Loads scenarios from ``scenarios.yaml``, applies a fixed ``random_seed`` so that
every run reproduces the identical event sequence, and schedules time-based
events (weather profile changes, light spikes, fault injection) that the main
loop applies to zones before each publish cycle.
"""

from __future__ import annotations

import os
import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

import yaml

from canonical_payload import SCHEMA_VERSION  # noqa: F401  (kept for symmetry)


@dataclass
class ScenarioEvent:
    t_min: float
    type: str
    payload: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Scenario:
    scenario_id: str
    description: str
    random_seed: int
    crop_profile: str
    zone_id: str
    weather_profile: str
    duration_minutes: float
    events: List[ScenarioEvent] = field(default_factory=list)
    faults: List[Dict[str, Any]] = field(default_factory=list)

    @property
    def rng(self) -> random.Random:
        """Deterministic random number generator for this scenario."""
        return random.Random(self.random_seed)


class ScenarioRunner:
    """Loads and advances scenarios, emitting scheduled events."""

    def __init__(self, scenarios_path: str = "scenarios.yaml"):
        self.scenarios_path = scenarios_path
        self._catalog: Dict[str, Dict] = {}
        # Resolve path: try as-is, then relative to module directory
        if not os.path.exists(self.scenarios_path):
            alt = os.path.join(
                os.path.dirname(os.path.abspath(__file__)), scenarios_path
            )
            if os.path.exists(alt):
                self.scenarios_path = alt
        self._load()

    # ------------------------------------------------------------------ load
    def _load(self) -> None:
        with open(self.scenarios_path, "r") as f:
            raw = yaml.safe_load(f)
        self.global_cfg = raw.get("global", {})
        for sid, cfg in raw.get("scenarios", {}).items():
            self._catalog[sid] = cfg

    def list_ids(self) -> List[str]:
        return sorted(self._catalog.keys())

    def get(self, scenario_id: str) -> Optional[Scenario]:
        cfg = self._catalog.get(scenario_id)
        if not cfg:
            return None
        events = [
            ScenarioEvent(
                t_min=e["t_min"],
                type=e["type"],
                payload={k: v for k, v in e.items() if k not in ("t_min", "type")},
            )
            for e in cfg.get("events", [])
        ]
        return Scenario(
            scenario_id=scenario_id,
            description=cfg.get("description", ""),
            random_seed=cfg.get("random_seed", 0),
            crop_profile=cfg.get("crop_profile", "microgreens_sunflower"),
            zone_id=cfg.get("zone_id", "zone-a"),
            weather_profile=cfg.get("weather_profile", "mediterranean"),
            duration_minutes=cfg.get("duration_minutes", 1440),
            events=events,
            faults=cfg.get("faults", []),
        )

    # ---------------------------------------------------------------- events
    def due_events(self, scenario: Scenario, sim_t_min: float) -> List[ScenarioEvent]:
        """Return events whose scheduled time has arrived (not yet emitted)."""
        # Simple approach: caller tracks last_t; we return all <= sim_t_min.
        # The simulation loop is responsible for applying each once.
        return [e for e in scenario.events if e.t_min <= sim_t_min]
