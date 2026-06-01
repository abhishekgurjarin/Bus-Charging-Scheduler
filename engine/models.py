from dataclasses import dataclass, field
from typing import List, Dict

@dataclass
class Station:
    id: str
    type: str  # 'endpoint' or 'charging'
    capacity: int
    distance_from_start: float

@dataclass
class Bus:
    id: str
    operator: str
    direction: str
    departure_time_str: str
    max_range_km: float
    departure_time_mins: int = 0  # To be parsed

@dataclass
class ScenarioConfig:
    speed_km_per_min: float
    charge_time_mins: int

@dataclass
class Scenario:
    scenario_id: str
    name: str
    config: ScenarioConfig
    weights: Dict[str, float]
    stations: List[Station]
    buses: List[Bus]
