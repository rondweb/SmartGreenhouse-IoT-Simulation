# Leaftix Simulator — Deterministic Scenario Catalog

This document describes all 47 deterministic scenarios defined in
`src/scenarios.yaml`. Each scenario drives a named physical narrative with a
fixed `random_seed` so that QA and iOS can reproduce the exact same event
sequence on demand.

---

## Overview

| Category | Scenario Count | IDs |
|----------|----------------|-----|
| Nominal cycles by region | 4 | 08–11 |
| Fungal pressure / disease | 3 | 12, 14–15 |
| Thermal stress (heat and cold) | 5 | 16–20 |
| VPD extremes | 2 | 21–22 |
| Light / photoperiod | 3 | 23–25 |
| Water / irrigation | 3 | 26–28 |
| CO2 / air quality | 2 | 29–30 |
| Sensor faults | 8 | 31–38 |
| Network / connectivity | 3 | 39–41 |
| Actuator faults | 4 | 42–45 |
| Multi-location / multi-zone | 2 | 46–47 |
| **Total new scenarios** | **39** | **08–47 (excl. 13)** |

Together with the 7 pre-existing scenarios (01–07), the catalog now contains
**46 scenarios**.

---

### 1. Nominal Cycles by Region (Brazil & Canada)

Stable diurnal/nocturnal cycles within ideal microgreens ranges for specific
Brazilian and Canadian localities.

| ID | Name | Region | Climate Profile | Zone | Crop | Duration |
|----|------|--------|-----------------|------|------|----------|
| `08_nominal_sao_paulo_brazil` | Nominal — São Paulo, Brazil | São Paulo, Brazil | `sao_paulo` | zone-a | microgreens_sunflower | 1440 min (24 h) |
| `09_nominal_toronto_canada` | Nominal — Toronto, Canada | Toronto, Canada | `toronto` | zone-b | microgreens_radish | 1440 min (24 h) |
| `10_nominal_vancouver_canada` | Nominal — Vancouver, Canada | Vancouver, Canada | `vancouver` | zone-c | microgreens_pea | 1440 min (24 h) |
| `11_nominal_manaus_amazon_brazil` | Nominal — Manaus, Brazil | Manaus, Brazil (Amazon) | `manaus` | zone-d | microgreens_sunflower | 1440 min (24 h) |

---

### 2. Fungal Pressure / Disease Scenarios

Scenarios that reproduce conditions favorable to fungal diseases such as
Botrytis cinerea and downy mildew.

| ID | Name | Region | Climate Profile | Zone | Crop | Duration | Key Events |
|----|------|--------|-----------------|------|------|----------|------------|
| `12_botrytis_sao_paulo_humid_night` | Botrytis — São Paulo Humid Night | São Paulo, Brazil | `sao_paulo` → `cold_front` | zone-a | microgreens_sunflower | 480 min | `set_weather_profile`, `force_high_humidity` (RH 92%) |
| `14_downy_mildew_high_humidity_warm` | Downy Mildew — Warm & Humid | Manaus, Brazil | `manaus` | zone-d | microgreens_pea | 480 min | `set_weather_profile`, `force_high_humidity` (RH 95%) |
| `15_leaf_condensation_dew_point` | Leaf Condensation — Dew Point | Generic | `cold_front` | zone-a | microgreens_sunflower | 360 min | `set_weather_profile`, `force_high_humidity` (RH 95%) |

---

### 3. Thermal Stress (Heat and Cold)

Scenarios reproducing heatwaves, cold snaps, and frost risk conditions.

| ID | Name | Region | Climate Profile | Zone | Crop | Duration | Key Events |
|----|------|--------|-----------------|------|------|----------|------------|
| `16_heatwave_rio_de_janeiro_summer` | Heatwave — Rio de Janeiro Summer | Rio de Janeiro, Brazil | `rio_de_janeiro` | zone-a | microgreens_sunflower | 360 min | `set_weather_profile`, `light_spike` (45 klux) |
| `17_heatwave_manaus_extreme` | Heatwave — Manaus Extreme | Manaus, Brazil | `manaus` | zone-d | microgreens_sunflower | 360 min | `set_weather_profile`, `light_spike` (50 klux) |
| `18_cold_snap_winnipeg_winter` | Cold Snap — Winnipeg Winter | Winnipeg, Canada | `winnipeg` | zone-b | microgreens_radish | 480 min | `set_weather_profile` |
| `19_cold_snap_yellowknife_subarctic` | Cold Snap — Yellowknife Subarctic | Yellowknife, Canada | `yellowknife` | zone-b | microgreens_radish | 480 min | `set_weather_profile` |
| `20_frost_risk_porto_alegre_winter` | Frost Risk — Porto Alegre Winter | Porto Alegre, Brazil | `porto_alegre` | zone-a | microgreens_sunflower | 480 min | `set_weather_profile`, `force_high_humidity` (RH 90%) |

