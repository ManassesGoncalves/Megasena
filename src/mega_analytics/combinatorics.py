"""Cálculos combinatórios exatos para a Mega-Sena (6 dezenas distintas em 1..60)."""

from __future__ import annotations

import math
from functools import lru_cache
from itertools import combinations_with_replacement

from mega_analytics.config import DRAW_SIZE, TOTAL_BALLS


def total_combinations(m: int = TOTAL_BALLS, k: int = DRAW_SIZE) -> int:
    """Retorna C(m, k). Para a Mega-Sena: C(60, 6) = 50.063.860."""
    return math.comb(m, k)


def total_combinations_factorial_ref(m: int = TOTAL_BALLS, k: int = DRAW_SIZE) -> int:
    """Implementação independente via fatorial explícito para validação cruzada."""
    return math.factorial(m) // (math.factorial(k) * math.factorial(m - k))


def single_bet_probability(m: int = TOTAL_BALLS, k: int = DRAW_SIZE) -> float:
    return 1.0 / total_combinations(m, k)


def ball_appearance_probability(m: int = TOTAL_BALLS, k: int = DRAW_SIZE) -> float:
    return k / m


def pair_cooccurrence_probability(m: int = TOTAL_BALLS, k: int = DRAW_SIZE) -> float:
    """P({i, j} subseteq D) = C(m-2, k-2) / C(m, k) = 1/118."""
    return math.comb(m - 2, k - 2) / math.comb(m, k)


def triple_cooccurrence_probability(m: int = TOTAL_BALLS, k: int = DRAW_SIZE) -> float:
    """P({i, j, l} subseteq D) = C(m-3, k-3) / C(m, k) = 1/1711."""
    return math.comb(m - 3, k - 3) / math.comb(m, k)


def expected_gap_between_appearances(m: int = TOTAL_BALLS, k: int = DRAW_SIZE) -> float:
    """Número esperado de concursos SEM aparição entre dois sorteios da mesma dezena.
    Para p = 6/60 = 0.1, E[gap] = (1 - p)/p = 9.0 (diferença média entre concursos = 10.0).
    """
    p = ball_appearance_probability(m, k)
    return (1.0 - p) / p


def parity_distribution(m: int = TOTAL_BALLS, k: int = DRAW_SIZE) -> dict[int, float]:
    """Distribuição hipergeométrica exata da quantidade de dezenas pares (0..k)."""
    evens = m // 2
    odds = m - evens
    denom = math.comb(m, k)
    return {
        p: (math.comb(evens, p) * math.comb(odds, k - p)) / denom
        for p in range(k + 1)
    }


def overlap_distribution(m: int = TOTAL_BALLS, k: int = DRAW_SIZE) -> dict[int, float]:
    """Distribuição hipergeométrica exata de repetições entre dois sorteios independentes."""
    denom = math.comb(m, k)
    return {
        r: (math.comb(k, r) * math.comb(m - k, k - r)) / denom
        for r in range(k + 1)
    }


@lru_cache(maxsize=4)
def exact_sum_counts(m: int = TOTAL_BALLS, k: int = DRAW_SIZE) -> dict[int, int]:
    """Distribuição exata da contagem de combinações por soma via programação dinâmica."""
    # dp[c] mapeia soma -> quantidade de subconjuntos de tamanho c
    dp: list[dict[int, int]] = [{} for _ in range(k + 1)]
    dp[0][0] = 1
    for num in range(1, m + 1):
        for c in range(min(k, num), 0, -1):
            prev = dp[c - 1]
            curr = dp[c]
            for s, cnt in prev.items():
                ns = s + num
                curr[ns] = curr.get(ns, 0) + cnt
    return dict(sorted(dp[k].items()))


def exact_sum_distribution(m: int = TOTAL_BALLS, k: int = DRAW_SIZE) -> dict[int, float]:
    counts = exact_sum_counts(m, k)
    denom = math.comb(m, k)
    return {s: c / denom for s, c in counts.items()}


