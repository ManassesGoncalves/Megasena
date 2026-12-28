"""Testes do motor estatístico: fórmulas exatas, correção hipergeométrica e FDR."""

import numpy as np
from scipy import stats

from mega_analytics.stats_engine import (
    _hypergeom_chi2_uniformity,
    analyze_delays,
    analyze_frequencies,
    analyze_mega_da_virada,
    analyze_pairs_and_triples,
    analyze_parity,
    analyze_positions,
    analyze_repetitions,
    analyze_sequences_and_gaps,
    analyze_sums,
)


def _simulate_contests(n: int, seed: int = 42) -> list[dict]:
    rng = np.random.default_rng(seed)
    out = []
    for i in range(1, n + 1):
        balls = sorted(int(x) for x in rng.choice(np.arange(1, 61), size=6, replace=False))
        evens = sum(1 for b in balls if b % 2 == 0)
        out.append(
            {
                "numero": i,
                "data_apuracao": "2020-01-01",
                "d1": balls[0],
                "d2": balls[1],
                "d3": balls[2],
                "d4": balls[3],
                "d5": balls[4],
                "d6": balls[5],
                "soma": sum(balls),
                "pares": evens,
                "impares": 6 - evens,
                "is_mega_da_virada": 0,
                "virada_year": None,
                "ganhadores_sena": 0,
                "valor_arrecadado": 1.0,
            }
        )
    return out


def test_hypergeom_chi2_calibration_via_monte_carlo():
    """Sob sorteio justo sem reposição, o p-valor ajustado deve seguir Uniforme(0,1)."""
    rng = np.random.default_rng(123)
    p_values = []
    n_draws = 1000
    for _ in range(120):
        counts = np.zeros(60, dtype=np.int32)
        for _ in range(n_draws):
            draw = rng.choice(60, size=6, replace=False)
            counts[draw] += 1
        res = _hypergeom_chi2_uniformity(counts, n_draws)
        p_values.append(res["p_value"])
    ks = stats.kstest(p_values, "uniform")
    assert ks.pvalue > 0.01  # Bem calibrado!


def test_full_stats_pipeline_on_simulated_uniform_draws():
    contests = _simulate_contests(1500, seed=7)

    freq = analyze_frequencies(contests)
    assert freq["n_concursos"] == 1500
    assert sum(b["frequencia"] for b in freq["all_balls"]) == 9000
    assert freq["uniformity_test"]["p_value"] > 0.001

    delays = analyze_delays(contests)
    assert len(delays["all_balls"]) == 60
    assert all(b["atraso_atual"] >= 0 for b in delays["all_balls"])

    parity = analyze_parity(contests)
    assert sum(r["observado"] for r in parity["distribution"]) == 1500

    sums = analyze_sums(contests)
    assert 170 < sums["mean"] < 196
    assert 35 < sums["std"] < 46

    seq = analyze_sequences_and_gaps(contests)
    assert 0.35 < seq["mean_consecutive_pairs_observed"] < 0.65

    pt = analyze_pairs_and_triples(contests)
    assert pt["pairs"]["total_combinacoes_testadas"] == 1770
    assert pt["triples"]["total_combinacoes_testadas"] == 34220
    # Sob dados verdadeiramente aleatórios, FDR raramente gera falsos positivos
    assert pt["pairs"]["significativas_fdr_bh_05"] <= 2

    rep = analyze_repetitions(contests)
    assert rep["n_pares_consecutivos"] == 1499
    assert 0.45 < rep["mean_overlap_consecutive"] < 0.75

    pos = analyze_positions(contests)
    assert len(pos["positions"]) == 6
    assert pos["positions"][0]["media_observada"] < pos["positions"][5]["media_observada"]

    # Testa isolamento Mega da Virada
    virada = contests[-17:]
    for idx, v in enumerate(virada, start=2009):
        v["is_mega_da_virada"] = 1
        v["virada_year"] = idx
    vir_res = analyze_mega_da_virada(virada, contests[:-17])
    assert vir_res["n_edicoes"] == 17
    assert "AMOSTRA PEQUENA" in vir_res["small_sample_warning"]
