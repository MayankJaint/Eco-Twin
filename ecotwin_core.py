
import numpy as np
from dataclasses import dataclass


@dataclass
class VehicleData:
    vehicle_id: str
    x: float
    y: float
    speed: float
    waiting_time: float
    co2_mg_per_second: float


class PollutionGrid:
    """
    Simplified grid-based pollution accumulation model.
    Pollution values represent estimated CO2 mass (mg)
    per grid cell, NOT atmospheric concentration.
    """

    def __init__(self, rows=10, cols=10, diffusion=0.05, decay=0.01):
        self.rows = rows
        self.cols = cols
        self.diffusion = diffusion
        self.decay = decay
        self.grid = np.zeros((rows, cols), dtype=float)

    def add_emissions(self, row, col, co2_mg):
        if 0 <= row < self.rows and 0 <= col < self.cols:
            self.grid[row, col] += co2_mg

    def disperse(self):
        old_grid = self.grid.copy()
        spread = np.zeros_like(old_grid)

        for r in range(self.rows):
            for c in range(self.cols):
                neighbors = []

                for dr, dc in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < self.rows and 0 <= nc < self.cols:
                        neighbors.append((nr, nc))

                if neighbors:
                    amount = old_grid[r, c] * self.diffusion
                    spread[r, c] -= amount

                    for nr, nc in neighbors:
                        spread[nr, nc] += amount / len(neighbors)

        self.grid = np.maximum(
            0,
            old_grid + spread
        ) * (1 - self.decay)

    def get_hotspot(self):
        index = np.unravel_index(
            np.argmax(self.grid), self.grid.shape
        )
        return {
            "row": int(index[0]),
            "col": int(index[1]),
            "pollution_load_mg": float(self.grid[index])
        }


class EcoTwinEnvironment:
    def __init__(self):
        self.pollution = PollutionGrid()
        self.vehicles = []

    def update(self, vehicles, timestep=1.0):
        self.vehicles = vehicles

        total_co2_mg = 0
        total_waiting = 0

        for vehicle in vehicles:
            # SUMO CO2 emission rate is in mg/s.
            # Convert rate into emitted mass for this timestep.
            emitted_mg = (
                vehicle.co2_mg_per_second * timestep
            )

            total_co2_mg += emitted_mg
            total_waiting += vehicle.waiting_time

            # Map vehicle coordinates to a grid cell.
            col = min(int(vehicle.x / 100), 9)
            row = min(int(vehicle.y / 100), 9)

            self.pollution.add_emissions(
                row, col, emitted_mg
            )

        self.pollution.disperse()

        hotspot = self.pollution.get_hotspot()

        return {
            "vehicle_count": len(vehicles),
            "total_co2_g": total_co2_mg / 1000,
            "average_waiting_time": (
                total_waiting / len(vehicles)
                if vehicles else 0
            ),
            "pollution_hotspot": hotspot
        }


if __name__ == "__main__":
    env = EcoTwinEnvironment()

    # Example input for testing only.
    # Later, replace this with live SUMO/TraCI observations.
    sample_vehicles = [
        VehicleData("V1", 150, 250, 8.5, 12, 450),
        VehicleData("V2", 160, 260, 5.2, 18, 620),
        VehicleData("V3", 350, 450, 11.0, 4, 300),
    ]

    result = env.update(sample_vehicles)

    print("\n--- EcoTwin Simulation State ---")
    for key, value in result.items():
        print(f"{key}: {value}")
