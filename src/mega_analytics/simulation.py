"""Motor de simulação Monte Carlo vetorizado e reproduzível para a Mega-Sena."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from mega_analytics.combinatorics import (
    exact_consecutive_pairs_distribution,
    exact_sum_moments,
    overlap_distribution,
    parity_distribution,
)
from mega_analytics.config import DECADE_RANGES, DRAW_SIZE, TOTAL_BALLS


def run_monte_carlo_simulation(
    n_draws: int,
    seed: int = 42,
    real_contests: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Executa simulação Monte Carlo respeitando estritamente 6 dezenas distintas em 1..60.

    Usa `argpartition` vetorizado em lotes para suportar de milhares até milhões de
    sorteios com baixo consumo de memória e reprodutibilidade exata via `seed`.
    """
    if n_draws < 100 or n_draws > 2_000_000:
        raise ValueError("n_draws deve estar entre 100 e 2.000.000.")

    rng = np.random.default_rng(seed)
    chunk_size = 50_000

    ball_counts = np.zeros(TOTAL_BALLS, dtype=np.int64)
    parity_counts = np.zeros(DRAW_SIZE + 1, dtype=np.int64)
    band_counts = np.zeros(len(DECADE_RANGES), dtype=np.int64)
    consec_counts = np.zeros(DRAW_SIZE, dtype=np.int64)
    overlap_counts = np.zeros(DRAW_SIZE + 1, dtype=np.int64)

    sum_total = 0.0
    sum_sq_total = 0.0
    sum_min = 999
    sum_max = 0
    sum_hist = np.zeros(346, dtype=np.int64)  # somas válidas: 21..345

    prev_draw_mask: np.ndarray | None = None
    remaining = n_draws

    while remaining > 0:
        bs = min(chunk_size, remaining)
        # Sorteio exato sem reposição de 6 índices em 0..59 por linha
        idx = np.argpartition(rng.random((bs, TOTAL_BALLS)), DRAW_SIZE, axis=1)[:, :DRAW_SIZE]
        draws = np.sort(idx, axis=1) + 1  # valores 1..60 ordenados

        # Frequência das bolas
        ball_counts += np.bincount(idx.ravel(), minlength=TOTAL_BALLS)

        # Soma
        s = np.sum(draws, axis=1)
        sum_total += float(np.sum(s))
        sum_sq_total += float(np.sum(s.astype(np.float64) ** 2))
        sum_min = min(sum_min, int(np.min(s)))
        sum_max = max(sum_max, int(np.max(s)))
        sum_hist += np.bincount(s, minlength=346)

        # Paridade (quantidade de pares)
        evens = np.sum((draws % 2) == 0, axis=1)
        parity_counts += np.bincount(evens, minlength=DRAW_SIZE + 1)

        # Faixas de 10
        for b_idx, (_, lo, hi) in enumerate(DECADE_RANGES):
            band_counts[b_idx] += int(np.sum((draws >= lo) & (draws <= hi)))

        # Pares consecutivos
        diffs = np.diff(draws, axis=1)
        adj = np.sum(diffs == 1, axis=1)
        consec_counts += np.bincount(adj, minlength=DRAW_SIZE)

        # Repetições entre sorteios consecutivos (usando representação binária uint64!)
        bitmasks = np.zeros(bs, dtype=np.uint64)
        for col in range(DRAW_SIZE):
            bitmasks |= np.uint64(1) << draws[:, col].astype(np.uint64)
        if bs > 1:
            inter = np.bitwise_and(bitmasks[1:], bitmasks[:-1])
            ov = _popcount_uint64(inter)
            overlap_counts += np.bincount(ov, minlength=DRAW_SIZE + 1)
        if prev_draw_mask is not None:
            first_ov = int(int(prev_draw_mask & bitmasks[0]).bit_count())
            overlap_counts[first_ov] += 1
        prev_draw_mask = bitmasks[-1]

        remaining -= bs

    mean_sum = sum_total / n_draws
    var_sum = max(0.0, (sum_sq_total / n_draws) - (mean_sum * mean_sum))
    std_sum = math.sqrt(var_sum)

    theo_parity = parity_distribution()
    theo_consec = exact_consecutive_pairs_distribution()
    theo_overlap = overlap_distribution()
    theo_sum = exact_sum_moments()

    # Comparação opcional com dados reais históricos
    real_summary: dict[str, Any] | None = None
    if real_contests:
        rn = len(real_contests)
        r_mat = np.array([[c["d1"], c["d2"], c["d3"], c["d4"], c["d5"], c["d6"]] for c in real_contests], dtype=np.int32)
        r_balls = np.bincount(r_mat.ravel(), minlength=TOTAL_BALLS + 1)[1:]
        r_parity = np.bincount([int(c["pares"]) for c in real_contests], minlength=DRAW_SIZE + 1)
        r_sums = np.array([int(c["soma"]) for c in real_contests], dtype=np.int32)
        r_bands = [int(np.sum((r_mat >= lo) & (r_mat <= hi))) for _, lo, hi in DECADE_RANGES]
        r_diffs = np.diff(r_mat, axis=1)
        r_adj = np.bincount(np.sum(r_diffs == 1, axis=1), minlength=DRAW_SIZE)
        real_ov = np.zeros(DRAW_SIZE + 1, dtype=np.int64)
        for i in range(1, rn):
            real_ov[len(set(r_mat[i]) & set(r_mat[i - 1]))] += 1

        real_summary = {
            "n_concursos": rn,
            "ball_pct": [round(100.0 * int(x) / rn, 3) for x in r_balls],
            "parity_pct": [round(100.0 * int(x) / rn, 3) for x in r_parity],
            "band_pct": [round(100.0 * x / (rn * DRAW_SIZE), 3) for x in r_bands],
            "consecutive_pct": [round(100.0 * int(x) / rn, 3) for x in r_adj],
            "overlap_pct": [round(100.0 * int(x) / max(1, rn - 1), 3) for x in real_ov],
            "sum_mean": round(float(np.mean(r_sums)), 3),
            "sum_std": round(float(np.std(r_sums, ddof=1)), 3),
        }

    # Agrupa histograma da soma em bins de 10 para visualização limpa
    sum_bins = []
    for lo in range(20, 350, 10):
        hi = lo + 9
        cnt = int(np.sum(sum_hist[max(0, lo) : min(346, hi + 1)]))
        sum_bins.append({"faixa": f"{lo}-{hi}", "centro": lo + 4.5, "count": cnt, "pct": round(100.0 * cnt / n_draws, 4)})

    return {
        "is_simulated": True,
        "source_label": "SIMULAÇÃO MONTE CARLO (DADOS SINTÉTICOS — NÃO SÃO RESULTADOS REAIS)",
        "n_draws": n_draws,
        "seed": seed,
        "sum_stats": {
            "min": sum_min,
            "max": sum_max,
            "mean": round(mean_sum, 4),
            "std": round(std_sum, 4),
            "theoretical_mean": round(theo_sum["mean"], 4),
            "theoretical_std": round(theo_sum["std"], 4),
        },
        "sum_histogram": sum_bins,
        "frequencies": [
            {
                "dezena": i + 1,
                "count": int(ball_counts[i]),
                "pct_simulado": round(100.0 * int(ball_counts[i]) / n_draws, 3),
                "pct_teorico": 10.0,
                "pct_real": real_summary["ball_pct"][i] if real_summary else None,
            }
            for i in range(TOTAL_BALLS)
        ],
        "parity": [
            {
                "pares": p,
                "impares": DRAW_SIZE - p,
                "count": int(parity_counts[p]),
                "pct_simulado": round(100.0 * int(parity_counts[p]) / n_draws, 4),
                "pct_teorico": round(100.0 * theo_parity[p], 4),
                "pct_real": real_summary["parity_pct"][p] if real_summary else None,
            }
            for p in range(DRAW_SIZE + 1)
        ],
        "ranges": [
            {
                "faixa": label,
                "count": int(band_counts[idx]),
                "pct_simulado": round(100.0 * int(band_counts[idx]) / (n_draws * DRAW_SIZE), 3),
                "pct_teorico": round(100.0 / len(DECADE_RANGES), 3),
                "pct_real": real_summary["band_pct"][idx] if real_summary else None,
            }
            for idx, (label, _, _) in enumerate(DECADE_RANGES)
        ],
        "consecutive_pairs": [
            {
                "pares_consecutivos": k,
                "count": int(consec_counts[k]),
                "pct_simulado": round(100.0 * int(consec_counts[k]) / n_draws, 4),
                "pct_teorico": round(100.0 * theo_consec[k], 4),
                "pct_real": real_summary["consecutive_pct"][k] if real_summary else None,
            }
            for k in range(DRAW_SIZE)
        ],
        "repetitions": [
            {
                "repetidas": k,
                "count": int(overlap_counts[k]),
                "pct_simulado": round(100.0 * int(overlap_counts[k]) / max(1, n_draws - 1), 4),
                "pct_teorico": round(100.0 * theo_overlap[k], 4),
                "pct_real": real_summary["overlap_pct"][k] if real_summary else None,
            }
            for k in range(DRAW_SIZE + 1)
        ],
        "real_summary": real_summary,
    }


def _popcount_uint64(arr: np.ndarray) -> np.ndarray:
    """Contagem rápida de bits 1 (popcount) vetorizada para uint64 em NumPy."""
    x = arr.copy()
    x = x - ((x >> np.uint64(1)) & np.uint64(0x5555555555555555))
    x = (x & np.uint64(0x3333333333333333)) + ((x >> np.uint64(2)) & np.uint64(0x3333333333333333))
    x = (x + (x >> np.uint64(4))) & np.uint64(0x0F0F0F0F0F0F0F0F)
    return ((x * np.uint64(0x0101010101010101)) >> np.uint64(56)).astype(np.int64)
