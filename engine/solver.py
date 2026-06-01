import collections
from ortools.sat.python import cp_model
from engine.models import Scenario

class Scheduler:
    def __init__(self, scenario: Scenario):
        self.scenario = scenario
        self.model = cp_model.CpModel()
        self.solver = cp_model.CpSolver()
        self.solver.parameters.max_time_in_seconds = 30.0

    def solve(self):
        # 1. Map physical stations
        # Physical stations that can charge:
        charging_stations = {s.id: s for s in self.scenario.stations if s.type == 'charging'}
        
        # 2. Build route sequences for each direction
        # Distances from Bengaluru
        station_distances = {s.id: s.distance_from_start for s in self.scenario.stations}
        
        blr_to_kochi_seq = ["Bengaluru", "A", "B", "C", "D", "Kochi"]
        kochi_to_blr_seq = ["Kochi", "D", "C", "B", "A", "Bengaluru"]
        
        # 3. Variables per bus
        bus_vars = {}
        
        # We need to collect intervals per physical station for the NoOverlap constraint
        # station_id -> list of interval variables
        station_intervals = collections.defaultdict(list)
        
        max_time = 24 * 60 * 2  # Max 2 days in minutes for timeline
        
        individual_waits = []
        op_waits = collections.defaultdict(list)
        
        for bus in self.scenario.buses:
            if bus.direction == "Bengaluru->Kochi":
                seq = blr_to_kochi_seq
            else:
                seq = kochi_to_blr_seq
                
            arrival_vars = []
            departure_vars = []
            range_in_vars = []
            range_out_vars = []
            wait_vars = []
            charge_vars = []  # boolean
            
            # Start node
            arrival_vars.append(self.model.NewConstant(bus.departure_time_mins))
            departure_vars.append(self.model.NewConstant(bus.departure_time_mins))
            range_out_vars.append(self.model.NewConstant(int(bus.max_range_km)))
            
            # Intermediate and End nodes
            for i in range(1, len(seq)):
                prev_station = seq[i-1]
                curr_station = seq[i]
                
                dist = abs(station_distances[curr_station] - station_distances[prev_station])
                travel_time = int(dist / self.scenario.config.speed_km_per_min)
                
                # Arrival time at curr_station
                arr = self.model.NewIntVar(0, max_time, f'arr_{bus.id}_{curr_station}')
                self.model.Add(arr == departure_vars[i-1] + travel_time)
                arrival_vars.append(arr)
                
                # Range check
                r_in = self.model.NewIntVar(0, int(bus.max_range_km), f'range_in_{bus.id}_{curr_station}')
                self.model.Add(r_in == range_out_vars[i-1] - int(dist))
                range_in_vars.append(r_in)
                
                if curr_station in charging_stations:
                    # It's a charging station
                    charges_at = self.model.NewBoolVar(f'charges_{bus.id}_{curr_station}')
                    wait_t = self.model.NewIntVar(0, max_time, f'wait_{bus.id}_{curr_station}')
                    charge_start = self.model.NewIntVar(0, max_time, f'cstart_{bus.id}_{curr_station}')
                    charge_end = self.model.NewIntVar(0, max_time, f'cend_{bus.id}_{curr_station}')
                    dep = self.model.NewIntVar(0, max_time, f'dep_{bus.id}_{curr_station}')
                    r_out = self.model.NewIntVar(0, int(bus.max_range_km), f'range_out_{bus.id}_{curr_station}')
                    
                    # Logic if charging
                    self.model.Add(charge_start == arr + wait_t)
                    self.model.Add(charge_end == charge_start + self.scenario.config.charge_time_mins)
                    
                    # If charging, wait >= 0, departure = charge_end, r_out = max_range
                    self.model.Add(dep == charge_end).OnlyEnforceIf(charges_at)
                    self.model.Add(r_out == int(bus.max_range_km)).OnlyEnforceIf(charges_at)
                    
                    interval = self.model.NewOptionalIntervalVar(
                        charge_start, 
                        self.scenario.config.charge_time_mins, 
                        charge_end, 
                        charges_at, 
                        f'interval_{bus.id}_{curr_station}'
                    )
                    station_intervals[curr_station].append(interval)
                    
                    # If not charging, wait == 0, departure = arrival, r_out = r_in
                    self.model.Add(wait_t == 0).OnlyEnforceIf(charges_at.Not())
                    self.model.Add(dep == arr).OnlyEnforceIf(charges_at.Not())
                    self.model.Add(r_out == r_in).OnlyEnforceIf(charges_at.Not())
                    
                    departure_vars.append(dep)
                    range_out_vars.append(r_out)
                    wait_vars.append(wait_t)
                    charge_vars.append(charges_at)
                    
                else:
                    # It's the endpoint (Kochi or Bengaluru)
                    departure_vars.append(arr)  # Ends journey
                    range_out_vars.append(r_in)
            
            total_bus_wait = self.model.NewIntVar(0, max_time, f'total_wait_{bus.id}')
            if wait_vars:
                self.model.Add(total_bus_wait == sum(wait_vars))
            else:
                self.model.Add(total_bus_wait == 0)
                
            individual_waits.append(total_bus_wait)
            op_waits[bus.operator].append(total_bus_wait)
            
            bus_vars[bus.id] = {
                'seq': seq,
                'arrival': arrival_vars,
                'departure': departure_vars,
                'charges': charge_vars,
                'wait': wait_vars,
                'total_wait': total_bus_wait
            }
            
        # 4. Capacity constraints at charging stations
        for station_id, intervals in station_intervals.items():
            self.model.AddNoOverlap(intervals)
            
        # 5. Objective Function
        # metric_overall = sum of all wait times
        metric_overall = self.model.NewIntVar(0, max_time * len(self.scenario.buses), 'metric_overall')
        self.model.Add(metric_overall == sum(individual_waits))
        
        # metric_individual = max wait time of any bus
        metric_individual = self.model.NewIntVar(0, max_time, 'metric_individual')
        self.model.AddMaxEquality(metric_individual, individual_waits)
        
        # metric_operator = sum of max wait time per operator
        # This penalizes solutions where one operator suffers all the delays
        metric_operator = self.model.NewIntVar(0, max_time * len(op_waits), 'metric_operator')
        op_maxes = []
        for op, waits in op_waits.items():
            op_max = self.model.NewIntVar(0, max_time, f'max_wait_{op}')
            self.model.AddMaxEquality(op_max, waits)
            op_maxes.append(op_max)
        self.model.Add(metric_operator == sum(op_maxes))
        
        # Weights
        w_ind = int(self.scenario.weights.get('individual', 1.0) * 100)
        w_op = int(self.scenario.weights.get('operator', 1.0) * 100)
        w_all = int(self.scenario.weights.get('overall', 1.0) * 100)
        
        objective = (w_ind * metric_individual) + (w_op * metric_operator) + (w_all * metric_overall)
        self.model.Minimize(objective)
        
        # 6. Solve
        status = self.solver.Solve(self.model)
        
        # 7. Extract Results
        if status in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
            return self._extract_solution(bus_vars)
        else:
            return None
            
    def _extract_solution(self, bus_vars):
        results = []
        for bus in self.scenario.buses:
            vars_dict = bus_vars[bus.id]
            seq = vars_dict['seq']
            
            timeline = []
            charge_idx = 0
            for i in range(len(seq)):
                station = seq[i]
                arr = self.solver.Value(vars_dict['arrival'][i])
                dep = self.solver.Value(vars_dict['departure'][i])
                
                is_charging = False
                wait = 0
                if station in ['A', 'B', 'C', 'D']:
                    is_charging = self.solver.Value(vars_dict['charges'][charge_idx]) == 1
                    wait = self.solver.Value(vars_dict['wait'][charge_idx])
                    charge_idx += 1
                    
                timeline.append({
                    'station': station,
                    'arrival': arr,
                    'departure': dep,
                    'charging': is_charging,
                    'wait': wait
                })
                
            results.append({
                'bus': bus,
                'timeline': timeline,
                'total_wait': self.solver.Value(vars_dict['total_wait'])
            })
        return results
