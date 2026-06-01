# Architecture & Design Decisions

## 1. Scheduling Framework: Constraint Programming (CP-SAT)
We chose Google OR-Tools and its Constraint Programming SAT (CP-SAT) solver for the scheduling engine over a Discrete Event Simulation (DES) or a custom heuristic loop. 

**Why it's the right fit:**
In a custom loop, the "engine" contains the rules (e.g., pulling buses from a queue, checking times, deciding who goes first). If you want to add a new rule, you have to rewrite the engine logic. 
In Constraint Programming, the rules are decoupled from the solving engine. We just declare variables (arrival time, wait time) and equations (Wait >= 0, Arrival = PrevDeparture + TravelTime). The solver handles the rest. This satisfies the primary requirement: *Adding a new rule must not require rewriting the engine.*

## 2. Data Structure Design
The state of the world, including the map, speeds, and rules, is not hardcoded. The scenario JSON acts as the source of truth.
**Schema Summary:**
- `config`: Global simulation variables like `charge_time_mins` and `speed_km_per_min`.
- `weights`: Soft constraints (`individual`, `operator`, `overall`) tuning the objective function.
- `route.stations`: A list of stations defining `distance_from_start` and `capacity` (chargers). By defining the route as a linear line of distances, we trivially support bidirectional travel without needing complex graph routing.
- `buses`: A list of buses with their `max_range_km` and `departure_time`.

### 2.1 Anticipated Future Changes
A strong data structure anticipates changes without requiring code rewrites. Here is how our design handles potential future requirements:

1. **Adding a new station / Changing segment distances:**
   *How to handle:* Just add a new object to the `route.stations` array in the JSON and define its `distance_from_start`. The solver calculates travel times dynamically based on distance differences. No code changes needed.
2. **Double the chargers at a specific station:**
   *How to handle:* Change the `"capacity": 1` to `"capacity": 2` for that station in the JSON. The solver currently enforces `AddNoOverlap` for 1 charger, but this can easily be swapped to `AddCumulative` for multi-charger capacity without altering the engine logic.
3. **Different battery capacities (Degradation):**
   *How to handle:* The `max_range_km` is already defined on a per-bus level in the JSON, rather than globally. An older bus can simply be given a 200km range in data.
4. **Different charging speeds:**
   *How to handle:* We can move `charge_time_mins` from the global `config` into the `station` definitions or `bus` definitions. 

## 3. How to Change a Weight
Weights are defined dynamically in the JSON file. You don't need to change code to test different operational priorities. 
Example JSON update:
```json
  "weights": {
    "individual": 1.0,
    "operator": 3.0, 
    "overall": 0.5
  }
```
The solver dynamically reads these values and applies them to the objective function:
```python
objective = (w_ind * metric_individual) + (w_op * metric_operator) + (w_all * metric_overall)
self.model.Minimize(objective)
```

## 4. How to Add a New Rule
Adding a new rule means adding a mathematical constraint to the CP-SAT model. You don't rewrite the engine loop.

**Example 1: Hard Rule - "Priority Buses cannot wait more than 10 minutes at any station."**
*Code change:*
```python
# In solver.py, inside the charging station loop:
if bus.is_priority:
    self.model.Add(wait_t <= 10)
```

**Example 2: Soft Rule - "Time-of-day electricity costs (minimize charging between 19:00 and 20:00)."**
*Code change:*
```python
# Define an extra penalty variable if charge_start falls in the peak window
peak_penalty = self.model.NewBoolVar('peak_penalty')
# Add constraint linking the bool to the time window
# Add penalty to objective function
```

## 5. Assumptions Made
1. **Speed:** Assume buses travel exactly 1 km per minute (60 km/h) for easy mental math and integer constraints. This is defined in `config.speed_km_per_min`.
2. **Continuous timeline:** The timeline is measured in minutes starting from 00:00 (midnight). We assume buses do not roll over to the next day, though the integer model supports up to 48 hours.
3. **Range definition:** Range is treated exactly as distance. 240km range means it can travel 240km.
4. **Objective Metrics:** 
   - `overall` minimizes the sum of all wait times.
   - `individual` minimizes the maximum wait time of *any* bus.
   - `operator` minimizes the sum of the maximum wait times of each operator's fleet. This ensures no single operator bears the brunt of all delays.
