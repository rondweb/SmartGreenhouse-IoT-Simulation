"""Substrate moisture physics: pump adds moisture, drainage and
evapotranspiration remove it gradually (separate from air RH)."""

from __future__ import annotations

from stategraph.state.state import State


def compute_substrate_moisture(state: State) -> State:
    steps = []
    events = []

    moisture = state.get("substrate_moisture_pct", 65.0)
    pump_on = state.get("irrigation_pump_on", False)
    vent_on = state.get("ventilation_on", False)
    rh = state.get("relative_humidity_pct", 65.0)
    temp = state.get("air_temp_c", 22.0)

    env = state.get("env", {})
    drain_coeff = env.get("substrate_drain_coeff", 0.02)
    evap_coeff = env.get("substrate_evap_coeff", 0.01)
    pump_gain = env.get("pump_moisture_gain", 15.0)

    # Drainage (proportional to current moisture)
    moisture -= moisture * drain_coeff

    # Evapotranspiration from substrate
    et_loss = evap_coeff * temp * (1.0 + 0.5 * (100.0 - rh) / 100.0)
    if vent_on:
        et_loss *= 1.5
    moisture -= et_loss

    # Pump adds moisture
    if pump_on:
        moisture += pump_gain

    moisture = max(0.0, min(100.0, moisture))

    steps.append(f"[compute_substrate_moisture] moisture={moisture:.1f} pump={pump_on}")

    return {
        "substrate_moisture_pct": round(moisture, 2),
        "steps": steps,
        "events": events,
    }
