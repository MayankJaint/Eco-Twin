# EcoTwin — Reinforcement Learning for Urban Carbon Dispersal

EcoTwin is a research prototype exploring how traffic-signal control can balance road
efficiency with localized air-pollution exposure. SUMO supplies simulated traffic and
vehicle emission estimates; the pollution grid is a simplified spatial estimate, not a
physically calibrated atmospheric model.

## Project structure

```text
Eco Twin/
├── configs/
│   └── ecotwin.toml          # Central settings for the whole project
├── config_loader.py          # Shared TOML loader and path resolver
├── ecotwin_core.py           # Vehicle metrics and pollution grid
├── ecotwin_env.py            # Gymnasium environment and signal actions
├── reward_function.py        # Configurable multi-objective reward
├── live_simulation.py        # SUMO metrics collection
├── live_simulation_with_grid.py
├── sumo_bridge.py            # Read-only SUMO/TraCI snapshot bridge
├── generate_routes.py        # SUMO randomTrips wrapper
├── visualize_emissions.py    # CSV and pollution-grid plots
├── models/                   # PPO model output location
├── outputs/                  # Metrics, logs, and plots
└── 2026-12-19-12-11-58/      # Existing SUMO network and scenario files
```

Existing Python files remain in the project root in this first refactor. This deliberately
avoids breaking imports and SUMO paths while central configuration is introduced.

## Central configuration

Edit `configs/ecotwin.toml` to change simulation timing, SUMO scenario, traffic-light
adjustments, pollution-grid settings, reward weights and normalization, observation
scales, route-generation defaults, output paths, and planned PPO hyperparameters.

All current scripts load the same file through `config_loader.py`. Relative paths are
resolved from the project root, so commands can be run from the project directory without
depending on the shell's current working directory.

Python 3.11 or newer is required for the built-in `tomllib` module.

## Setup

1. Install Python dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

2. Install SUMO and set `SUMO_HOME` to its installation directory.
3. Confirm that `SUMO_HOME\tools` exists and that the configured SUMO scenario exists.
4. Run commands from the project root.

## Run the simulation

```powershell
python live_simulation.py --steps 300
python live_simulation_with_grid.py --steps 300
python visualize_emissions.py
python sumo_bridge.py --steps 100
python generate_routes.py
```

Optional command-line arguments override relevant TOML defaults. For example:

```powershell
python live_simulation.py --gui --steps 300
python live_simulation.py --config "path/to/alternate.sumocfg" --output "outputs/test.csv"
```

## RL environment smoke test

```powershell
python ecotwin_env.py
```

This runs random actions as an environment smoke test; it is not PPO training.

## PPO status

PPO hyperparameters are stored centrally under `[training]` in `configs/ecotwin.toml`.
A dedicated PPO trainer is not included in this refactor because the existing uploaded
project did not contain a training implementation. The selected RL framework, vectorized
environment strategy, checkpointing, and evaluation workflow should be implemented and
tested as a separate training module before claiming that PPO training is available.

## Evaluation plan

EcoTwin should be evaluated against a fixed-time traffic-signal baseline. Useful metrics
include average waiting time, travel time, queue length, total estimated CO2 emissions,
peak estimated pollution-grid load, and hotspot duration/frequency.

## Important limitations

- SUMO's vehicle CO2 output is an emission estimate, not a direct air-quality measurement.
- The grid stores an illustrative accumulated CO2 mass load per cell, not atmospheric
  concentration. Diffusion and decay are simplified assumptions.
- Reward weights and normalization values are initial settings and require baseline
  measurement and calibration.
- A reduction in waiting time does not automatically imply a reduction in emissions or
  pollution exposure; report each metric separately.
- Simulation results are not a substitute for measured air-quality data or validated
  environmental modelling.