---

### 4. VPD Extremes

Scenarios reproducing very high or very low Vapor Pressure Deficit conditions.

| ID | Name | Region | Climate Profile | Zone | Crop | Duration | Key Events |
|----|------|--------|-----------------|------|------|----------|------------|
| `21_vpd_high_dry_brasilia` | High VPD — Dry Brasilia | Brasilia, Brazil | `brasilia` | zone-c | microgreens_sunflower | 360 min | `set_weather_profile` |
| `22_vpd_low_stagnant_air` | Low VPD — Stagnant Air | Vancouver, Canada | `vancouver` | zone-c | microgreens_pea | 360 min | `set_weather_profile`, `force_high_humidity` (RH 88%) |

---

### 5. Light / Photoperiod Scenarios

Scenarios reproducing lighting failures, light spikes, and curtain issues.

| ID | Name | Region | Climate Profile | Zone | Crop | Duration | Key Events |
|----|------|--------|-----------------|------|------|----------|------------|
| `23_light_failure_photoperiod` | Light Failure — Photoperiod Blackout | Generic | `mediterranean` | zone-a | microgreens_sunflower | 360 min | `light_spike` (0 klux) |
| `24_light_spike_burn_risk` | Light Spike — Burn Risk | Generic | `mediterranean` | zone-a | microgreens_sunflower | 360 min | `set_weather_profile`, `light_spike` (60 klux) |
| `25_curtain_stuck_closed_light_stress` | Curtain Stuck Closed — Light Stress | Generic | `mediterranean` | zone-a | microgreens_sunflower | 360 min | `set_weather_profile`, fault `actuator_ineffective` (curtain) |

---

### 6. Water / Irrigation Scenarios

Scenarios reproducing irrigation pump failures, overwatering, and dryout.

| ID | Name | Region | Climate Profile | Zone | Crop | Duration | Faults |
|----|------|--------|-----------------|------|------|----------|--------|
| `26_irrigation_failure_substrate_dryout` | Irrigation Failure — Substrate Dryout | Generic | `mediterranean` | zone-a | microgreens_sunflower | 480 min | `actuator_ineffective` (pump, t=60–420 min) |
| `27_overwatering_substrate_saturation` | Overwatering — Substrate Saturation | Generic | `mediterranean` | zone-a | microgreens_pea | 480 min | `actuator_ineffective` (ventilation, t=60–420 min) |
| `28_pump_actuator_stuck_off_during_heatwave` | Pump Stuck OFF During Heatwave | Generic | `summer_humid` | zone-a | microgreens_sunflower | 360 min | `set_weather_profile`, `light_spike`, fault `actuator_ineffective` (pump, t=30–300 min) |

---

### 7. CO2 / Air Quality Scenarios

Scenarios reproducing CO2 accumulation and sensor spikes.

| ID | Name | Region | Climate Profile | Zone | Crop | Duration | Faults |
|----|------|--------|-----------------|------|------|----------|--------|
| `29_co2_accumulation_poor_ventilation` | CO2 Accumulation — Poor Ventilation | Generic | `mediterranean` | zone-a | microgreens_sunflower | 360 min | `actuator_ineffective` (ventilation, t=60–300 min) |
| `30_co2_sensor_spike` | CO2 Sensor Spike (5000 ppm) | Generic | `mediterranean` | zone-a | microgreens_sunflower | 60 min | `sensor_spike` (co2_ppm=5000.0, t=20 min) |

---

### 8. Sensor Faults

Scenarios reproducing stuck sensors and outlier spikes for all sensor types.

