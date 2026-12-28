
import numpy as np

from ecotwin_env import EcoTwinEnv


def main():
    env = EcoTwinEnv(episode_seconds=600)

    metrics = {
        "co2_g": [],
        "waiting_s": [],
        "hotspot_mg": [],
        "queue_fraction": [],
        "reward": [],
        "co2_penalty": [],
        "waiting_penalty": [],
        "hotspot_penalty": [],
        "queue_penalty": [],
    }

    try:
        obs, info = env.reset(seed=42)
        terminated = truncated = False

        while not (terminated or truncated):
            action = env.action_space.sample()
            obs, reward, terminated, truncated, info = env.step(action)

            metrics["co2_g"].append(info["step_co2_g"])
            metrics["waiting_s"].append(
                info["average_waiting_time_s"]
            )
            metrics["hotspot_mg"].append(info["hotspot_load_mg"])
            metrics["queue_fraction"].append(info["queue_fraction"])
            metrics["reward"].append(reward)

            for key in (
                "co2_penalty",
                "waiting_penalty",
                "hotspot_penalty",
                "queue_penalty",
            ):
                metrics[key].append(info[key])

        print("\n===== ECOTWIN REWARD DIAGNOSTICS =====")

        for name, values in metrics.items():
            values = np.asarray(values, dtype=float)

            print(f"\n{name}")
            print(f"  Mean:   {np.mean(values):.4f}")
            print(f"  Median: {np.median(values):.4f}")
            print(f"  P95:    {np.percentile(values, 95):.4f}")
            print(f"  Max:    {np.max(values):.4f}")

    finally:
        env.close()


if __name__ == "__main__":
    main()
