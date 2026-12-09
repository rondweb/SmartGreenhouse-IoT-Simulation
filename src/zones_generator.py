from factories.actuator_factory import actuator_factory
from factories.sensor_factory import sensor_factory
from zones.zone import Zone

ENV_DEFAULTS = dict(
    k_temp=0.4,
    k_fan=0.02,
    act_threshold_temp=30.0,
    min_temp=18.0,
    max_temp=32.0,
    evap_coeff=0.10,
    evap_offset=1.5,
    pump_gain=5.0,
    act_threshold_humidity=60.0,
    min_hum=50.0,
    max_hum=80.0,
    min_ppm=400.0,
    max_ppm=1300.0,
    k_air=0.03,
    k_fan_air=0.015,
    act_threshold_air=900.0,
    idle_power=6.3,
    power_rating_vent=8.0,
    power_rating_pump=12.0,
    ppfd_per_klux=18.0,
    leaf_temp_coeff=0.15,
    transpiration_coeff=0.05,
    substrate_drain_coeff=0.02,
    substrate_evap_coeff=0.01,
    pump_moisture_gain=15.0,
    vent_rh_reduction=4.0,
    vent_co2_reduction=30.0,
    vent_temp_coeff=0.25,
    circadian_temp_amplitude=5.0,
    circadian_rh_amplitude=12.0,
)


