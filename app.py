import streamlit as st
import pandas as pd
import json
import os
from engine.parser import load_scenario, format_time
from engine.solver import Scheduler

st.set_page_config(page_title="Bus Charging Scheduler", layout="wide")

st.title("Electric Bus Charging Scheduler")

# Load scenarios
data_dir = 'data'
if not os.path.exists(data_dir):
    st.error(f"Data directory '{data_dir}' not found.")
    st.stop()

scenario_files = [f for f in os.listdir(data_dir) if f.endswith('.json')]
scenario_files.sort()

if not scenario_files:
    st.error("No scenarios found in data directory.")
    st.stop()

selected_file = st.selectbox("Select Scenario", scenario_files)

# Load selected scenario
filepath = os.path.join(data_dir, selected_file)
with open(filepath, 'r') as f:
    raw_data = json.load(f)

scenario = load_scenario(filepath)

with st.expander("View Input Scenario Data"):
    st.json(raw_data)

st.write("---")
st.subheader("Scheduling Results")

with st.spinner("Running CP-SAT Solver..."):
    scheduler = Scheduler(scenario)
    results = scheduler.solve()

if not results:
    st.error("The solver could not find a feasible schedule!")
else:
    # Build Per-Bus Timetable
    bus_data = []
    for res in results:
        bus = res['bus']
        
        # Build timeline string
        timeline_strs = []
        for step in res['timeline']:
            arr = format_time(step['arrival'])
            dep = format_time(step['departure'])
            if step['charging']:
                timeline_strs.append(f"{step['station']} (Arr {arr}, Charge/Wait, Dep {dep})")
            else:
                timeline_strs.append(f"{step['station']} (Pass {arr})")
                
        bus_data.append({
            "Bus ID": bus.id,
            "Operator": bus.operator,
            "Direction": bus.direction,
            "Total Wait (min)": res['total_wait'],
            "Timeline": " -> ".join(timeline_strs)
        })
        
    df_bus = pd.DataFrame(bus_data)
    
    st.markdown("### Per-Bus Timetable")
    st.dataframe(df_bus, use_container_width=True)
    
    # Build Per-Station Timeline
    station_events = []
    for res in results:
        bus = res['bus']
        for step in res['timeline']:
            if step['charging']:
                arr = step['arrival']
                dep = step['departure']
                wait = step['wait']
                charge_start = arr + wait
                charge_end = charge_start + scenario.config.charge_time_mins
                
                station_events.append({
                    "Station": step['station'],
                    "Bus ID": bus.id,
                    "Operator": bus.operator,
                    "Arrival": format_time(arr),
                    "Wait (min)": wait,
                    "Charge Start": format_time(charge_start),
                    "Charge End": format_time(charge_end),
                    "Departure": format_time(dep),
                    "SortKey": charge_start
                })
                
    if station_events:
        df_station = pd.DataFrame(station_events)
        df_station = df_station.sort_values(by=["Station", "SortKey"])
        df_station = df_station.drop(columns=["SortKey"])
        
        st.markdown("### Per-Station Timeline")
        for station in ['A', 'B', 'C', 'D']:
            st.markdown(f"**Station {station}**")
            df_s = df_station[df_station["Station"] == station]
            if not df_s.empty:
                st.dataframe(df_s.drop(columns=["Station"]), use_container_width=True)
            else:
                st.write("No buses charged here.")
