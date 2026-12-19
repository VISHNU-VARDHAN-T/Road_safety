import numpy as np


def simulate_eta(
    base_duration_seconds: float,
    samples: int,
    mean_delay_percent: float,
    std_delay_percent: float,
    random_seed: int | None = None,
) -> dict:
    """Optional scenario simulation; it is not live traffic prediction."""
    rng = np.random.default_rng(random_seed)
    delay_percent = rng.normal(mean_delay_percent, std_delay_percent, samples)
    delay_percent = np.clip(delay_percent, 0, 500)
    durations = base_duration_seconds * (1 + delay_percent / 100.0)
    return {
        "samples": int(samples),
        "base_duration_seconds": round(float(base_duration_seconds), 2),
        "mean_seconds": round(float(np.mean(durations)), 2),
        "median_seconds": round(float(np.percentile(durations, 50)), 2),
        "p90_seconds": round(float(np.percentile(durations, 90)), 2),
        "p95_seconds": round(float(np.percentile(durations, 95)), 2),
        "note": "Illustrative delay scenarios only; not live traffic data or a guaranteed ETA.",
    }