def create_zones(tenant_id="leaftix", site_id="gaia-farm-01"):
    def _mk_sensor(ftype, **kwargs):
        state_val = kwargs.pop("state", None)
        s = sensor_factory(ftype, **kwargs)
        if state_val is not None:
            s.sensor_type.state = state_val
        return s

    def zone(
        name,
        zone_id,
        device_id,
        crop_profile,
        fw,
        temp_cfg,
        hum_cfg,
        aq_cfg,
        light_klux,
        substrate_pct,
        actuators,
        neighbors,
    ):
        return Zone(
            name=name,
            zone_id=zone_id,
            tenant_id=tenant_id,
            site_id=site_id,
            device_id=device_id,
            crop_profile=crop_profile,
            firmware_version=fw,
            sensors=[
                _mk_sensor(
                    "thermometer",
                    min_temp=temp_cfg["min_temp"],
                    max_temp=temp_cfg["max_temp"],
                    k=temp_cfg["k"],
                    k_fan=temp_cfg["k_fan"],
                    act_threshold=temp_cfg["act_threshold"],
                    state=temp_cfg["state"],
                ),
                _mk_sensor(
                    "humidity",
                    min_hum=hum_cfg["min_hum"],
                    max_hum=hum_cfg["max_hum"],
                    evap_coeff=hum_cfg["evap_coeff"],
                    evap_offset=hum_cfg["evap_offset"],
                    pump_gain=hum_cfg["pump_gain"],
                    act_threshold=hum_cfg["act_threshold"],
                    state=hum_cfg["state"],
                ),
                _mk_sensor(
                    "air_quality",
                    min_ppm=aq_cfg["min_ppm"],
                    max_ppm=aq_cfg["max_ppm"],
                    k=aq_cfg["k"],
                    k_fan=aq_cfg["k_fan"],
                    act_threshold=aq_cfg["act_threshold"],
                    state=aq_cfg["state"],
                ),
                _mk_sensor("light", state=light_klux),
                _mk_sensor("energy_consume", state=0.0),
                _mk_sensor(
                    "substrate_moisture",
                    min_pct=20.0,
                    max_pct=80.0,
                    state=substrate_pct,
                ),
            ],
            actuators=actuators,
            neighbors=neighbors,
        )

    VENT_PUMP_CURTAIN = [
        actuator_factory("vent"),
        actuator_factory("pump"),
        actuator_factory("curtain"),
    ]

    zone_A = zone(
        "zone-a",
        "zone-a",
        "biostick-sim-zone-a-01",
        "microgreens_sunflower",
        "sim-0.1.0",
        temp_cfg=dict(
            min_temp=18.0,
            max_temp=32.0,
            k=0.4,
            k_fan=0.02,
            act_threshold=30.0,
            state=22.0,
        ),
        hum_cfg=dict(
            min_hum=50.0,
            max_hum=80.0,
            evap_coeff=0.10,
            evap_offset=1.5,
            pump_gain=5.0,
            act_threshold=60.0,
            state=65.0,
        ),
        aq_cfg=dict(
            min_ppm=400.0,
            max_ppm=1300.0,
            k=0.03,
            k_fan=0.015,
            act_threshold=900.0,
            state=650.0,
        ),
        light_klux=10.0,
        substrate_pct=65.0,
        actuators=list(VENT_PUMP_CURTAIN),
        neighbors=["zone-b", "zone-d"],
    )

    zone_B = zone(
        "zone-b",
        "zone-b",
        "biostick-sim-zone-b-01",
        "microgreens_radish",
        "sim-0.1.0",
        temp_cfg=dict(
            min_temp=16.0,
            max_temp=28.0,
            k=0.3,
            k_fan=0.02,
            act_threshold=26.0,
            state=20.0,
        ),
        hum_cfg=dict(
            min_hum=45.0,
            max_hum=75.0,
            evap_coeff=0.07,
            evap_offset=1.3,
            pump_gain=5.5,
            act_threshold=55.0,
            state=60.0,
        ),
        aq_cfg=dict(
            min_ppm=400.0,
            max_ppm=1400.0,
            k=0.03,
            k_fan=0.015,
            act_threshold=950.0,
            state=700.0,
        ),
        light_klux=8.0,
        substrate_pct=60.0,
        actuators=list(VENT_PUMP_CURTAIN),
        neighbors=["zone-a", "zone-e"],
    )

    zone_C = zone(
        "zone-c",
        "zone-c",
        "biostick-sim-zone-c-01",
        "microgreens_pea",
        "sim-0.1.0",
        temp_cfg=dict(
            min_temp=20.0,
            max_temp=30.0,
            k=0.35,
            k_fan=0.02,
            act_threshold=28.0,
            state=23.0,
        ),
        hum_cfg=dict(
            min_hum=55.0,
            max_hum=85.0,
            evap_coeff=0.08,
            evap_offset=1.2,
            pump_gain=5.0,
            act_threshold=65.0,
            state=70.0,
        ),
        aq_cfg=dict(
            min_ppm=400.0,
            max_ppm=1200.0,
            k=0.02,
            k_fan=0.01,
            act_threshold=850.0,
            state=600.0,
        ),
        light_klux=12.0,
        substrate_pct=70.0,
        actuators=list(VENT_PUMP_CURTAIN),
        neighbors=["zone-d"],
    )

    zone_D = zone(
        "zone-d",
        "zone-d",
        "biostick-sim-zone-d-01",
        "microgreens_sunflower",
        "sim-0.1.0",
        temp_cfg=dict(
            min_temp=18.0,
            max_temp=32.0,
            k=0.4,
            k_fan=0.02,
            act_threshold=30.0,
            state=21.0,
        ),
        hum_cfg=dict(
            min_hum=50.0,
            max_hum=80.0,
            evap_coeff=0.10,
            evap_offset=1.5,
            pump_gain=5.0,
            act_threshold=60.0,
            state=62.0,
        ),
        aq_cfg=dict(
            min_ppm=400.0,
            max_ppm=1300.0,
            k=0.03,
            k_fan=0.015,
            act_threshold=900.0,
            state=680.0,
        ),
        light_klux=10.0,
        substrate_pct=62.0,
        actuators=list(VENT_PUMP_CURTAIN),
        neighbors=["zone-a", "zone-c"],
    )

    zone_E = zone(
        "zone-e",
        "zone-e",
        "biostick-sim-zone-e-01",
        "microgreens_radish",
        "sim-0.1.0",
        temp_cfg=dict(
            min_temp=16.0,
            max_temp=28.0,
            k=0.35,
            k_fan=0.02,
            act_threshold=26.0,
            state=19.0,
        ),
        hum_cfg=dict(
            min_hum=45.0,
            max_hum=75.0,
            evap_coeff=0.07,
            evap_offset=1.3,
            pump_gain=5.5,
            act_threshold=55.0,
            state=58.0,
        ),
        aq_cfg=dict(
            min_ppm=400.0,
            max_ppm=1400.0,
            k=0.03,
            k_fan=0.015,
            act_threshold=950.0,
            state=650.0,
        ),
        light_klux=8.0,
        substrate_pct=58.0,
        actuators=list(VENT_PUMP_CURTAIN),
        neighbors=["zone-b"],
    )

    return {
        "zone-a": zone_A,
        "zone-b": zone_B,
        "zone-c": zone_C,
        "zone-d": zone_D,
        "zone-e": zone_E,
    }
