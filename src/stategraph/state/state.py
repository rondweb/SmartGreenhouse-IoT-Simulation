from typing   import Annotated, TypedDict, List, Dict, Any
from operator import add

class State(TypedDict):
    # ---- Identification / control context ----
    zone:             str
    zone_id:          str
    tenant_id:        str
    site_id:          str
    device_id:        str
    crop_profile:     str
    scenario_id:      str
    mode:             str            # "local_rules" | "gaiaos_controlled"
    time_scale:       float
    simulated_ts:     Any            # datetime of the simulation clock
    timestamp:        str            # ISO-8601 UTC string for the payload

    # ---- Environment / physical readings ----
    light_klux:            float
    light_delta:           float
    ppfd_umol_m2_s:        float
    air_temp_c:            float
    delta_temp:            float
    leaf_temp_c:           float
    co2_ppm:               float
    relative_humidity_pct: float
    substrate_moisture_pct: float
    evaporation_rate:      float
    dew_point_c:           float
    vpd_kpa:               float
    energy_wh:             float

    # ---- Actuators ----
    ventilation_on:        bool
    irrigation_pump_on:    bool
    curtain_pct:           int

    # ---- External weather (gradient driver) ----
    external_temp_c:       float
    external_rh_pct:       float
    external_co2_ppm:      float

    # ---- Topology ----
    neighbors:        List[str]
    env:              Dict[str, float]

    # ---- Graph bookkeeping ----
    steps:            Annotated[List[str], add]   # trace for sequential execution
    events:           Annotated[List[str], add]   # critical active events
    payload:          float
    type:             str

    # ---- Quality / fault injection ----
    quality_flags:    Dict[str, Any]
    is_interpolated:  bool
    sensor_fault:     Any