| ID | Name | Sensor | Value | Zone | Duration | Fault |
|----|------|--------|-------|------|----------|-------|
| `31_sensor_stuck_air_temp` | Stuck Air Temperature | `air_temp_c` | 22.0 C | zone-a | 120 min | `sensor_stuck` (t=30–75 min) |
| `32_sensor_stuck_rh` | Stuck Relative Humidity | `relative_humidity_pct` | 65.0% | zone-a | 120 min | `sensor_stuck` (t=30–75 min) |
| `33_sensor_stuck_substrate_moisture` | Stuck Substrate Moisture | `substrate_moisture_pct` | 50.0% | zone-a | 120 min | `sensor_stuck` (t=30–75 min) |
| `34_sensor_stuck_light` | Stuck Light | `light_klux` | 0.0 klux | zone-a | 120 min | `sensor_stuck` (t=30–75 min) |
| `35_sensor_stuck_co2` | Stuck CO2 | `co2_ppm` | 400.0 ppm | zone-a | 120 min | `sensor_stuck` (t=30–75 min) |
| `36_sensor_spike_air_temp` | Spike Air Temperature | `air_temp_c` | 85.0 C | zone-a | 60 min | `sensor_spike` (t=20 min) |
| `37_sensor_spike_rh` | Spike Relative Humidity | `relative_humidity_pct` | 150.0% | zone-a | 60 min | `sensor_spike` (t=20 min) |
| `38_sensor_spike_substrate` | Spike Substrate Moisture | `substrate_moisture_pct` | 200.0% | zone-a | 60 min | `sensor_spike` (t=20 min) |

---

### 9. Network / Connectivity Scenarios

Scenarios reproducing network dropouts, flapping, and power outages.

| ID | Name | Zone | Duration | Faults |
|----|------|------|----------|--------|
| `39_network_dropout_extended` | Network Dropout — Extended (40 min) | zone-a | 60 min | `network_dropout` (t=10–50 min) |
| `40_network_flapping` | Network Flapping — Multiple Short Dropouts | zone-a | 120 min | `network_dropout` (t=20–30, 70–80, 110–115 min) |
| `41_power_outage_simulation` | Power Outage Simulation | zone-a | 120 min | `network_dropout` (t=30–120 min) |

---

### 10. Actuator Fault Scenarios

Scenarios reproducing stuck ventilation and curtain actuators.

| ID | Name | Region | Climate Profile | Zone | Duration | Fault |
|----|------|--------|-----------------|------|----------|-------|
| `42_vent_stuck_off_during_heatwave` | Vent Stuck OFF During Heatwave | Generic | `summer_humid` | zone-a | 360 min | `actuator_ineffective` (ventilation, t=30–300 min) |
| `43_vent_stuck_on_overcooling` | Vent Stuck ON — Overcooling | Generic | `mediterranean` | zone-a | 360 min | `actuator_ineffective` (ventilation, t=60–300 min) |
| `44_curtain_stuck_open_heat_stress` | Curtain Stuck OPEN — Heat Stress | Generic | `mediterranean` | zone-a | 360 min | `actuator_ineffective` (curtain, t=30–300 min) |
| `45_curtain_stuck_closed_light_deficit` | Curtain Stuck CLOSED — Light Deficit | Generic | `mediterranean` | zone-a | 360 min | `actuator_ineffective` (curtain, t=30–300 min) |

---

### 11. Multi-location / Multi-zone Comparison Scenarios

Scenarios for comparing agronomic responses across different climates and zones.

| ID | Name | Region(s) | Climate Profile | Zone | Duration | Events |
|----|------|-----------|-----------------|------|----------|--------|
| `46_brazil_vs_canada_winter_comparison` | Brazil vs Canada — Winter Comparison | São Paulo vs Winnipeg | `sao_paulo` | zone-a | 1440 min | None (nominal) |
| `47_multi_zone_climate_gradient` | Multi-zone Climate Gradient | Mediterranean → Manaus → Toronto → Winnipeg | `mediterranean` → `manaus` → `toronto` → `winnipeg` | zone-a | 1440 min | `set_weather_profile` at t=300, 600, 900 min |

---

## Pre-existing Scenarios (01–07)

| ID | Name | Description |
|----|------|-------------|
| `01_nominal_microgreens` | Nominal Microgreens | Stable diurnal/nocturnal cycle within ideal microgreens range |
| `02_botrytis_fungal_window` | Botrytis Fungal Window | Nighttime temp drop, RH > 88%, VPD < 0.4 kPa |
| `03_heatwave_vpd_spike` | Heatwave VPD Spike | Light and external temperature spike, VPD > 1.8 kPa |
| `04_sensor_stuck_freeze` | Sensor Stuck Freeze | Humidity sensor frozen at 62.4% for 45 min |
| `05_sensor_spike_outlier` | Sensor Spike Outlier | Single absurd reading (air_temp_c = 128.5 C) |
| `06_network_dropout_offline` | Network Dropout Offline | Node stops publishing MQTT for 20 min |
| `07_actuator_ineffectiveness` | Actuator Ineffectiveness | Ventilation commanded on but no physical effect |

---

## Climate Profiles Reference

The following weather profiles are available in `src/weather_provider.py`
(synthetic mode, parametric diurnal sine wave):

### Brazil

