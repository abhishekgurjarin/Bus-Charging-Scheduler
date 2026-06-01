# Bus Charging Scheduler - Project Specification and Implementation Plan

## 1. Project Specification (The Spec)

### 1.1 Overview
The goal is to build a scalable, maintainable scheduling engine for a fleet of electric buses operating on a fixed bidirectional route between Bengaluru and Kochi. The system must decide the charging plan (where to charge) and the exact charging timeline (when to charge and wait) for each bus, optimizing for minimal delays while strictly adhering to physical constraints.

### 1.2 Physical Constraints & Rules
**Environment:**
- **Route:** Bengaluru ↔ A (100km) ↔ B (120km) ↔ C (100km) ↔ D (120km) ↔ Kochi (100km). Total 540km.
- **Speed:** Constant. We will assume 60 km/h (1 km/min) for simplicity.
- **Stations:** A, B, C, D are scheduling stations. Each has exactly 1 charger.
- **Endpoints:** Bengaluru and Kochi have abundant chargers; buses leave these endpoints with a 100% full battery.

**Bus Capabilities (Hard Rules):**
1. **Range constraint:** Maximum 240 km on a full charge. A bus must never exceed this distance between charges or endpoints.
2. **Charging time:** Exactly 25 minutes, always to 100% full.
3. **Capacity constraint:** Only 1 bus per charger at any given time.
4. **Directionality:** Buses must visit stations in their route order (no backtracking).

**Optimization Goals (Soft Rules):**
1. **Individual bus:** Minimize the maximum wait time for any single bus.
2. **Operator:** Minimize wait time variance or total wait time grouped by operator (KPN, Freshbus, Flixbus) to ensure fleets run smoothly.
3. **Overall:** Minimize total transit time (or total wait time) across the entire network. These weights must be exposed in the configuration and easily tunable.

## 2. Data Structure Design (The Core)
A resilient data model is critical. Instead of hardcoding the route or assuming all chargers are identical, the scenario will be defined as a standalone JSON structure.

### 2.1 Anticipated Future Changes (Foresight)
Before defining the schema, here are anticipated changes and how the design will handle them without code rewrites:
- **Multiple chargers per station:** Handled by defining `capacity: N` for each station in the schema.
- **Different battery capacities / varying degradation:** Handled by moving `max_range_km` from global config to the individual bus object.
- **Different charging speeds / partial charging:** Handled by separating `charge_time_mins` and mapping it to specific stations or bus types.
- **New stations / changed segment distances:** Handled by defining the route as a graph of segments in the data file, rather than hardcoded logic.
- **Express / Priority buses:** Handled by adding a `priority_multiplier` to the bus object, factored into the scheduler's objective function.
- **Time-of-day cost constraints:** Handled by adding a pricing matrix in the scenario config that the scheduler can read as a penalty weight.

### 2.2 Proposed JSON Schema (Scenario File)
```json
{
  "scenario_id": "scenario_1",
  "name": "Even spacing",
  "config": {
    "speed_km_per_min": 1.0,
    "charge_time_mins": 25
  },
  "weights": {
    "individual": 1.0,
    "operator": 1.0,
    "overall": 1.0
  },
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
  "buses": [
    {
      "id": "bus-BK-01",
      "operator": "kpn",
      "direction": "Bengaluru->Kochi",
      "departure_time": "19:00",
      "max_range_km": 240
    }
  ]
}
```

## 3. Scheduler Architecture (The Engine)
**Approach:** Constraint Programming (Google OR-Tools CP-SAT)

**Why OR-Tools?** 
The prompt strictly evaluates how easily we can add rules and change weights without rewriting the core engine.
- A custom loop/Discrete Event Simulator (DES) requires rewriting the queue-picking logic (the "engine") every time a new rule is added.
- Constraint Programming (CP) perfectly decouples the rules from the solving algorithm.
- Adding a rule is just one line: `model.Add(bus1_start >= bus2_end)`.
- Changing weights is just tweaking the objective function: `model.Minimize(weight * total_wait)`.
- It guarantees mathematically valid schedules and natively handles the "who goes first" contention dynamically to optimize the global state.

**How it works:**
1. **Pre-processing:** For each bus, calculate all valid combinations of charging stops (e.g., A & C, B & D, etc.) that satisfy the 240km range constraint.
2. **Variables:**
   - Boolean variables for which valid path a bus chooses.
   - Integer variables for arrival time, wait time, charge start time, and departure time at each station.
3. **Hard Constraints:**
   - Non-overlapping intervals at stations (Interval variables + AddNoOverlap).
   - Travel time between stations is strictly enforced.
4. **Soft Constraints (Objective Function):**
   - Sum of wait times (Overall weight).
   - Maximum wait time of any bus (Individual weight).
   - Variance/Penalties for specific operators (Operator weight).

## 4. Application Stack (Python + Streamlit)
Everything will live in a single repository, deployed to Streamlit Community Cloud.

**Directory Structure:**
```
/
├── app.py                 # Streamlit UI entry point
├── engine/                # Core scheduler logic
│   ├── parser.py          # Reads JSON scenarios
│   ├── model.py           # Data classes (Bus, Station, Route)
│   └── solver.py          # OR-Tools CP-SAT model formulation
├── data/                  # The 5 scenarios in JSON format
├── requirements.txt       # pip dependencies (streamlit, ortools, pandas)
├── README.md              # Instructions
└── ARCHITECTURE.md        # Assignment write-up
```

**UI Components:**
- **Scenario Selector:** Dropdown mapped to the JSON files.
- **Input View:** Expandable section showing the raw JSON and a tabulated view of buses.
- **Bus Timetable:** A DataFrame showing [Bus ID | Operator | Path Chosen | Wait Times | Arrival Time].
- **Station Timeline:** A visual representation (or detailed table) per station (A, B, C, D) showing the exact timeline of which bus occupied the charger and when.
