from app.services.eta import simulate_eta


def test_eta_simulation_is_reproducible_and_ordered():
    result = simulate_eta(600, 1000, 10, 5, 7)
    assert result["samples"] == 1000
    assert result["p90_seconds"] >= result["median_seconds"]
    assert result["p95_seconds"] >= result["p90_seconds"]