| Profile | Temp Base (°C) | Temp Amp (°C) | RH Base (%) | RH Amp (%) | Characteristics |
|---------|----------------|---------------|-------------|------------|-----------------|
| `sao_paulo` | 21.0 | 8.0 | 70.0 | 18.0 | Subtropical, moderate humidity |
| `rio_de_janeiro` | 25.0 | 6.0 | 78.0 | 12.0 | Tropical coastal, warm and humid |
| `manaus` | 27.0 | 3.0 | 85.0 | 8.0 | Amazon, hot, very humid, minimal diurnal variation |
| `porto_alegre` | 17.0 | 9.0 | 75.0 | 20.0 | Temperate south, cold in winter |
| `salvador` | 26.0 | 4.0 | 80.0 | 10.0 | Northeast tropical, humid |
| `brasilia` | 20.0 | 11.0 | 60.0 | 25.0 | Plateau, high thermal amplitude, dry |

### Canada

| Profile | Temp Base (°C) | Temp Amp (°C) | RH Base (%) | RH Amp (%) | Characteristics |
|---------|----------------|---------------|-------------|------------|-----------------|
| `toronto` | 10.0 | 10.0 | 70.0 | 15.0 | Humid continental, four seasons |
| `vancouver` | 11.0 | 6.0 | 80.0 | 10.0 | Oceanic coastal, mild and humid |
| `winnipeg` | -8.0 | 10.0 | 70.0 | 15.0 | Prairies, rigorous winter |
| `yellowknife` | -15.0 | 8.0 | 65.0 | 12.0 | Sub-arctic, extreme cold |

### Pre-existing

| Profile | Temp Base (°C) | Temp Amp (°C) | RH Base (%) | RH Amp (%) |
|---------|----------------|---------------|-------------|------------|
| `mediterranean` | 18.0 | 10.0 | 55.0 | 20.0 |
| `summer_humid` | 26.0 | 7.0 | 75.0 | 12.0 |
| `cold_front` | 0.0 | 5.0 | 85.0 | 10.0 |
| `montreal_winter` | -5.0 | 8.0 | 65.0 | 15.0 |

---

## How to Run Scenarios

### Via CLI

```bash
cd /workspace/src
PYTHONPATH=.. python3 main.py \
  --scenario 08_nominal_sao_paulo_brazil \
  --time-scale 60 \
  --cycle 1 \
  --broker localhost \
  --port 1883 \
  --api-port 8085
```

### Via Control API

```bash
# List available scenarios
curl http://localhost:8085/scenarios

# Switch to a specific scenario
curl -X POST http://localhost:8085/control/scenario \
  -H "Content-Type: application/json" \
  -d '{"scenario_id": "08_nominal_sao_paulo_brazil"}'
```

### Via Docker Compose

```bash
docker-compose up -d --build
curl -X POST http://localhost:8085/control/scenario \
  -H "Content-Type: application/json" \
  -d '{"scenario_id": "16_heatwave_rio_de_janeiro_summer"}'
```

---

## Validation Expectations

Each scenario is designed to validate specific GaiaOS / iOS behaviors:

- **Nominal cycles**: Verify stable telemetry within expected agronomic ranges for each region.
- **Fungal scenarios**: Verify Botrytis/downy mildew risk alerts trigger when RH > 88–95% and VPD < 0.4 kPa.
- **Thermal stress**: Verify temperature alarms trigger outside crop-specific min/max thresholds.
- **VPD extremes**: Verify VPD-based transpiration and water-stress alerts.
- **Light scenarios**: Verify PPFD drop alerts and etiolation risk detection.
- **Irrigation scenarios**: Verify substrate moisture dryout/saturation alerts.
- **CO2 scenarios**: Verify CO2 accumulation alerts and quality filter behavior.
- **Sensor faults**: Verify GaiaOS raises "stuck sensor" diagnostics (not agronomic alerts) and discards outlier spikes.
- **Network scenarios**: Verify offline/online status transitions in GaiaOS and iOS.
- **Actuator faults**: Verify actuator-failure alerts when commanded actuators produce no physical effect.
- **Multi-zone**: Verify cross-zone alert correlation and climate gradient handling.

---

## Determinism

All scenarios use a fixed `random_seed` (prime numbers from 29 to 223) to guarantee
identical event sequences across runs. The scenario engine (`src/scenario_runner.py`)
creates a deterministic `random.Random(random_seed)` instance per scenario.

---

## File Locations

- Scenario definitions: `src/scenarios.yaml`
- Weather profiles: `src/weather_provider.py`
- Scenario engine: `src/scenario_runner.py`
- Fault injection: `src/fault_injector.py`
- Zone definitions: `src/zones_generator.py`
- Zone model: `src/zones/zone.py`