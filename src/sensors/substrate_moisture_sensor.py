from common_interfaces        import BasicSensor
from random                   import uniform


class SubstrateMoistureSensor(BasicSensor):
    def __init__(self, min_pct=20.0, max_pct=80.0, state=60.0):
        self.state = state if state is not None else uniform(min_pct, max_pct)
        self.min_pct = min_pct
        self.max_pct = max_pct

    def receive_data(self, received_data: float):
        self.state = received_data

    def get_state(self) -> float:
        return self.state

    def get_sensortype(self) -> str:
        return "substrate_moisture"

    def to_dict(self) -> dict:
        return {
            "state": self.state,
            "min_pct": self.min_pct,
            "max_pct": self.max_pct,
        }

    @staticmethod
    def from_dict(data: dict) -> "SubstrateMoistureSensor":
        sensor = SubstrateMoistureSensor(
            min_pct=data["min_pct"], max_pct=data["max_pct"], state=data["state"],
        )
        return sensor
