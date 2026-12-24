"""Validate and print the active EcoTwin TOML configuration."""
from config_loader import load_config, resolve_project_path

def main():
    cfg = load_config()
    scenario = resolve_project_path(cfg["simulation"]["sumo_config"])
    if not scenario.is_file():
        raise FileNotFoundError(f"Configured SUMO scenario does not exist: {scenario}")
    weights = cfg["reward"]
    total = sum(float(weights[key]) for key in
                ("waiting_weight", "co2_weight", "hotspot_weight", "queue_weight"))
    if total <= 0:
        raise ValueError("Reward weights must have a positive sum.")
    print(f"Configuration: OK")
    print(f"SUMO scenario: {scenario}")
    print(f"Reward weight sum: {total:.4f} (normalized by reward_function.py)")
    print(f"Control interval: {cfg['simulation']['control_interval']} simulation steps")
    print(f"Episode duration: {cfg['simulation']['episode_seconds']} seconds")

if __name__ == "__main__":
    main()
