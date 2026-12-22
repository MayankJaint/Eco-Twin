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
    parser.add_argument("--net", required=True, type=Path,
                        help="SUMO network file (.net.xml)")
    parser.add_argument("--output", type=Path,
                        default=Path("simulation/vehicles.rou.xml"))
    parser.add_argument("--vehicles", type=int, default=500)
    parser.add_argument("--period", type=float, default=2.0,
                        help="Average vehicle departure interval in seconds")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--begin", type=float, default=0.0)
    parser.add_argument("--end", type=float, default=3600.0)
    args = parser.parse_args()

    try:
        generate_routes(
            args.net, args.output, args.vehicles, args.period,
            args.seed, args.begin, args.end
        )
    except (RuntimeError, FileNotFoundError, ValueError,
            subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
