"""Testes matemáticos de referência e validação cruzada combinatória."""

import math

import pytest

from mega_analytics.combinatorics import (
    ball_appearance_probability,
    coverage_probability_sena,
    decade_profile_distribution,
    exact_consecutive_pairs_distribution,
    exact_expected_consecutive_pairs,
    exact_sum_counts,
    exact_sum_distribution,
    exact_sum_moments,
    expected_gap_between_appearances,
    order_statistic_expected_means,
    overlap_distribution,
    pair_cooccurrence_probability,
    parity_distribution,
    single_bet_probability,
    total_combinations,
    total_combinations_factorial_ref,
    triple_cooccurrence_probability,
)


def test_total_combinations_exact_and_cross_check():
    assert total_combinations() == 50_063_860
    assert total_combinations() == total_combinations_factorial_ref()
    assert math.isclose(single_bet_probability(), 1 / 50_063_860, rel_tol=1e-15)


def test_parity_distribution_exact_values_and_sum_to_one():
    dist = parity_distribution()
    assert len(dist) == 7
    assert math.isclose(sum(dist.values()), 1.0, rel_tol=1e-15)
    # Simetria perfeita entre pares e ímpares
    for k in range(4):
        assert math.isclose(dist[k], dist[6 - k], rel_tol=1e-15)
    # Valores exatos conferidos manualmente:
    assert math.isclose(dist[0], 593_775 / 50_063_860, rel_tol=1e-15)
    assert math.isclose(dist[1], 4_275_180 / 50_063_860, rel_tol=1e-15)  # ~8.5395%
    assert math.isclose(dist[2], 11_921_175 / 50_063_860, rel_tol=1e-15)
    assert math.isclose(dist[3], 16_483_600 / 50_063_860, rel_tol=1e-15)


def test_overlap_distribution_exact():
    dist = overlap_distribution()
    assert math.isclose(sum(dist.values()), 1.0, rel_tol=1e-15)
    expected_mean = sum(k * p for k, p in dist.items())
    assert math.isclose(expected_mean, 0.6, rel_tol=1e-14)
    assert math.isclose(dist[6], 1 / 50_063_860, rel_tol=1e-15)


def test_exact_sum_distribution_and_moments_cross_check():
    counts = exact_sum_counts()
    assert min(counts.keys()) == 1 + 2 + 3 + 4 + 5 + 6  # 21
    assert max(counts.keys()) == 55 + 56 + 57 + 58 + 59 + 60  # 345
    assert sum(counts.values()) == 50_063_860

    dist = exact_sum_distribution()
    # Validação cruzada: momentos calculados pela DP exata vs fórmula fechada
    mean_dp = sum(s * p for s, p in dist.items())
    var_dp = sum(((s - mean_dp) ** 2) * p for s, p in dist.items())
    closed = exact_sum_moments()
    assert math.isclose(mean_dp, closed["mean"], rel_tol=1e-12)
    assert math.isclose(closed["mean"], 183.0, rel_tol=1e-15)
    assert math.isclose(var_dp, closed["variance"], rel_tol=1e-12)
    assert math.isclose(closed["variance"], 1647.0, rel_tol=1e-15)


def test_consecutive_pairs_distribution_cross_check():
    dist = exact_consecutive_pairs_distribution()
    assert math.isclose(sum(dist.values()), 1.0, rel_tol=1e-15)
    mean_dp = sum(k * p for k, p in dist.items())
    assert math.isclose(mean_dp, exact_expected_consecutive_pairs(), rel_tol=1e-14)
    assert math.isclose(mean_dp, 0.5, rel_tol=1e-14)
    # P(5 pares consecutivos) = 55 sequências de 6 seguidos / 50.063.860
    assert math.isclose(dist[5], 55 / 50_063_860, rel_tol=1e-15)


def test_decade_profile_distribution_exact():
    dist = decade_profile_distribution()
    assert math.isclose(sum(dist.values()), 1.0, rel_tol=1e-15)
    # Perfil (1,1,1,1,1,1): 10^6 / 50.063.860
    assert math.isclose(dist[(1, 1, 1, 1, 1, 1)], 1_000_000 / 50_063_860, rel_tol=1e-15)


def test_ball_pair_triple_gap_and_order_stats():
    assert math.isclose(ball_appearance_probability(), 0.1, rel_tol=1e-15)
    assert math.isclose(pair_cooccurrence_probability(), 1 / 118, rel_tol=1e-15)
    assert math.isclose(triple_cooccurrence_probability(), 1 / 1711, rel_tol=1e-15)
    assert math.isclose(expected_gap_between_appearances(), 9.0, rel_tol=1e-15)

    means = order_statistic_expected_means()
    assert math.isclose(means[1] + means[6], 61.0, rel_tol=1e-15)
    assert math.isclose(sum(means.values()), 183.0, rel_tol=1e-14)


def test_coverage_probability_sena():
    assert coverage_probability_sena(0) == 0.0
    assert math.isclose(coverage_probability_sena(10), 10 / 50_063_860, rel_tol=1e-15)
    assert coverage_probability_sena(60_000_000) == 1.0
    with pytest.raises(ValueError):
        coverage_probability_sena(-1)
