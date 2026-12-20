"""
EcoTwin - Live SUMO Simulation
Run from the project root:
    python live_simulation.py --steps 300
    python live_simulation.py --gui --steps 300
"""

import argparse
import csv
import os
import sys
from pathlib import Path

from ecotwin_core import EcoTwinEnvironment, VehicleData

DEFAULT_CONFIG = Path("2026-12-19-12-11-58/osm.sumocfg")


def load_traci():
    sumo_home = os.environ.get("SUMO_HOME")
    if not sumo_home:
        raise RuntimeError("SUMO_HOME is not set.")

    tools_path = str(Path(sumo_home) / "tools")
    if tools_path not in sys.path:
        sys.path.append(tools_path)

    import traci
    return traci


def collect_vehicles(traci):
    vehicles = []
    for vehicle_id in traci.vehicle.getIDList():
        x, y = traci.vehicle.getPosition(vehicle_id)
        vehicles.append(
            VehicleData(
                vehicle_id=vehicle_id,
                x=x,
                y=y,
                speed=traci.vehicle.getSpeed(vehicle_id),
                waiting_time=traci.vehicle.getWaitingTime(vehicle_id),
                co2_mg_per_second=traci.vehicle.getCO2Emission(vehicle_id),
            )
        )
    return vehicles


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default=str(DEFAULT_CONFIG))
    parser.add_argument("--steps", type=int, default=300)
    parser.add_argument("--gui", action="store_true")
    parser.add_argument("--output", default="outputs/ecotwin_metrics.csv")
    args = parser.parse_args()

    config_path = Path(args.config)
    if not config_path.is_file():
        raise FileNotFoundError(f"SUMO config not found: {config_path}")
    if args.steps <= 0:
        raise ValueError("--steps must be greater than zero.")

    traci = load_traci()
    binary = "sumo-gui" if args.gui else "sumo"
    env = EcoTwinEnvironment()

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    traci.start([binary, "-c", str(config_path), "--no-step-log", "true"])
    try:
        with output_path.open("w", newline="", encoding="utf-8") as file:
            fields = [
                "simulation_time_s",
                "vehicle_count",
                "step_co2_g",
                "average_waiting_time_s",
                "hotspot_row",
                "hotspot_col",
                "hotspot_pollution_load_mg",
            ]
            writer = csv.DictWriter(file, fieldnames=fields)
            writer.writeheader()

            for step in range(args.steps):
                traci.simulationStep()
                vehicles = collect_vehicles(traci)
                timestep = traci.simulation.getDeltaT() / 1000.0
                metrics = env.update(vehicles, timestep=timestep)
                hotspot = metrics["pollution_hotspot"]

                record = {
                    "simulation_time_s": traci.simulation.getTime(),
                    "vehicle_count": metrics["vehicle_count"],
                    "step_co2_g": metrics["total_co2_g"],
                    "average_waiting_time_s": metrics["average_waiting_time"],
                    "hotspot_row": hotspot["row"],
                    "hotspot_col": hotspot["col"],
                    "hotspot_pollution_load_mg": hotspot["pollution_load_mg"],
                }
                writer.writerow(record)

                if step % 10 == 0:
                    print(
                        f"Time: {record['simulation_time_s']:.1f}s | "
                        f"Vehicles: {record['vehicle_count']} | "
                        f"Step CO2: {record['step_co2_g']:.3f} g | "
                        f"Avg wait: {record['average_waiting_time_s']:.2f}s"
                    )

        print(f"Metrics saved to: {output_path}")
    finally:
        traci.close()


if __name__ == "__main__":
    main()
