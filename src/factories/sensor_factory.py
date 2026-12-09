from sensors.sensor import Sensor
from sensors.substrate_moisture_sensor import SubstrateMoistureSensor
from typing         import Dict, Type

SENSOR_REGISTRY: Dict[str, Type[Sensor]] = {}

def register_sensor(sensor_name): 
    def decorator(cls): 
        SENSOR_REGISTRY[sensor_name] = cls
        return cls
    return decorator

# Import built-in sensor modules so their @register_sensor decorators execute
from sensors.thermometer_sensor import ThermometerSensor   # noqa: F401
from sensors.humidity_sensor import HumiditySensor         # noqa: F401
from sensors.light_sensor import LightSensor               # noqa: F401
from sensors.airquality_sensor import AirQualitySensor     # noqa: F401
from sensors.energy_consume_sensor import EnergyConsumeSensor  # noqa: F401
# Register the new virtual substrate moisture sensor explicitly
register_sensor("substrate_moisture")(SubstrateMoistureSensor)

def sensor_factory(sensor_type: str, *args, **kwargs) -> Sensor: 
    sensor_class = SENSOR_REGISTRY.get(sensor_type)  
    if not sensor_class: 
        raise ValueError(f"Unknown sensor type: {sensor_type}")
    instance = sensor_class(*args, **kwargs)
    return Sensor(instance)