def exact_sum_moments(m: int = TOTAL_BALLS, k: int = DRAW_SIZE) -> dict[str, float]:
    """Média, variância e desvio-padrão exatos da soma de k números distintos em 1..m."""
    mean = k * (m + 1) / 2.0
    # Amostragem sem reposição da uniforme discreta {1..m}:
    pop_var = (m * m - 1) / 12.0
    fpc = (m - k) / (m - 1)  # correção de população finita
    var = k * pop_var * fpc
    return {"mean": mean, "variance": var, "std": math.sqrt(var)}


def order_statistic_expected_means(m: int = TOTAL_BALLS, k: int = DRAW_SIZE) -> dict[int, float]:
    """Esperança exata da j-ésima dezena ordenada (1 <= j <= k): j * (m + 1) / (k + 1)."""
    return {j: j * (m + 1) / (k + 1) for j in range(1, k + 1)}


def exact_consecutive_pairs_distribution(
    m: int = TOTAL_BALLS,
    k: int = DRAW_SIZE,
) -> dict[int, float]:
    """Distribuição exata do número de pares adjacentes (i, i+1) presentes no sorteio.

    Usa DP sobre os números 1..m rastreando (escolhidos, pares_adjacentes, ultimo_foi_escolhido).
    """
    denom = math.comb(m, k)
    # estado: (c, adj, prev_picked) -> count
    states: dict[tuple[int, int, int], int] = {(0, 0, 0): 1}
    for _ in range(1, m + 1):
        new_states: dict[tuple[int, int, int], int] = {}
        for (c, adj, prev), cnt in states.items():
            # não escolher este número
            key0 = (c, adj, 0)
            new_states[key0] = new_states.get(key0, 0) + cnt
            # escolher este número
            if c < k:
                key1 = (c + 1, adj + prev, 1)
                new_states[key1] = new_states.get(key1, 0) + cnt
        states = new_states

    counts: dict[int, int] = {a: 0 for a in range(k)}
    for (c, adj, _), cnt in states.items():
        if c == k:
            counts[adj] = counts.get(adj, 0) + cnt
    return {a: cnt / denom for a, cnt in sorted(counts.items())}


def exact_expected_consecutive_pairs(m: int = TOTAL_BALLS, k: int = DRAW_SIZE) -> float:
    """Linearidade da esperança: (m-1) * C(m-2, k-2) / C(m, k). Para (60, 6) = 0.5 exatamente."""
    return (m - 1) * pair_cooccurrence_probability(m, k)


def decade_profile_distribution(
    num_bands: int = 6,
    band_size: int = 10,
    k: int = DRAW_SIZE,
) -> dict[tuple[int, ...], float]:
    """Distribuição exata do perfil ordenado de dezenas por faixa (ex.: (2,1,1,1,1,0))."""
    m = num_bands * band_size
    denom = math.comb(m, k)
    profiles: dict[tuple[int, ...], int] = {}

    def _rec(band_idx: int, remaining: int, current: list[int]) -> None:
        if band_idx == num_bands:
            if remaining == 0:
                ways = 1
                for cnt in current:
                    ways *= math.comb(band_size, cnt)
                profile = tuple(sorted(current, reverse=True))
                profiles[profile] = profiles.get(profile, 0) + ways
            return
        max_take = min(remaining, band_size)
        for take in range(max_take + 1):
            current.append(take)
            _rec(band_idx + 1, remaining - take, current)
            current.pop()

    _rec(0, k, [])
    return {p: c / denom for p, c in sorted(profiles.items(), key=lambda x: -x[1])}


def coverage_probability_sena(distinct_bets: int) -> float:
    """Probabilidade exata de acertar as 6 dezenas com N apostas simples distintas."""
    if distinct_bets < 0:
        raise ValueError("Número de apostas deve ser não negativo.")
    denom = total_combinations()
    return min(1.0, distinct_bets / denom)
