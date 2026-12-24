"""
EcoTwin - Automatic SUMO Traffic Route Generator

Uses SUMO's official randomTrips.py helper to generate vehicle trips
for an existing road network.

Example:
    python generate_routes.py --net simulation/city.net.xml \
        --output simulation/city.rou.xml --vehicles 500 --period 2 --seed 42

Requires SUMO_HOME to point to a SUMO installation containing tools/randomTrips.py.
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

from config_loader import load_config, resolve_project_path


def find_random_trips():
    sumo_home = os.environ.get("SUMO_HOME")
    if not sumo_home:
        raise RuntimeError("SUMO_HOME is not set.")

    candidates = [
        Path(sumo_home) / "tools" / "randomTrips.py",
        Path(sumo_home) / "share" / "sumo" / "tools" / "randomTrips.py",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate

    raise FileNotFoundError("Could not locate SUMO tools/randomTrips.py.")


def generate_routes(network, output, vehicles, period, seed, begin, end):
    if not network.is_file():
        raise FileNotFoundError(f"Network file not found: {network}")
    if vehicles <= 0 or period <= 0:
        raise ValueError("Vehicles and period must be greater than zero.")
    if begin < 0 or end <= begin:
        raise ValueError("End time must be greater than begin time.")

    helper = find_random_trips()
    output.parent.mkdir(parents=True, exist_ok=True)

    command = [
        sys.executable, str(helper),
        "--net-file", str(network.resolve()),
        "--route-file", str(output.resolve()),
        "--number", str(vehicles),
        "--period", str(period),
        "--seed", str(seed),
        "--begin", str(begin),
        "--end", str(end),
    ]

    print(f"Generating {vehicles} vehicle trips...")
    subprocess.run(command, check=True)
    print(f"Routes saved to: {output}")


def main():
    parser = argparse.ArgumentParser(
        description="Generate randomized vehicle routes for EcoTwin."
    )
    parser.add_argument("--net", type=Path, default=None,
                        help="Optional SUMO network override; defaults to TOML.")
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--vehicles", type=int, default=None)
    parser.add_argument("--period", type=float, default=None)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--begin", type=float, default=None)
    parser.add_argument("--end", type=float, default=None)
    args = parser.parse_args()
    route_cfg = load_config().get("routes", {})
    project_cfg = load_config().get("project", {})
    network = resolve_project_path(args.net or route_cfg.get("network_file"))
    output = resolve_project_path(args.output or route_cfg.get("output_file"))
    vehicles = args.vehicles if args.vehicles is not None else int(route_cfg.get("vehicles", 500))
    period = args.period if args.period is not None else float(route_cfg.get("period_seconds", 2.0))
    seed = args.seed if args.seed is not None else int(project_cfg.get("seed", 42))
    begin = args.begin if args.begin is not None else float(route_cfg.get("begin_seconds", 0.0))
    end = args.end if args.end is not None else float(route_cfg.get("end_seconds", 3600.0))

    try:
        generate_routes(network, output, vehicles, period, seed, begin, end)
    except (RuntimeError, FileNotFoundError, ValueError,
            subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
