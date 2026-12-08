from common_interfaces          import ActuatorType
from factories.actuator_factory import register_actuator


@register_actuator("curtain")
class CurtainActuator(ActuatorType):
    def __init__(self):
        self.powered = False
        self.pct = 0
        self.power_rating = 2.0  # Wh

    def switch(self):
        self.powered = not self.powered

    def is_on(self) -> bool:
        return self.powered

    def get_consume(self) -> float:
        return self.power_rating if self.powered else 0.0

    def get_actuatortype(self) -> str:
        return "curtain"

    def to_dict(self) -> dict:
        return {
            "powered": self.powered,
            "power_rating": self.power_rating,
            "pct": self.pct,
        }

    @staticmethod
    def from_dict(data: dict) -> "CurtainActuator":
        actuator = CurtainActuator()
        actuator.powered = data.get("powered", False)
        actuator.power_rating = data.get("power_rating", 2.0)
        actuator.pct = data.get("pct", 0)
        return actuator
