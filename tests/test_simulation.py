"""Testes do motor de simulação Monte Carlo."""

import math

from mega_analytics.simulation import run_monte_carlo_simulation


def test_monte_carlo_reproducible_and_unbiased():
    r1 = run_monte_carlo_simulation(n_draws=50_000, seed=1234)
    r2 = run_monte_carlo_simulation(n_draws=50_000, seed=1234)

    # Reprodutibilidade exata com a mesma semente
    assert r1["sum_stats"] == r2["sum_stats"]
    assert r1["frequencies"] == r2["frequencies"]
    assert r1["is_simulated"] is True

    # Aproximação às grandezas teóricas exatas
    assert abs(r1["sum_stats"]["mean"] - 183.0) < 1.0
    assert abs(r1["sum_stats"]["std"] - 40.583) < 1.0
    assert sum(x["count"] for x in r1["frequencies"]) == 50_000 * 6
    assert sum(x["count"] for x in r1["parity"]) == 50_000
    assert sum(x["count"] for x in r1["consecutive_pairs"]) == 50_000
    assert sum(x["count"] for x in r1["repetitions"]) == 49_999
    # 3 pares / 3 ímpares deve ficar bem perto de 32,93%
    p3 = next(x["pct_simulado"] for x in r1["parity"] if x["pares"] == 3)
    assert math.isclose(p3, 32.9251, abs_tol=1.0)
