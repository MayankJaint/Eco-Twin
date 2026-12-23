def calculate_reward(wait_s, co2_g, hotspot_mg, queue_fraction):
    # Initial normalized weights; calibrate against baseline runs.
    wait = min(max(wait_s,  0.0) / 60.0, 1.0)
    co2 = min(max(co2_g, 0.0) / 1.0, 1.0)
    hotspot = min(max(hotspot_mg, 0.0) / 1000.0, 1.0)
    queue = min(max(queue_fraction, 0.0), 1.0)
    parts = {
        "waiting_penalty": wait,
        "co2_penalty": co2,
        "hotspot_penalty": hotspot,
        "queue_penalty": queue,
    }
    score = -(0.35 * wait + 0.30 * co2 + 0.25 * hotspot + 0.10 * queue)
    return float(score), parts
