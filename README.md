# Electric Bus Charging Scheduler

## Overview
This repository contains the Take-Home Assignment for the Bus Charging Scheduler.
The system is built using **Python** + **Streamlit** for the UI, and **Google OR-Tools (CP-SAT)** for the core scheduling engine.

## Running Locally
To run this application locally, ensure you have Python installed.

1. Clone this repository.
2. Install the required packages:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the Streamlit app:
   ```bash
   streamlit run app.py
   ```

## Design Overview
Please see `ARCHITECTURE.md` for a detailed breakdown of the scheduling framework choice (Constraint Programming), data structure design, and scalability decisions.

## Editing Scenarios and Rules

### How to change a weight
All configuration, including constraints and weights, are stored directly in the scenario JSON files located in the `data/` directory.
To change the weight of a rule for a specific scenario, simply edit the `weights` object in the JSON file (e.g. `data/scenario_1.json`):
```json
  "weights": {
    "individual": 1.0,
    "operator": 2.0,
    "overall": 1.0
  }
```

### How to add a new rule
The engine is built on Google OR-Tools. To add a new rule, you **do not** rewrite the scheduling loop. Instead, you add a constraint mathematically in `engine/solver.py`.

Example: To enforce a rule that no single bus can wait more than 30 minutes total:
Open `engine/solver.py`, and inside the loop over buses, add the constraint:
```python
# total_bus_wait is already calculated for each bus
self.model.Add(total_bus_wait <= 30)
```
The solver will instantly incorporate this rule and find a valid schedule, or report if it's impossible.

## Files
- `app.py`: Streamlit Application UI.
- `engine/`: Core logic containing data models, parser, and CP-SAT solver.
- `data/`: The 5 JSON scenario files.
- `ARCHITECTURE.md`: Technical write-up of decisions.
