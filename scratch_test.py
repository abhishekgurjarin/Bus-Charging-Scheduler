from engine.parser import load_scenario, format_time
from engine.solver import Scheduler

scenario = load_scenario('data/scenario_1.json')
scheduler = Scheduler(scenario)
results = scheduler.solve()

if results:
    for res in results:
        b = res['bus']
        print(f"Bus {b.id} ({b.operator}, {b.direction}) Total Wait: {res['total_wait']} mins")
        for step in res['timeline']:
            arr = format_time(step['arrival'])
            dep = format_time(step['departure'])
            if step['charging']:
                print(f"  [{arr} - {dep}] {step['station']} (Charging! Wait: {step['wait']}m)")
            else:
                print(f"  [{arr} - {dep}] {step['station']}")
else:
    print("NO SOLUTION FOUND!")
