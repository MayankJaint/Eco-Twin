"""Plot EcoTwin emissions, cumulative CO2, waiting time, and pollution heatmap."""
import argparse
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from config_loader import load_config, resolve_project_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metrics", default=None)
    parser.add_argument("--grids", default=None)
    parser.add_argument("--output-dir", default=None)
    args = parser.parse_args()
    output_cfg = load_config().get("outputs", {})
    metrics_path = resolve_project_path(args.metrics or output_cfg.get("metrics_file", "outputs/ecotwin_metrics.csv"))
    if not metrics_path.is_file():
        raise FileNotFoundError(f"Metrics file not found: {metrics_path}. Run live_simulation_with_grid.py first.")
    data = pd.read_csv(metrics_path)
    required = {"simulation_time_s", "step_co2_g", "cumulative_co2_g",
                "average_waiting_time_s", "vehicle_count"}
    missing = required - set(data.columns)
    if missing:
        raise ValueError(f"Metrics CSV missing columns: {sorted(missing)}")
    if data.empty:
        raise ValueError("Metrics CSV contains no records.")
    out = resolve_project_path(args.output_dir or output_cfg.get("plot_dir", "outputs/plots"))
    out.mkdir(parents=True, exist_ok=True)
    t = data["simulation_time_s"]

    charts = [
        ("step_co2_g", "CO2 Emissions per Simulation Step", "CO2 emitted (grams)", "co2_per_step.png"),
        ("cumulative_co2_g", "Cumulative CO2 Emissions", "Cumulative CO2 (grams)", "cumulative_co2.png"),
        ("average_waiting_time_s", "Average Vehicle Waiting Time", "Waiting time (seconds)", "average_waiting_time.png"),
    ]
    for column, title, ylabel, filename in charts:
        fig, ax = plt.subplots(figsize=(10, 5))
        ax.plot(t, data[column], linewidth=1.8)
        ax.set(title=title, xlabel="Simulation time (seconds)", ylabel=ylabel)
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        fig.savefig(out / filename, dpi=160)
        plt.show()
        plt.close(fig)

    grids_path = resolve_project_path(args.grids or output_cfg.get("grid_file", "outputs/pollution_grids.npz"))
    if grids_path.is_file():
        with np.load(grids_path) as archive:
            grids, times = archive["grids"], archive["times"]
            if len(grids):
                fig, ax = plt.subplots(figsize=(8, 6))
                heat = ax.imshow(grids[-1], origin="lower", cmap="inferno",
                                 interpolation="nearest", aspect="auto")
                fig.colorbar(heat, ax=ax, label="Estimated CO2 load (mg per cell)")
                ax.set(title=f"Spatial CO2 Load at {times[-1]:.1f} seconds",
                       xlabel="Grid column", ylabel="Grid row")
                fig.tight_layout()
                fig.savefig(out / "pollution_heatmap.png", dpi=160)
                plt.show()
                plt.close(fig)
    else:
        print(f"Grid snapshots not found ({grids_path}); skipping heatmap.")
    print(f"Charts saved in: {out.resolve()}")


if __name__ == "__main__":
    main()
