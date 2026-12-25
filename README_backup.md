# EcoTwin – Performance Evaluation and Result Visualization

This repository contains a starter module for evaluating the EcoTwin urban traffic-signal research prototype.dashboard is verified in interactive manner to attract the ecotwin adaptive controller.

## Your responsibility

This module compares two traffic-control scenarios:
- `Baseline`: conventional/fixed-time traffic signals
- `EcoTwin`: the adaptive EcoTwin controller

It reads simulation measurements from a CSV file, calculates percentage changes, creates charts, and writes a summary report.

> **Important:**
> The included CSV contains illustrative demonstration values only. They are not real SUMO results and must not be presented as experimental findings. Replace them with actual measurements from your team's simulation before reporting results.

### Where this fits in the EcoTwin project##

##The project README describes:
1. SUMO traffic simulation
2. Vehicle-level emission estimates and a simplified spatial pollution-dispersal model
3. A Gymnasium-compatible reinforcement-learning environment
4. A PPO traffic-signal controller
5. A FastAPI/WebSocket backend and React dashboard

This evaluation module is an additional analysis component. It does not replace any of those components and does not train the PPO controller.

## Folder structure
``##`text

@ecotwin-evaluation-module/
├── data/
│   └── sample_results.csv
├── outputs/
│   └── .gitkeep
├── evaluate.py
├── dashboard.py
├── requirements.txt
├── .gitignore
└── README.md
```

## 1. Requirements
- Python 3.9 or newer
- pip
- A terminal / command prompt

## 2. Install and run

Open a terminal in this project folder.

```bash
python -m venv .venv
```

## Activate the environment:

**Windows**
```bash
.venv\Scripts\activate
```

**macOS / Linux**
```bash
source .venv/bin/activate
```

Install packages:

```bash
pip install -r requirements.txt
```


Run the evaluation:
```bash
python evaluate.py --input data/sample_results.csv --output-dir outputs
```

The program creates:
- `outputs/summary.csv` – averages and percentage changes
- `outputs/waiting_time.png`
- `outputs/queue_length.png`
- `outputs/co2_emissions.png`
- `outputs/pollution_exposure.png`
- `outputs/evaluation_report.txt`

## 3. CSV input format

Use one row per simulation run. Required columns:

| Column | Meaning | Unit |
|---|---|---|
| `scenario` | `Baseline` or `EcoTwin` | text |
| `run_id` | Unique run identifier | text/number |
| `avg_waiting_time_sec` | Average vehicle waiting time | seconds |
| `avg_queue_length_vehicles` | Average queue length | vehicles |
| `co2_g` | Total CO2 emitted in the measured run | grams |
| `nox_g` | Total NOx emitted in the measured run | grams |
| `pm25_exposure_ug_m3` | Average estimated PM2.5 concentration/exposure indicator | µg/m³ |

If your team's SUMO or pollution model exports different field names, ask the team member who owns that component for the exact output schema, then map the names in `evaluate.py`.

**Fair comparison:** Baseline and EcoTwin runs should use comparable network layouts, demand, simulation duration, vehicle mix, weather/dispersion assumptions, and random seeds where practical. Compare multiple runs, not just one.

## 4. How to use real project results

1. Ask the SUMO / RL team for their output CSV or per-run metrics.
2. Keep the column names shown above, or update the mapping in the script.
3. Put the real file in `data/`, for example `data/team_results.csv`.
4. Run:

```bash
python evaluate.py --input data/team_results.csv --output-dir outputs
```

5. Review the generated report and charts with your team.

Do not mix measurements from different simulation durations. If CO2/NOx are totals, ensure each run covers the same duration and traffic demand. PM2.5 concentration/exposure is a different kind of measure from emitted mass; do not combine them into one unit.

## 5. Optional interactive dashboard

```bash
streamlit run dashboard.py
```

Upload a CSV with the required columns. The dashboard displays the scenario comparison and percentage changes.

## 6. Interpretation

For waiting time, queue length, CO2, NOx, and PM2.5 exposure, a lower value is generally better, provided the measurements and scenarios are comparable.

The percentage change is calculated as:

`(Baseline average - EcoTwin average) / Baseline average * 100`

- Positive result: EcoTwin is lower than Baseline for that metric.
- Negative result: EcoTwin is higher than Baseline for that metric.
- Zero: no change.

This is a descriptive comparison, not proof of statistical significance or causality. For a research report, include run counts, variability (such as standard deviation), and repeated-seed experiments.

## 7. GitHub upload steps

1. Create or open your team's EcoTwin repository.
2. Create a branch for your work, e.g. `feature/performance-evaluation`.
3. Add this folder's files to the repository (or copy the files into an agreed `evaluation/` folder).
4. Commit with a message such as `Add EcoTwin performance evaluation module`.
5. Push the branch and open a Pull Request.
6. Ask the project lead to review the input column names and integration location before merging.

Do not overwrite other team members' files. Coordinate the folder name and branch with your team first.

## 8. Suggested task split

- You: CSV validation, metric summaries, charts, evaluation report, optional Streamlit dashboard.
- SUMO teammate: supply baseline and EcoTwin traffic metrics.
- Emissions/pollution teammate: supply CO2, NOx and PM2.5 measurements with units and definitions.
- RL teammate: document which controller/configuration generated the EcoTwin results.

## Limitations

This starter module evaluates supplied measurements. It does not itself:
- run SUMO or TraCI,
- estimate vehicle emissions,
- simulate pollutant dispersion,
- train PPO,
- provide a live FastAPI/WebSocket or React dashboard.

Those functions belong to the other project components described in your team's README.
