"""Motor estatístico e probabilístico determinístico para Mega-Sena e Mega da Virada."""

from __future__ import annotations

import math
from collections import Counter
from itertools import combinations
from typing import Any

import numpy as np
from scipy import stats
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import proportion_confint

from mega_analytics.combinatorics import (
    ball_appearance_probability,
    decade_profile_distribution,
    exact_consecutive_pairs_distribution,
    exact_expected_consecutive_pairs,
    exact_sum_distribution,
    exact_sum_moments,
    expected_gap_between_appearances,
    order_statistic_expected_means,
    overlap_distribution,
    pair_cooccurrence_probability,
    parity_distribution,
    total_combinations,
    triple_cooccurrence_probability,
)
from mega_analytics.config import DECADE_RANGES, DRAW_SIZE, ROLLING_WINDOWS, TOTAL_BALLS


def _extract_matrix(contests: list[dict[str, Any]]) -> np.ndarray:
    return np.array(
        [[c["d1"], c["d2"], c["d3"], c["d4"], c["d5"], c["d6"]] for c in contests],
        dtype=np.int32,
    )


def _hypergeom_chi2_uniformity(counts: np.ndarray, n_draws: int) -> dict[str, Any]:
    """Teste qui-quadrado ajustado para amostragem sem reposição (6 de 60).

    Para cada concurso, as 60 variáveis indicadoras têm variância p(1-p) e
    covariância -p(1-p)/(m-1). Assim, o maior autovalor não-nulo de Cov(O/sqrt(E))
    é (m - k)/(m - 1) = 54/59. Multiplicando a estatística ingênua por 59/54,
    obtemos a distribuição assintótica exata chi²(df=59).
    """
    m = TOTAL_BALLS
    k = DRAW_SIZE
    expected = n_draws * k / m
    naive_stat = float(np.sum((counts - expected) ** 2 / expected))
    correction = (m - 1) / (m - k)  # 59 / 54
    adj_stat = naive_stat * correction
    df = m - 1
    p_value = float(stats.chi2.sf(adj_stat, df))
    return {
        "expected_per_ball": round(expected, 4),
        "naive_chi2": round(naive_stat, 4),
        "adjusted_chi2": round(adj_stat, 4),
        "correction_factor": round(correction, 6),
        "df": df,
        "p_value": round(p_value, 6),
        "is_uniform_at_05": bool(p_value >= 0.05),
    }


def analyze_frequencies(
    contests: list[dict[str, Any]],
    windows: tuple[int, ...] = ROLLING_WINDOWS,
) -> dict[str, Any]:
    n = len(contests)
    mat = _extract_matrix(contests)
    p = ball_appearance_probability()
    expected = n * p
    std_binom = math.sqrt(n * p * (1.0 - p))

    counts = np.bincount(mat.ravel(), minlength=TOTAL_BALLS + 1)[1:]

    window_counts: dict[int, np.ndarray] = {}
    for w in windows:
        if n >= w:
            window_counts[w] = np.bincount(mat[-w:].ravel(), minlength=TOTAL_BALLS + 1)[1:]

    balls: list[dict[str, Any]] = []
    for num in range(1, TOTAL_BALLS + 1):
        c = int(counts[num - 1])
        ci_low, ci_high = proportion_confint(c, n, alpha=0.05, method="wilson") if n > 0 else (0.0, 0.0)
        z = (c - expected) / std_binom if std_binom > 0 else 0.0
        entry: dict[str, Any] = {
            "dezena": num,
            "frequencia": c,
            "frequencia_relativa": round(c / n, 6) if n > 0 else 0.0,
            "percentual_concursos": round(100.0 * c / n, 3) if n > 0 else 0.0,
            "esperado": round(expected, 2),
            "desvio": round(c - expected, 2),
            "z_score": round(z, 3),
            "ic95_inf_pct": round(100.0 * float(ci_low), 3),
            "ic95_sup_pct": round(100.0 * float(ci_high), 3),
        }
        for w, wc in window_counts.items():
            entry[f"ultimos_{w}"] = int(wc[num - 1])
        balls.append(entry)

    ranked_desc = sorted(balls, key=lambda x: (-x["frequencia"], x["dezena"]))
    ranked_asc = sorted(balls, key=lambda x: (x["frequencia"], x["dezena"]))

    uniformity = _hypergeom_chi2_uniformity(counts, n) if n > 0 else {}
    return {
        "n_concursos": n,
        "total_bolas_sorteadas": n * DRAW_SIZE,
        "uniformity_test": uniformity,
        "top_10": ranked_desc[:10],
        "bottom_10": ranked_asc[:10],
        "all_balls": balls,
    }


