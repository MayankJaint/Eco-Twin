
"""
EcoTwin - Baseline Evaluation

Runs SUMO using the existing traffic-light program,
without applying any RL actions, and records performance metrics.
"""

import csv
import os
import numpy as np

from ecotwin_env import EcoTwinEnv


# 1. Evaluation settings
EPISODE_SECONDS = 600
RANDOM_SEED = 42

OUTPUT_DIR = "outputs"
CSV_FILE = os.path.join(OUTPUT_DIR, "baseline_metrics.csv")


def main():

    # 2. Create output directory if it does not exist
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # 3. Create the EcoTwin environment
    env = EcoTwinEnv(episode_seconds=EPISODE_SECONDS)

    # 4. Store measurements from every control interval
    records = []

    try:
        # 5. Reset SUMO and initialize the environment
        observation, reset_info = env.reset(seed=RANDOM_SEED)

        print("\nStarting baseline evaluation...")
        print(f"Episode duration: {EPISODE_SECONDS} seconds")
        print("Traffic-light control: Original SUMO timings")
        print("RL actions: Disabled (action 0 = keep timing)\n")

        terminated = False
        truncated = False

        # 6. Run until the episode finishes
        while not terminated and not truncated:

            # 7. Action 0 means do not change the signal timing
            action = 0

            # 8. Advance the simulation by one control interval
            observation, reward, terminated, truncated, info = env.step(action)

            # 9. Save measurements from this interval
            record = {
                "simulation_time_s": info["simulation_time_s"],
                "vehicle_count": info["vehicle_count"],
                "co2_g": info["step_co2_g"],
                "waiting_s": info["average_waiting_time_s"],
                "queue_fraction": info["queue_fraction"],
                "hotspot_mg": info["hotspot_load_mg"],
                "reward": reward,
            }

            records.append(record)

            print(
                f"Time: {record['simulation_time_s']:6.1f}s | "
                f"Vehicles: {record['vehicle_count']:3d} | "
                f"CO2: {record['co2_g']:8.2f}g | "
                f"Waiting: {record['waiting_s']:6.3f}s | "
                f"Queue: {record['queue_fraction']:.3f}"
            )

        # 10. Save all interval measurements to CSV
        if not records:
            raise RuntimeError("No measurements were collected.")

        with open(CSV_FILE, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=records[0].keys())
            writer.writeheader()
            writer.writerows(records)

        # 11. Extract each metric into a NumPy array
        co2_values = np.array([r["co2_g"] for r in records])
        waiting_values = np.array([r["waiting_s"] for r in records])
        queue_values = np.array([r["queue_fraction"] for r in records])
        hotspot_values = np.array([r["hotspot_mg"] for r in records])
        reward_values = np.array([r["reward"] for r in records])

        # 12. Print final baseline statistics
        print("\n========== BASELINE RESULTS ==========")

        print(f"Control intervals: {len(records)}")
        print(f"Total CO2 emissions: {np.sum(co2_values):.2f} g")

        print("\nWaiting time:")
        print(f"Mean:   {np.mean(waiting_values):.4f} s")
        print(f"Median: {np.median(waiting_values):.4f} s")
        print(f"P95:    {np.percentile(waiting_values, 95):.4f} s")
        print(f"Max:    {np.max(waiting_values):.4f} s")

        print("\nQueue fraction:")
        print(f"Mean:   {np.mean(queue_values):.4f}")
        print(f"P95:    {np.percentile(queue_values, 95):.4f}")
        print(f"Max:    {np.max(queue_values):.4f}")

        print("\nPollution hotspot:")
        print(f"Mean:   {np.mean(hotspot_values):.2f} mg")
        print(f"P95:    {np.percentile(hotspot_values, 95):.2f} mg")
        print(f"Max:    {np.max(hotspot_values):.2f} mg")

        print("\nReward:")
        print(f"Mean:   {np.mean(reward_values):.4f}")

        print(f"\nDetailed metrics saved to: {CSV_FILE}")
        print("Baseline evaluation completed.")

    finally:
        # 13. Always close SUMO, even if an error occurs
        env.close()


if __name__ == "__main__":
    main()

