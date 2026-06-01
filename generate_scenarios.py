import json
import os

def create_base_scenario(scenario_id, name, weights=None):
    if weights is None:
        weights = {"individual": 1.0, "operator": 1.0, "overall": 1.0}
        
    return {
        "scenario_id": scenario_id,
        "name": name,
        "config": {
            "speed_km_per_min": 1.0,
            "charge_time_mins": 25
        },
        "weights": weights,
        "route": {
            "stations": [
                { "id": "Bengaluru", "type": "endpoint", "capacity": 999, "distance_from_start": 0 },
                { "id": "A", "type": "charging", "capacity": 1, "distance_from_start": 100 },
                { "id": "B", "type": "charging", "capacity": 1, "distance_from_start": 220 },
                { "id": "C", "type": "charging", "capacity": 1, "distance_from_start": 320 },
                { "id": "D", "type": "charging", "capacity": 1, "distance_from_start": 440 },
                { "id": "Kochi", "type": "endpoint", "capacity": 999, "distance_from_start": 540 }
            ]
        },
        "buses": []
    }

def add_bus(scenario, bus_id, operator, direction, departure_time):
    scenario["buses"].append({
        "id": bus_id,
        "operator": operator,
        "direction": direction,
        "departure_time": departure_time,
        "max_range_km": 240
    })

scenarios = []

# Scenario 1 - Even spacing
s1 = create_base_scenario("scenario_1", "Scenario 1 - Even spacing")
s1_buses_bk = [
    ("01", "kpn", "19:00"), ("02", "freshbus", "19:15"), ("03", "flixbus", "19:30"),
    ("04", "kpn", "19:45"), ("05", "freshbus", "20:00"), ("06", "flixbus", "20:15"),
    ("07", "kpn", "20:30"), ("08", "freshbus", "20:45"), ("09", "flixbus", "21:00"),
    ("10", "kpn", "21:15")
]
s1_buses_kb = [
    ("01", "freshbus", "19:00"), ("02", "flixbus", "19:15"), ("03", "kpn", "19:30"),
    ("04", "freshbus", "19:45"), ("05", "flixbus", "20:00"), ("06", "kpn", "20:15"),
    ("07", "freshbus", "20:30"), ("08", "flixbus", "20:45"), ("09", "kpn", "21:00"),
    ("10", "freshbus", "21:15")
]
for idx, op, time in s1_buses_bk: add_bus(s1, f"bus-BK-{idx}", op, "Bengaluru->Kochi", time)
for idx, op, time in s1_buses_kb: add_bus(s1, f"bus-KB-{idx}", op, "Kochi->Bengaluru", time)
scenarios.append(s1)

# Scenario 2 - Bunched start
s2 = create_base_scenario("scenario_2", "Scenario 2 - Bunched start")
s2_buses_bk = [
    ("01", "kpn", "19:00"), ("02", "freshbus", "19:08"), ("03", "flixbus", "19:16"),
    ("04", "kpn", "19:24"), ("05", "freshbus", "19:32"), ("06", "flixbus", "19:40"),
    ("07", "kpn", "19:48"), ("08", "freshbus", "20:03"), ("09", "flixbus", "20:18"),
    ("10", "kpn", "20:33")
]
s2_buses_kb = [
    ("01", "freshbus", "19:00"), ("02", "flixbus", "19:08"), ("03", "kpn", "19:16"),
    ("04", "freshbus", "19:24"), ("05", "flixbus", "19:32"), ("06", "kpn", "19:40"),
    ("07", "freshbus", "19:48"), ("08", "flixbus", "20:03"), ("09", "kpn", "20:18"),
    ("10", "freshbus", "20:33")
]
for idx, op, time in s2_buses_bk: add_bus(s2, f"bus-BK-{idx}", op, "Bengaluru->Kochi", time)
for idx, op, time in s2_buses_kb: add_bus(s2, f"bus-KB-{idx}", op, "Kochi->Bengaluru", time)
scenarios.append(s2)

# Scenario 3 - Asymmetric load
s3 = create_base_scenario("scenario_3", "Scenario 3 - Asymmetric load")
s3_buses_bk = s1_buses_bk  # Same as S1
s3_buses_kb = [
    ("01", "freshbus", "19:00"), ("02", "flixbus", "19:35"), ("03", "kpn", "20:10"),
    ("04", "freshbus", "20:45")
]
for idx, op, time in s3_buses_bk: add_bus(s3, f"bus-BK-{idx}", op, "Bengaluru->Kochi", time)
for idx, op, time in s3_buses_kb: add_bus(s3, f"bus-KB-{idx}", op, "Kochi->Bengaluru", time)
scenarios.append(s3)

# Scenario 4 - Operator-heavy
s4 = create_base_scenario("scenario_4", "Scenario 4 - Operator-heavy", weights={"individual": 1.0, "operator": 2.0, "overall": 1.0})
s4_buses_bk = [
    ("01", "kpn", "19:00"), ("02", "kpn", "19:15"), ("03", "kpn", "19:30"),
    ("04", "kpn", "19:45"), ("05", "kpn", "20:00"), ("06", "kpn", "20:15"),
    ("07", "kpn", "20:30"), ("08", "kpn", "20:45"), ("09", "freshbus", "21:00"),
    ("10", "flixbus", "21:15")
]
s4_buses_kb = s1_buses_kb  # Same as S1
for idx, op, time in s4_buses_bk: add_bus(s4, f"bus-BK-{idx}", op, "Bengaluru->Kochi", time)
for idx, op, time in s4_buses_kb: add_bus(s4, f"bus-KB-{idx}", op, "Kochi->Bengaluru", time)
scenarios.append(s4)

# Scenario 5 - Worst case convergence
s5 = create_base_scenario("scenario_5", "Scenario 5 - Worst case convergence")
s5_buses_bk = [
    ("01", "kpn", "19:00"), ("02", "freshbus", "19:08"), ("03", "flixbus", "19:16"),
    ("04", "kpn", "19:24"), ("05", "freshbus", "19:32"), ("06", "flixbus", "19:40"),
    ("07", "kpn", "19:48"), ("08", "freshbus", "19:56"), ("09", "flixbus", "20:04"),
    ("10", "kpn", "20:12")
]
s5_buses_kb = [
    ("01", "freshbus", "19:00"), ("02", "flixbus", "19:08"), ("03", "kpn", "19:16"),
    ("04", "freshbus", "19:24"), ("05", "flixbus", "19:32"), ("06", "kpn", "19:40"),
    ("07", "freshbus", "19:48"), ("08", "flixbus", "19:56"), ("09", "kpn", "20:04"),
    ("10", "freshbus", "20:12")
]
for idx, op, time in s5_buses_bk: add_bus(s5, f"bus-BK-{idx}", op, "Bengaluru->Kochi", time)
for idx, op, time in s5_buses_kb: add_bus(s5, f"bus-KB-{idx}", op, "Kochi->Bengaluru", time)
scenarios.append(s5)

os.makedirs('data', exist_ok=True)
for scenario in scenarios:
    filepath = os.path.join('data', f"{scenario['scenario_id']}.json")
    with open(filepath, 'w') as f:
        json.dump(scenario, f, indent=2)

print("Scenarios generated.")
