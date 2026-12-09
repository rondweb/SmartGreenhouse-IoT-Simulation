"""Fault injection for resilience testing.

Faults are applied to a zone's telemetry *after* the physics graph has run but
*before* the payload is serialized, so GaiaOS and iOS see exactly what a real
faulty device would emit.  Each fault carries an active window in simulated
minutes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional


@dataclass
class Fault:
    kind: str               # sensor_stuck | sensor_spike | network_dropout | actuator_ineffective
    target: str             # sensor name or actuator name
    value: Any = None       # stuck value / spike value
    start_t_min: float = 0.0
    end_t_min: float = float("inf")
    active: bool = False
    times_applied: int = 0

    def is_active(self, sim_t_min: float) -> bool:
        return self.start_t_min <= sim_t_min <= self.end_t_min

    def activate(self, sim_t_min: float) -> None:
        self.active = self.is_active(sim_t_min)

    def apply_to_telemetry(self, telemetry: Dict[str, Any]) -> Dict[str, Any]:
        """Mutate telemetry in place for sensor faults; returns the dict."""
        if self.kind == "sensor_stuck" and self.target in telemetry:
            telemetry[self.target] = float(self.value)
            self.times_applied += 1
        elif self.kind == "sensor_spike" and self.target in telemetry:
            telemetry[self.target] = float(self.value)
            self.times_applied += 1
        return telemetry

    def apply_to_actuators(self, actuators: Dict[str, Any]) -> Dict[str, Any]:
        """Mutate actuators for actuator faults (e.g. ineffectiveness)."""
        if self.kind == "actuator_ineffective" and self.target in actuators:
            # Mark the actuator as commanded-on but physically ineffective.
            # The zone physics reads this flag and zeroes the effect.
            actuators[f"{self.target}_ineffective"] = True
        return actuators


class FaultInjector:
    """Holds a set of faults and applies them to telemetry/actuators."""

    def __init__(self, faults: Optional[List[Dict[str, Any]]] = None):
        self.faults: List[Fault] = []
        for f in faults or []:
            self.faults.append(
                Fault(
                    kind=f["kind"],
                    target=f.get("sensor", f.get("actuator", "")),
                    value=f.get("value"),
                    start_t_min=f.get("start_t_min", 0.0),
                    end_t_min=f.get("end_t_min", float("inf")),
                )
            )

    def update(self, sim_t_min: float) -> None:
        for f in self.faults:
            f.activate(sim_t_min)

    def apply_to_telemetry(self, telemetry: Dict[str, Any]) -> Dict[str, Any]:
        for f in self.faults:
            if f.active:
                telemetry = f.apply_to_telemetry(telemetry)
        return telemetry

    def apply_to_actuators(self, actuators: Dict[str, Any]) -> Dict[str, Any]:
        for f in self.faults:
            if f.active:
                actuators = f.apply_to_actuators(actuators)
        return actuators

    def network_dropout_active(self, sim_t_min: float) -> bool:
        for f in self.faults:
            if f.kind == "network_dropout" and f.is_active(sim_t_min):
                return True
        return False

    def actuator_ineffective(self, actuator: str) -> bool:
        for f in self.faults:
            if f.kind == "actuator_ineffective" and f.target == actuator and f.active:
                return True
        return False

    @staticmethod
    def _fault_from_dict(d: Dict[str, Any]) -> "Fault":
        return Fault(
            kind=d["kind"],
            target=d.get("sensor", d.get("actuator", "")),
            value=d.get("value"),
            start_t_min=d.get("start_t_min", 0.0),
            end_t_min=d.get("end_t_min", float("inf")),
        )