def analyze_delays(contests: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(contests)
    last_idx: dict[int, int] = {}
    gaps: dict[int, list[int]] = {num: [] for num in range(1, TOTAL_BALLS + 1)}

    for idx, c in enumerate(contests):
        for col in ("d1", "d2", "d3", "d4", "d5", "d6"):
            num = int(c[col])
            if num in last_idx:
                gaps[num].append(idx - last_idx[num] - 1)
            last_idx[num] = idx

    expected_gap = expected_gap_between_appearances()
    rows: list[dict[str, Any]] = []
    for num in range(1, TOTAL_BALLS + 1):
        current_delay = (n - 1 - last_idx[num]) if num in last_idx else n
        num_gaps = gaps[num]
        rows.append(
            {
                "dezena": num,
                "atraso_atual": current_delay,
                "maior_atraso_historico": max(num_gaps) if num_gaps else None,
                "intervalo_medio": round(float(np.mean(num_gaps)), 2) if num_gaps else None,
                "intervalo_mediano": round(float(np.median(num_gaps)), 2) if num_gaps else None,
                "desvio_padrao_intervalo": round(float(np.std(num_gaps, ddof=1)), 2) if len(num_gaps) > 1 else None,
                "intervalo_teorico_esperado": round(expected_gap, 2),
                "total_aparicoes": len(num_gaps) + (1 if num in last_idx else 0),
                "nunca_sorteada": num not in last_idx,
            }
        )

    ranked = sorted(rows, key=lambda x: (-x["atraso_atual"], x["dezena"]))
    return {
        "expected_gap_theoretical": expected_gap,
        "warning": (
            "Atraso histórico NÃO aumenta a probabilidade futura de uma dezena. "
            "Em sorteios independentes, cada dezena mantém probabilidade exata de 6/60 = 10% por concurso."
        ),
        "top_10_delayed": ranked[:10],
        "all_balls": rows,
    }


def analyze_parity(contests: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(contests)
    obs_counter = Counter(int(c["pares"]) for c in contests)
    theo_dist = parity_distribution()

    rows: list[dict[str, Any]] = []
    obs_list = []
    exp_list = []
    for evens in range(DRAW_SIZE + 1):
        obs = obs_counter.get(evens, 0)
        theo_p = theo_dist[evens]
        exp = n * theo_p
        obs_list.append(obs)
        exp_list.append(exp)
        rows.append(
            {
                "pares": evens,
                "impares": DRAW_SIZE - evens,
                "observado": obs,
                "percentual_observado": round(100.0 * obs / n, 3) if n > 0 else 0.0,
                "probabilidade_teorica_pct": round(100.0 * theo_p, 4),
                "esperado": round(exp, 2),
                "desvio": round(obs - exp, 2),
            }
        )

    chi2_res: dict[str, Any] = {}
    if n > 0:
        # Só aplica qui-quadrado direto se todas as frequências esperadas >= 5; senão agrupa caudas
        if min(exp_list) >= 5.0:
            stat, pval = stats.chisquare(obs_list, f_exp=exp_list)
            chi2_res = {"chi2": round(float(stat), 4), "df": len(obs_list) - 1, "p_value": round(float(pval), 6), "grouped_tails": False}
        else:
            grouped_obs = [obs_list[0] + obs_list[1], obs_list[2], obs_list[3], obs_list[4], obs_list[5] + obs_list[6]]
            grouped_exp = [exp_list[0] + exp_list[1], exp_list[2], exp_list[3], exp_list[4], exp_list[5] + exp_list[6]]
            if min(grouped_exp) >= 1.0:
                stat, pval = stats.chisquare(grouped_obs, f_exp=grouped_exp)
                chi2_res = {"chi2": round(float(stat), 4), "df": len(grouped_obs) - 1, "p_value": round(float(pval), 6), "grouped_tails": True}

    return {"distribution": rows, "chi2_test": chi2_res}


def analyze_ranges(contests: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(contests)
    mat = _extract_matrix(contests)
    band_counts: list[dict[str, Any]] = []
    for label, lo, hi in DECADE_RANGES:
        obs = int(np.sum((mat >= lo) & (mat <= hi)))
        exp = float(n)  # 6 * N * (10 / 60) = N
        band_counts.append(
            {
                "faixa": label,
                "observado": obs,
                "percentual_bolas": round(100.0 * obs / (n * DRAW_SIZE), 3) if n > 0 else 0.0,
                "esperado": round(exp, 2),
                "desvio": round(obs - exp, 2),
            }
        )

    # Perfil ordenado por concurso (ex.: 2-1-1-1-1-0)
    profile_counter: Counter[tuple[int, ...]] = Counter()
    for row in mat:
        cnts = [int(np.sum((row >= lo) & (row <= hi))) for _, lo, hi in DECADE_RANGES]
        profile_counter[tuple(sorted(cnts, reverse=True))] += 1

    theo_profiles = decade_profile_distribution()
    profiles_out: list[dict[str, Any]] = []
    for prof, theo_p in theo_profiles.items():
        obs = profile_counter.get(prof, 0)
        exp = n * theo_p
        profiles_out.append(
            {
                "perfil": "-".join(str(x) for x in prof),
                "observado": obs,
                "percentual_observado": round(100.0 * obs / n, 3) if n > 0 else 0.0,
                "probabilidade_teorica_pct": round(100.0 * theo_p, 4),
                "esperado": round(exp, 2),
            }
        )

    # Baixos (01-20), médios (21-40), altos (41-60)
    bmh = {
        "01-20": int(np.sum(mat <= 20)),
        "21-40": int(np.sum((mat >= 21) & (mat <= 40))),
        "41-60": int(np.sum(mat >= 41)),
        "esperado_por_terco": 2.0 * n,
    }

    return {
        "decade_bands": band_counts,
        "profiles": profiles_out[:12],
        "low_mid_high": bmh,
    }


def analyze_sums(contests: list[dict[str, Any]]) -> dict[str, Any]:
    sums = np.array([int(c["soma"]) for c in contests], dtype=np.int32)
    n = len(sums)
    theo_moments = exact_sum_moments()
    mode_vals = stats.mode(sums, keepdims=False) if n > 0 else None

    ks_result: dict[str, Any] = {}
    if n > 0:
        exact_dist = exact_sum_distribution()
        all_s = sorted(exact_dist.keys())
        cdf_vals = np.cumsum([exact_dist[s] for s in all_s])
        min_s = all_s[0]

        def _exact_cdf(x: np.ndarray) -> np.ndarray:
            arr = np.asarray(x)
            idx = np.floor(arr).astype(int) - min_s
            out = np.zeros_like(arr, dtype=float)
            mask_hi = idx >= len(cdf_vals)
            mask_mid = (idx >= 0) & (~mask_hi)
            out[mask_hi] = 1.0
            out[mask_mid] = cdf_vals[idx[mask_mid]]
            return out

        # Calcula estatística D exata contra a CDF discreta
        sorted_sums = np.sort(sums)
        emp_hi = np.arange(1, n + 1) / n
        emp_lo = np.arange(0, n) / n
        theo_cdf_at_obs = _exact_cdf(sorted_sums)
        d_stat = float(np.max(np.maximum(np.abs(emp_hi - theo_cdf_at_obs), np.abs(emp_lo - theo_cdf_at_obs))))
        # Aproximação de Kolmogorov (conservadora para variável discreta)
        ks_res_scipy = stats.kstest(sums, _exact_cdf)
        ks_result = {
            "d_statistic": round(d_stat, 5),
            "p_value_asymptotic_conservative": round(float(ks_res_scipy.pvalue), 6),
        }

    q1, med, q3 = (float(x) for x in np.percentile(sums, [25, 50, 75])) if n > 0 else (0.0, 0.0, 0.0)
    return {
        "n_concursos": n,
        "min": int(np.min(sums)) if n > 0 else None,
        "max": int(np.max(sums)) if n > 0 else None,
        "mean": round(float(np.mean(sums)), 3) if n > 0 else None,
        "median": round(med, 3) if n > 0 else None,
        "mode": int(mode_vals.mode) if mode_vals is not None else None,
        "mode_count": int(mode_vals.count) if mode_vals is not None else None,
        "std": round(float(np.std(sums, ddof=1)), 3) if n > 1 else None,
        "q1": round(q1, 3),
        "q3": round(q3, 3),
        "skewness": round(float(stats.skew(sums)), 4) if n > 2 else None,
        "excess_kurtosis": round(float(stats.kurtosis(sums)), 4) if n > 3 else None,
        "theoretical_mean": round(theo_moments["mean"], 4),
        "theoretical_std": round(theo_moments["std"], 4),
        "theoretical_variance": round(theo_moments["variance"], 4),
        "ks_test_vs_exact_combinatorial": ks_result,
    }


def analyze_sequences_and_gaps(contests: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(contests)
    mat = _extract_matrix(contests)
    diffs = np.diff(mat, axis=1)  # shape (n, 5)
    adj_pairs_per_draw = np.sum(diffs == 1, axis=1)
    has_triple = 0
    for row in mat:
        run = 1
        found = False
        for i in range(1, DRAW_SIZE):
            if row[i] == row[i - 1] + 1:
                run += 1
                if run >= 3:
                    found = True
            else:
                run = 1
        if found:
            has_triple += 1

    obs_counter = Counter(int(x) for x in adj_pairs_per_draw)
    theo_dist = exact_consecutive_pairs_distribution()
    dist_rows = []
    for k in range(DRAW_SIZE):
        obs = obs_counter.get(k, 0)
        theo_p = theo_dist[k]
        dist_rows.append(
            {
                "pares_consecutivos": k,
                "observado": obs,
                "percentual_observado": round(100.0 * obs / n, 3) if n > 0 else 0.0,
                "probabilidade_teorica_pct": round(100.0 * theo_p, 4),
                "esperado": round(n * theo_p, 2),
            }
        )

    return {
        "mean_consecutive_pairs_observed": round(float(np.mean(adj_pairs_per_draw)), 4) if n > 0 else None,
        "mean_consecutive_pairs_theoretical": round(exact_expected_consecutive_pairs(), 4),
        "draws_with_at_least_one_consecutive_pair": int(np.sum(adj_pairs_per_draw >= 1)),
        "draws_with_at_least_one_consecutive_pair_pct": round(100.0 * float(np.mean(adj_pairs_per_draw >= 1)), 3) if n > 0 else 0.0,
        "draws_with_triple_or_more_consecutive": has_triple,
        "mean_internal_gap": round(float(np.mean(diffs)), 3) if n > 0 else None,
        "median_internal_gap": round(float(np.median(diffs)), 2) if n > 0 else None,
        "max_internal_gap": int(np.max(diffs)) if n > 0 else None,
        "distribution": dist_rows,
    }


def analyze_pairs_and_triples(contests: list[dict[str, Any]], top_k: int = 15) -> dict[str, Any]:
    """Analisa todas as C(60,2)=1.770 duplas e C(60,3)=34.220 trincas com correção FDR e Bonferroni."""
    n = len(contests)
    pair_counter: Counter[tuple[int, int]] = Counter()
    triple_counter: Counter[tuple[int, int, int]] = Counter()

    for c in contests:
        balls = (c["d1"], c["d2"], c["d3"], c["d4"], c["d5"], c["d6"])
        pair_counter.update(combinations(balls, 2))
        triple_counter.update(combinations(balls, 3))

    def _evaluate(all_combos: list[tuple[int, ...]], counter: Counter, p_comb: float) -> dict[str, Any]:
        total_tests = len(all_combos)
        exp = n * p_comb
        obs_arr = np.array([counter.get(cb, 0) for cb in all_combos], dtype=np.int32)
        pvals = np.array(
            [stats.binomtest(int(k_obs), n, p_comb, alternative="two-sided").pvalue for k_obs in obs_arr],
            dtype=np.float64,
        )
        reject_fdr, qvals, _, _ = multipletests(pvals, alpha=0.05, method="fdr_bh")
        reject_bonf, pvals_bonf, _, _ = multipletests(pvals, alpha=0.05, method="bonferroni")

        order = np.argsort(-obs_arr)
        top_items = []
        for idx in order[:top_k]:
            cb = all_combos[int(idx)]
            k_obs = int(obs_arr[int(idx)])
            ci_low, ci_high = proportion_confint(k_obs, n, alpha=0.05, method="wilson")
            top_items.append(
                {
                    "combinacao": [int(x) for x in cb],
                    "observado": k_obs,
                    "esperado": round(exp, 2),
                    "desvio": round(k_obs - exp, 2),
                    "p_valor_bruto": round(float(pvals[int(idx)]), 6),
                    "q_valor_fdr_bh": round(float(qvals[int(idx)]), 6),
                    "p_valor_bonferroni": round(float(pvals_bonf[int(idx)]), 6),
                    "significativo_fdr_05": bool(reject_fdr[int(idx)]),
                    "ic95_freq_inf": round(float(ci_low * n), 2),
                    "ic95_freq_sup": round(float(ci_high * n), 2),
                }
            )

        return {
            "total_combinacoes_testadas": total_tests,
            "esperado_por_combinacao": round(exp, 3),
            "significativas_p_bruto_05": int(np.sum(pvals < 0.05)),
            "esperado_falsos_positivos_bruto_05": round(total_tests * 0.05, 1),
            "significativas_fdr_bh_05": int(np.sum(reject_fdr)),
            "significativas_bonferroni_05": int(np.sum(reject_bonf)),
            "top": top_items,
            "max_observado": int(np.max(obs_arr)),
            "min_observado": int(np.min(obs_arr)),
        }

    all_pairs = list(combinations(range(1, TOTAL_BALLS + 1), 2))
    all_triples = list(combinations(range(1, TOTAL_BALLS + 1), 3))

    return {
        "pairs": _evaluate(all_pairs, pair_counter, pair_cooccurrence_probability()),
        "triples": _evaluate(all_triples, triple_counter, triple_cooccurrence_probability()),
    }


def analyze_repetitions(contests: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(contests)
    sets = [set((c["d1"], c["d2"], c["d3"], c["d4"], c["d5"], c["d6"])) for c in contests]

    consecutive_overlaps = [len(sets[i] & sets[i - 1]) for i in range(1, n)]
    obs_counter = Counter(consecutive_overlaps)
    theo_dist = overlap_distribution()

    dist_rows = []
    for k in range(DRAW_SIZE + 1):
        obs = obs_counter.get(k, 0)
        theo_p = theo_dist[k]
        dist_rows.append(
            {
                "repetidas": k,
                "observado": obs,
                "percentual_observado": round(100.0 * obs / (n - 1), 3) if n > 1 else 0.0,
                "probabilidade_teorica_pct": round(100.0 * theo_p, 4),
                "esperado": round((n - 1) * theo_p, 2) if n > 1 else 0.0,
            }
        )

    lags = {}
    for lag in (1, 2, 3, 5, 10):
        if n > lag:
            ov = [len(sets[i] & sets[i - lag]) for i in range(lag, n)]
            lags[f"lag_{lag}"] = {
                "media_observada": round(float(np.mean(ov)), 4),
                "media_teorica": 0.6,
                "maximo": int(max(ov)),
            }

    # Verifica se já houve algum sorteio idêntico (6 dezenas repetidas em toda a história)
    combo_counter = Counter(frozenset(s) for s in sets)
    exact_duplicates = [sorted(cb) for cb, cnt in combo_counter.items() if cnt > 1]
    quina_matches = 0
    for i in range(n):
        si = sets[i]
        for j in range(i + 1, n):
            if len(si & sets[j]) == 5:
                quina_matches += 1

    return {
        "n_pares_consecutivos": max(0, n - 1),
        "mean_overlap_consecutive": round(float(np.mean(consecutive_overlaps)), 4) if consecutive_overlaps else None,
        "mean_overlap_theoretical": 0.6,
        "distribution": dist_rows,
        "lags": lags,
        "combinacoes_identicas_na_historia": exact_duplicates,
        "pares_de_concursos_com_5_dezenas_em_comum": quina_matches,
    }


def analyze_positions(contests: list[dict[str, Any]]) -> dict[str, Any]:
    mat = _extract_matrix(contests)
    theo = order_statistic_expected_means()
    rows = []
    for pos in range(1, DRAW_SIZE + 1):
        col = mat[:, pos - 1]
        rows.append(
            {
                "posicao": pos,
                "media_observada": round(float(np.mean(col)), 3),
                "media_teorica": round(theo[pos], 3),
                "mediana": round(float(np.median(col)), 2),
                "desvio_padrao": round(float(np.std(col, ddof=1)), 3) if len(col) > 1 else None,
                "min": int(np.min(col)),
                "max": int(np.max(col)),
            }
        )
    return {"positions": rows}


def analyze_temporal_independence(contests: list[dict[str, Any]]) -> dict[str, Any]:
    sums = np.array([int(c["soma"]) for c in contests], dtype=np.float64)
    evens = np.array([int(c["pares"]) for c in contests], dtype=np.float64)
    n = len(sums)
    if n < 10:
        return {"insufficient_data": True}

    r_sum, p_sum = stats.pearsonr(sums[:-1], sums[1:])
    r_even, p_even = stats.pearsonr(evens[:-1], evens[1:])

    # Runs test acima/abaixo da mediana teórica da soma (183)
    signs = (sums > 183).astype(int)
    signs = signs[sums != 183]
    runs = 1 + int(np.sum(signs[1:] != signs[:-1]))
    n1 = int(np.sum(signs == 1))
    n0 = int(np.sum(signs == 0))
    exp_runs = (2 * n1 * n0) / (n1 + n0) + 1
    var_runs = (2 * n1 * n0 * (2 * n1 * n0 - n1 - n0)) / (((n1 + n0) ** 2) * (n1 + n0 - 1))
    z_runs = (runs - exp_runs) / math.sqrt(var_runs) if var_runs > 0 else 0.0
    p_runs = 2 * float(stats.norm.sf(abs(z_runs)))

    return {
        "autocorrelacao_soma_lag1": round(float(r_sum), 4),
        "p_valor_soma_lag1": round(float(p_sum), 6),
        "autocorrelacao_pares_lag1": round(float(r_even), 4),
        "p_valor_pares_lag1": round(float(p_even), 6),
        "runs_test_soma_vs_183": {
            "runs_observados": runs,
            "runs_esperados": round(exp_runs, 2),
            "z_score": round(z_runs, 3),
            "p_value": round(p_runs, 6),
        },
    }


def analyze_periods(contests: list[dict[str, Any]], block_size: int = 500) -> list[dict[str, Any]]:
    """Divide o histórico em blocos cronológicos para checar estabilidade estatística."""
    periods = []
    for start in range(0, len(contests), block_size):
        chunk = contests[start : start + block_size]
        if len(chunk) < 50:
            continue
        mat = _extract_matrix(chunk)
        counts = np.bincount(mat.ravel(), minlength=TOTAL_BALLS + 1)[1:]
        sums = [int(c["soma"]) for c in chunk]
        evens = [int(c["pares"]) for c in chunk]
        unif = _hypergeom_chi2_uniformity(counts, len(chunk))
        periods.append(
            {
                "inicio_concurso": int(chunk[0]["numero"]),
                "fim_concurso": int(chunk[-1]["numero"]),
                "inicio_data": chunk[0]["data_apuracao"],
                "fim_data": chunk[-1]["data_apuracao"],
                "n_concursos": len(chunk),
                "soma_media": round(float(np.mean(sums)), 2),
                "pares_medio": round(float(np.mean(evens)), 3),
                "chi2_ajustado_uniformidade": unif["adjusted_chi2"],
                "p_valor_uniformidade": unif["p_value"],
            }
        )
    return periods


def analyze_mega_da_virada(
    virada_contests: list[dict[str, Any]],
    regular_contests: list[dict[str, Any]],
) -> dict[str, Any]:
    """Análise isolada da Mega da Virada com comparação estatística vs concursos regulares."""
    n_v = len(virada_contests)
    n_r = len(regular_contests)
    if n_v == 0:
        return {"n_edicoes": 0, "warning": "Nenhuma edição da Mega da Virada encontrada."}

    mat_v = _extract_matrix(virada_contests)
    counts_v = np.bincount(mat_v.ravel(), minlength=TOTAL_BALLS + 1)[1:]

    # Dezenas mais recorrentes e nunca sorteadas
    ball_rows = [
        {"dezena": num, "frequencia": int(counts_v[num - 1])}
        for num in range(1, TOTAL_BALLS + 1)
    ]
    most_freq = sorted(ball_rows, key=lambda x: (-x["frequencia"], x["dezena"]))
    never_drawn = [r["dezena"] for r in ball_rows if r["frequencia"] == 0]

    # Expectativa teórica sob sorteio justo com apenas n_v edições:
    # P(dezena nunca sorteada) = (54/60)^n_v
    expected_never_drawn = TOTAL_BALLS * ((TOTAL_BALLS - DRAW_SIZE) / TOTAL_BALLS) ** n_v

    # Paridade, faixas, soma, sequências
    parity_v = analyze_parity(virada_contests)
    ranges_v = analyze_ranges(virada_contests)
    sums_v = analyze_sums(virada_contests)
    seq_v = analyze_sequences_and_gaps(virada_contests)
    rep_v = analyze_repetitions(virada_contests)

    # Duplas recorrentes na Virada (apenas descritivo; amostra minúscula!)
    pair_counter: Counter[tuple[int, int]] = Counter()
    triple_counter: Counter[tuple[int, int, int]] = Counter()
    for c in virada_contests:
        balls = (c["d1"], c["d2"], c["d3"], c["d4"], c["d5"], c["d6"])
        pair_counter.update(combinations(balls, 2))
        triple_counter.update(combinations(balls, 3))

    top_pairs = [
        {"dupla": list(p), "ocorrencias": cnt}
        for p, cnt in pair_counter.most_common(10)
        if cnt >= 2
    ]
    top_triples = [
        {"trinca": list(t), "ocorrencias": cnt}
        for t, cnt in triple_counter.most_common(10)
        if cnt >= 2
    ]

    # Comparação Virada vs Regular
    sums_v_arr = np.array([int(c["soma"]) for c in virada_contests], dtype=np.float64)
    sums_r_arr = np.array([int(c["soma"]) for c in regular_contests], dtype=np.float64)
    mw_sum = stats.mannwhitneyu(sums_v_arr, sums_r_arr, alternative="two-sided")

    evens_v_arr = np.array([int(c["pares"]) for c in virada_contests], dtype=np.float64)
    evens_r_arr = np.array([int(c["pares"]) for c in regular_contests], dtype=np.float64)
    mw_even = stats.mannwhitneyu(evens_v_arr, evens_r_arr, alternative="two-sided")

    # Teste exato de Fisher por dezena (Virada vs Regular) com FDR-BH
    counts_r = np.bincount(_extract_matrix(regular_contests).ravel(), minlength=TOTAL_BALLS + 1)[1:]
    fisher_pvals = []
    for i in range(TOTAL_BALLS):
        table = [
            [int(counts_v[i]), n_v - int(counts_v[i])],
            [int(counts_r[i]), n_r - int(counts_r[i])],
        ]
        _, pval = stats.fisher_exact(table, alternative="two-sided")
        fisher_pvals.append(float(pval))
    reject_fdr, qvals_fdr, _, _ = multipletests(fisher_pvals, alpha=0.05, method="fdr_bh")

    return {
        "n_edicoes": n_v,
        "small_sample_warning": (
            f"AMOSTRA PEQUENA (N = {n_v} edições). Com apenas {n_v} sorteios, a variabilidade "
            f"aleatória é enorme: espera-se teoricamente cerca de {expected_never_drawn:.1f} dezenas "
            f"nunca sorteadas por puro acaso. Nenhuma recorrência nessa amostra constitui vantagem "
            f"probabilística."
        ),
        "editions": [
            {
                "ano": c["virada_year"],
                "concurso": c["numero"],
                "data": c["data_apuracao"],
                "dezenas": [c["d1"], c["d2"], c["d3"], c["d4"], c["d5"], c["d6"]],
                "soma": c["soma"],
                "pares": c["pares"],
                "impares": c["impares"],
                "ganhadores_sena": c["ganhadores_sena"],
                "valor_arrecadado": c["valor_arrecadado"],
            }
            for c in virada_contests
        ],
        "expected_frequency_per_ball": round(n_v * DRAW_SIZE / TOTAL_BALLS, 2),
        "most_frequent_balls": most_freq[:15],
        "never_drawn_balls": never_drawn,
        "expected_never_drawn_theoretical": round(expected_never_drawn, 2),
        "parity": parity_v,
        "ranges": ranges_v,
        "sums": sums_v,
        "sequences": seq_v,
        "repetitions_between_editions": rep_v,
        "repeated_pairs_ge_2": top_pairs,
        "repeated_triples_ge_2": top_triples,
        "uniformity_test": _hypergeom_chi2_uniformity(counts_v, n_v),
        "comparison_vs_regular": {
            "soma_media_virada": round(float(np.mean(sums_v_arr)), 2),
            "soma_media_regular": round(float(np.mean(sums_r_arr)), 2),
            "soma_mannwhitney_u": round(float(mw_sum.statistic), 2),
            "soma_mannwhitney_p": round(float(mw_sum.pvalue), 6),
            "pares_medio_virada": round(float(np.mean(evens_v_arr)), 3),
            "pares_medio_regular": round(float(np.mean(evens_r_arr)), 3),
            "pares_mannwhitney_u": round(float(mw_even.statistic), 2),
            "pares_mannwhitney_p": round(float(mw_even.pvalue), 6),
            "dezenas_com_diferenca_fisher_bruto_05": int(sum(p < 0.05 for p in fisher_pvals)),
            "dezenas_com_diferenca_fisher_fdr_05": int(np.sum(reject_fdr)),
            "menor_q_valor_fdr_dezenas": round(float(np.min(qvals_fdr)), 4),
        },
    }


def run_full_statistical_analysis(
    all_contests: list[dict[str, Any]],
) -> dict[str, Any]:
    """Executa a bateria completa de análises estatísticas."""
    regular = [c for c in all_contests if not c["is_mega_da_virada"]]
    virada = [c for c in all_contests if c["is_mega_da_virada"]]

    return {
        "metadata": {
            "total_concursos": len(all_contests),
            "total_regulares": len(regular),
            "total_mega_da_virada": len(virada),
            "primeiro_concurso": int(all_contests[0]["numero"]),
            "ultimo_concurso": int(all_contests[-1]["numero"]),
            "primeira_data": all_contests[0]["data_apuracao"],
            "ultima_data": all_contests[-1]["data_apuracao"],
            "combinacoes_possiveis": total_combinations(),
            "probabilidade_aposta_simples": f"1 em {total_combinations():,}".replace(",", "."),
        },
        "frequencies": analyze_frequencies(all_contests),
        "delays": analyze_delays(all_contests),
        "parity": analyze_parity(all_contests),
        "ranges": analyze_ranges(all_contests),
        "sums": analyze_sums(all_contests),
        "sequences": analyze_sequences_and_gaps(all_contests),
        "pairs_and_triples": analyze_pairs_and_triples(all_contests),
        "repetitions": analyze_repetitions(all_contests),
        "positions": analyze_positions(all_contests),
        "temporal_independence": analyze_temporal_independence(all_contests),
        "periods": analyze_periods(all_contests),
        "mega_da_virada": analyze_mega_da_virada(virada, regular),
    }
