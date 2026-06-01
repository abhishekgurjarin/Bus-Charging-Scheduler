import json
from typing import Dict
from engine.models import Scenario, ScenarioConfig, Station, Bus

def parse_time(time_str: str) -> int:
    """Convert 'HH:MM' to minutes past midnight."""
    h, m = map(int, time_str.split(':'))
    return h * 60 + m

def format_time(mins: int) -> str:
    """Convert minutes past midnight to 'HH:MM'."""
    h = (mins // 60) % 24
    m = mins % 60
    return f"{h:02d}:{m:02d}"

def load_scenario(filepath: str) -> Scenario:
    with open(filepath, 'r') as f:
        data = json.load(f)
        
    config = ScenarioConfig(**data['config'])
    weights = data['weights']
    
    stations = [Station(**s) for s in data['route']['stations']]
    
    buses = []
    for b in data['buses']:
        bus = Bus(
            id=b['id'],
            operator=b['operator'],
            direction=b['direction'],
            departure_time_str=b['departure_time'],
            max_range_km=b['max_range_km']
        )
        bus.departure_time_mins = parse_time(bus.departure_time_str)
        buses.append(bus)
        
    return Scenario(
        scenario_id=data['scenario_id'],
        name=data['name'],
        config=config,
        weights=weights,
        stations=stations,
        buses=buses
    )
