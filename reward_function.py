"""Configurable multi-objective reward for EcoTwin."""
from config_loader import load_config


def calculate_reward(wait_s, co2_g, hotspot_mg, queue_fraction, config=None):
    cfg = config if config is not None else load_config()
    reward_cfg = cfg.get("reward", {})
    norm = reward_cfg.get("normalization", {})

    wait_scale = max(float(norm.get("waiting_seconds", 60.0)), 1e-9)
    co2_scale = max(float(norm.get("co2_grams", 1.0)), 1e-9)
    hotspot_scale = max(float(norm.get("hotspot_mg", 1000.0)), 1e-9)

    wait = min(max(float(wait_s), 0.0) / wait_scale, 1.0)
    co2 = min(max(float(co2_g), 0.0) / co2_scale, 1.0)
    hotspot = min(max(float(hotspot_mg), 0.0) / hotspot_scale, 1.0)
    queue = min(max(float(queue_fraction), 0.0), 1.0)

    weights = {
        "waiting": float(reward_cfg.get("waiting_weight", 0.35)),
        "co2": float(reward_cfg.get("co2_weight", 0.30)),
        "hotspot": float(reward_cfg.get("hotspot_weight", 0.25)),
        "queue": float(reward_cfg.get("queue_weight", 0.10)),
    }
    if any(value < 0 for value in weights.values()):
        raise ValueError("Reward weights must be non-negative.")
    weight_total = sum(weights.values())
    if weight_total <= 0:
        raise ValueError("At least one reward weight must be positive.")
    # Normalize weights so their total remains one after TOML edits.
    weights = {key: value / weight_total for key, value in weights.items()}

    parts = {
        "waiting_penalty": wait,
        "co2_penalty": co2,
        "hotspot_penalty": hotspot,
        "queue_penalty": queue,
    }
    score = -(
        weights["waiting"] * wait
        + weights["co2"] * co2
        + weights["hotspot"] * hotspot
        + weights["queue"] * queue
    )
    return float(score), parts
