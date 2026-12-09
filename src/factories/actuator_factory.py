from typing import Dict, Type

ACTUATOR_REGISTRY: Dict[str, Type] = {}


def register_actuator(actuator_name):
    def decorator(cls):
        ACTUATOR_REGISTRY[actuator_name] = cls
        return cls

    return decorator


from actuators.curtain_actuator import CurtainActuator  # noqa: F401
from actuators.pump_actuator import (
    PumpActuator,
)  # noqa: F401  (self-registers via @register_actuator)

# Import actuator modules AFTER register_actuator is defined to avoid
# circular import (vent/pump modules import register_actuator from here)
from actuators.vent_actuator import (
    VentActuator,
)  # noqa: F401  (self-registers via @register_actuator)

# Explicit registration (curtain does not self-register; vent/pump do via decorator)
register_actuator("vent")(VentActuator)
register_actuator("pump")(PumpActuator)
register_actuator("curtain")(CurtainActuator)

from actuators.actuator import Actuator  # noqa: E402


def actuator_factory(actuator_type: str) -> Actuator:
    actuator_class = ACTUATOR_REGISTRY.get(actuator_type)
    if not actuator_class:
        raise ValueError(f"Unknown actuator type: {actuator_type}")
    return Actuator(actuator_class())
