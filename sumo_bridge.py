"""
EcoTwin - SUMO / TraCI bridge

Connects Python to an existing SUMO configuration and collects
vehicle, traffic-light, and aggregate simulation data.

Prerequisites:
- Install SUMO and configure SUMO_HOME.
- Ensure SUMO's tools directory is on Python's path, or install a
  TraCI package compatible with your SUMO version.
- Create a valid .sumocfg file.

Example:
    python sumo_bridge.py --config simulation/city.sumocfg --steps 100

This is a data-collection bridge; it does not control signals or train
the reinforcement-learning agent yet.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

from config_loader import load_config, resolve_project_path


def load_traci():
    """Import TraCI, adding SUMO's tools folder when SUMO_HOME is set."""
    sumo_home = os.environ.get("SUMO_HOME")

    if sumo_home:
        tools_dir = str(Path(sumo_home) / "tools")
        if tools_dir not in sys.path:
            sys.path.append(tools_dir)

    try:
        import traci
        return traci
    except ImportError as exc:
        raise RuntimeError(
            "TraCI could not be imported. Install SUMO, set SUMO_HOME, "
            "or install the TraCI package matching your SUMO version."
        ) from exc


def collect_snapshot(traci: Any) -> dict[str, Any]:
    """Collect current vehicle, traffic-light, and aggregate metrics."""
    vehicles = []

    for vehicle_id in traci.vehicle.getIDList():
        x, y = traci.vehicle.getPosition(vehicle_id)
        co2_rate = traci.vehicle.getCO2Emission(vehicle_id)  # mg/second

        vehicles.append({
            "vehicle_id": vehicle_id,
            "x": float(x),
            "y": float(y),
            "speed_mps": float(traci.vehicle.getSpeed(vehicle_id)),
            "waiting_time_s": float(traci.vehicle.getWaitingTime(vehicle_id)),
            "co2_mg_per_second": float(co2_rate),
            "road_id": traci.vehicle.getRoadID(vehicle_id),
            "lane_id": traci.vehicle.getLaneID(vehicle_id),
        })

    traffic_lights = []
    for tls_id in traci.trafficlight.getIDList():
        traffic_lights.append({
            "traffic_light_id": tls_id,
            "phase_index": int(traci.trafficlight.getPhase(tls_id)),
            "phase_state": traci.trafficlight.getRedYellowGreenState(tls_id),
        })

    vehicle_count = len(vehicles)
    total_co2_rate = sum(v["co2_mg_per_second"] for v in vehicles)

    return {
        "simulation_time_s": float(traci.simulation.getTime()),
        "vehicle_count": vehicle_count,
        "average_speed_mps": (
            sum(v["speed_mps"] for v in vehicles) / vehicle_count
            if vehicle_count else 0.0
        ),
        "average_waiting_time_s": (
            sum(v["waiting_time_s"] for v in vehicles) / vehicle_count
            if vehicle_count else 0.0
        ),
        "total_co2_mg_per_second": total_co2_rate,
        "vehicles": vehicles,
        "traffic_lights": traffic_lights,
    }


def run_simulation(config_path: Path, steps: int, step_length: float) -> None:
    """Start SUMO, advance it, and print one JSON snapshot per step."""
    if not config_path.is_file():
        raise FileNotFoundError(f"SUMO config not found: {config_path}")

    traci = load_traci()
    command = [
        "sumo",
        "-c", str(config_path.resolve()),
        "--step-length", str(step_length),
        "--no-step-log", "true",
    ]

    traci.start(command)
    try:
        for _ in range(steps):
            traci.simulationStep()
            print(json.dumps(collect_snapshot(traci)))
    finally:
        traci.close()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Collect live traffic and CO2 data from SUMO."
    )
    parser.add_argument("--config", type=Path, default=None,
                        help="Optional SUMO .sumocfg override; defaults to TOML.")
    parser.add_argument("--steps", type=int, default=100,
                        help="Number of simulation steps (default: 100).")
    parser.add_argument("--step-length", type=float, default=None,
                        help="Optional simulation step length override.")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    cfg = load_config()
    sim_cfg = cfg.get("simulation", {})
    config_path = resolve_project_path(args.config or sim_cfg.get("sumo_config"))
    step_length = args.step_length or float(sim_cfg.get("step_length_seconds", 1.0))
    if args.steps <= 0 or step_length <= 0:
        raise SystemExit("--steps and --step-length must be greater than zero.")
    run_simulation(config_path, args.steps, step_length)
