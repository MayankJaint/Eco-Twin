"""
EcoTwin core: vehicle metrics and a simplified spatial CO2-load grid.

SUMO's getCO2Emission() returns an emission rate in mg/s. Each update
converts that rate to emitted mass using the simulation timestep.
The grid stores an illustrative CO2 mass load (mg) per cell, NOT an
atmospheric concentration or a physically calibrated wind-dispersion model.
"""

from dataclasses import dataclass
import numpy as np

from config_loader import load_config


@dataclass
class VehicleData:
    vehicle_id: str
    x: float
    y: float
    speed: float
    waiting_time: float
    co2_mg_per_second: float


class PollutionGrid:
    """Grid-based approximation of accumulated CO2 mass (mg) by location."""

    def __init__(
        self,
        rows=None,
        cols=None,
        diffusion=None,
        decay=None,
        x_min=None,
        y_min=None,
        x_max=None,
        y_max=None,
        config=None,
    ):
        cfg = config if config is not None else load_config()
        pollution_cfg = cfg.get("pollution", {})
        rows = pollution_cfg.get("grid_rows", 10) if rows is None else rows
        cols = pollution_cfg.get("grid_cols", 10) if cols is None else cols
        diffusion = pollution_cfg.get("diffusion", 0.05) if diffusion is None else diffusion
        decay = pollution_cfg.get("decay", 0.01) if decay is None else decay
        x_min = pollution_cfg.get("x_min", 0.0) if x_min is None else x_min
        y_min = pollution_cfg.get("y_min", 0.0) if y_min is None else y_min
        x_max = pollution_cfg.get("x_max", 1116.08) if x_max is None else x_max
        y_max = pollution_cfg.get("y_max", 823.8) if y_max is None else y_max
        rows, cols = int(rows), int(cols)
        if rows <= 0 or cols <= 0:
            raise ValueError("rows and cols must be positive.")
        if not 0.0 <= diffusion <= 1.0:
            raise ValueError("diffusion must be between 0 and 1.")
        if not 0.0 <= decay <= 1.0:
            raise ValueError("decay must be between 0 and 1.")
        if x_max <= x_min or y_max <= y_min:
            raise ValueError("Grid coordinate bounds must have positive area.")

        self.rows = rows
        self.cols = cols
        self.diffusion = diffusion
        self.decay = decay
        self.x_min = x_min
        self.y_min = y_min
        self.x_max = x_max
        self.y_max = y_max
        self.grid = np.zeros((rows, cols), dtype=float)

    def coordinates_to_cell(self, x, y):
        """Convert SUMO network coordinates into a (row, col) grid index."""
        if not (self.x_min <= x <= self.x_max and self.y_min <= y <= self.y_max):
            return None

        col = int((x - self.x_min) / (self.x_max - self.x_min) * self.cols)
        row = int((y - self.y_min) / (self.y_max - self.y_min) * self.rows)
        # Include points exactly on the maximum boundary.
        return min(row, self.rows - 1), min(col, self.cols - 1)

    def add_emissions(self, row, col, co2_mg):
        """Add emitted CO2 mass to a valid cell."""
        if 0 <= row < self.rows and 0 <= col < self.cols:
            self.grid[row, col] += max(0.0, float(co2_mg))

    def disperse(self):
        """Apply simple four-neighbor redistribution and decay."""
        old_grid = self.grid.copy()
        spread = np.zeros_like(old_grid)

        for row in range(self.rows):
            for col in range(self.cols):
                neighbors = []
                for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                    nr, nc = row + dr, col + dc
                    if 0 <= nr < self.rows and 0 <= nc < self.cols:
                        neighbors.append((nr, nc))

                if not neighbors:
                    continue
                amount = old_grid[row, col] * self.diffusion
                spread[row, col] -= amount
                share = amount / len(neighbors)
                for nr, nc in neighbors:
                    spread[nr, nc] += share

        self.grid = np.maximum(0.0, old_grid + spread) * (1.0 - self.decay)

    def get_hotspot(self):
        """Return the cell with the largest estimated CO2 mass load."""
        row, col = np.unravel_index(np.argmax(self.grid), self.grid.shape)
        return {
            "row": int(row),
            "col": int(col),
            "pollution_load_mg": float(self.grid[row, col]),
        }

    def reset(self):
        self.grid.fill(0.0)


class EcoTwinEnvironment:
    """Combines vehicle-level SUMO data with the simplified pollution grid."""

    def __init__(
        self,
        rows=None,
        cols=None,
        diffusion=None,
        decay=None,
        x_min=None,
        y_min=None,
        x_max=None,
        y_max=None,
        config=None,
    ):
        cfg = config if config is not None else load_config()
        self.pollution = PollutionGrid(
            rows=rows,
            cols=cols,
            diffusion=diffusion,
            decay=decay,
            x_min=x_min,
            y_min=y_min,
            x_max=x_max,
            y_max=y_max,
            config=cfg,
        )
        self.vehicles = []
        self.cumulative_co2_mg = 0.0

    def update(self, vehicles, timestep=1.0):
        """Update the grid from one SUMO step and return summary metrics."""
        if timestep <= 0:
            raise ValueError("timestep must be greater than zero.")

        self.vehicles = list(vehicles)
        step_co2_mg = 0.0
        total_waiting = 0.0

        for vehicle in self.vehicles:
            emitted_mg = max(0.0, float(vehicle.co2_mg_per_second)) * timestep
            step_co2_mg += emitted_mg
            total_waiting += max(0.0, float(vehicle.waiting_time))

            cell = self.pollution.coordinates_to_cell(vehicle.x, vehicle.y)
            if cell is not None:
                row, col = cell
                self.pollution.add_emissions(row, col, emitted_mg)

        self.cumulative_co2_mg += step_co2_mg
        self.pollution.disperse()
        hotspot = self.pollution.get_hotspot()
        step_co2_g = step_co2_mg / 1000.0

        return {
            "vehicle_count": len(self.vehicles),
            # Kept for compatibility with live_simulation.py; this is per-step.
            "total_co2_g": step_co2_g,
            "step_co2_g": step_co2_g,
            "cumulative_co2_g": self.cumulative_co2_mg / 1000.0,
            "average_waiting_time": (
                total_waiting / len(self.vehicles) if self.vehicles else 0.0
            ),
            "pollution_hotspot": hotspot,
        }

    def reset(self):
        """Reset environment state before a fresh simulation run."""
        self.pollution.reset()
        self.vehicles = []
        self.cumulative_co2_mg = 0.0


if __name__ == "__main__":
    env = EcoTwinEnvironment()
    sample_vehicles = [
        VehicleData("V1", 150, 250, 8.5, 12, 450),
        VehicleData("V2", 160, 260, 5.2, 18, 620),
        VehicleData("V3", 350, 450, 11.0, 4, 300),
    ]
    result = env.update(sample_vehicles, timestep=1.0)
    print("\n--- EcoTwin Simulation State ---")
    for key, value in result.items():
        print(f"{key}: {value}")
