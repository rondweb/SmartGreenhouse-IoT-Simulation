"""Canonical BioStick / BioPulse payload builder for GaiaOS / iOS compatibility.

Produces the unified JSON telemetry envelope expected by the GaiaOS ingestion
layer and the iOS client, with no "simulator mode" leakage — every field maps
to a real physical or derived quantity.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict

SCHEMA_VERSION = "1.0.0"
SOURCE = "simulator"


def build_payload(
    *,
    scenario_id: str,
    device: Dict[str, Any],
    timestamp: datetime,
    telemetry: Dict[str, Any],
    actuators: Dict[str, Any],
    quality_flags: Dict[str, Any],
) -> Dict[str, Any]:
    """Assemble the canonical telemetry envelope."""
    return {
        "schema_version": SCHEMA_VERSION,
        "source": SOURCE,
        "scenario_id": scenario_id,
        "device": device,
        "timestamp": timestamp.astimezone(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%S.%f"
        )[:-3]
        + "Z",
        "telemetry": telemetry,
        "actuators": actuators,
        "quality_flags": quality_flags,
    }


def default_device(
    *,
    device_id: str,
    zone_id: str,
    crop_profile: str,
    firmware_version: str = "sim-0.1.0",
    rssi_dbm: int = -62,
    battery_pct: float = 94.5,
) -> Dict[str, Any]:
    return {
        "device_id": device_id,
        "zone_id": zone_id,
        "crop_profile": crop_profile,
        "firmware_version": firmware_version,
        "rssi_dbm": rssi_dbm,
        "battery_pct": battery_pct,
    }


def default_telemetry() -> Dict[str, Any]:
    return {
        "air_temp_c": 0.0,
        "leaf_temp_c": 0.0,
        "relative_humidity_pct": 0.0,
        "substrate_moisture_pct": 0.0,
        "vpd_kpa": 0.0,
        "dew_point_c": 0.0,
        "co2_ppm": 0.0,
        "light_klux": 0.0,
        "ppfd_umol_m2_s": 0.0,
        "energy_wh": 0.0,
    }


def default_actuators() -> Dict[str, Any]:
    return {
        "ventilation_on": False,
        "irrigation_pump_on": False,
        "curtain_pct": 0,
    }


def default_quality_flags() -> Dict[str, Any]:
    return {
        "is_interpolated": False,
        "sensor_fault": None,
    }
