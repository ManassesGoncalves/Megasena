"""Gerador de combinações (Modos Aleatório e Exploratório) e comparador histórico."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
from pydantic import BaseModel, Field, field_validator

from mega_analytics.combinatorics import (
    coverage_probability_sena,
    decade_profile_distribution,
    exact_consecutive_pairs_distribution,
    exact_sum_distribution,
    parity_distribution,
    total_combinations,
)
from mega_analytics.config import BALL_MAX, BALL_MIN, DECADE_RANGES, DRAW_SIZE, TOTAL_BALLS


class GeneratorRequest(BaseModel):
    mode: str = Field(default="random", pattern="^(random|exploratory)$")
    quantity: int = Field(default=5, ge=1, le=500)
    seed: int | None = None
    allowed_evens: list[int] | None = None
    sum_min: int = Field(default=21, ge=21, le=345)
    sum_max: int = Field(default=345, ge=21, le=345)
    max_consecutive_pairs: int = Field(default=5, ge=0, le=5)
    max_per_decade: int = Field(default=6, ge=1, le=6)
    include_numbers: list[int] = Field(default_factory=list)
    exclude_numbers: list[int] = Field(default_factory=list)
    avoid_historical_exact: bool = False
    max_attempts: int = Field(default=200_000, ge=1_000, le=1_000_000)

    @field_validator("include_numbers", "exclude_numbers")
    @classmethod
    def _validate_nums(cls, v: list[int]) -> list[int]:
        uniq = sorted(set(int(x) for x in v))
        if any(not (BALL_MIN <= x <= BALL_MAX) for x in uniq):
            raise ValueError("As dezenas devem estar entre 01 e 60.")
        return uniq

    @field_validator("allowed_evens")
    @classmethod
    def _validate_evens(cls, v: list[int] | None) -> list[int] | None:
        if v is None:
            return None
        uniq = sorted(set(int(x) for x in v))
        if not uniq or any(x < 0 or x > DRAW_SIZE for x in uniq):
            raise ValueError("allowed_evens deve conter valores entre 0 e 6.")
        return uniq


def describe_combination(
    balls: list[int],
    all_contests: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    nums = sorted(int(x) for x in balls)
    if len(nums) != DRAW_SIZE or len(set(nums)) != DRAW_SIZE:
        raise ValueError("Forneça exatamente 6 dezenas distintas.")
    if any(not (BALL_MIN <= x <= BALL_MAX) for x in nums):
        raise ValueError("Todas as dezenas devem estar entre 01 e 60.")

    soma = sum(nums)
    pares = sum(1 for x in nums if x % 2 == 0)
    impares = DRAW_SIZE - pares
    consec_pairs = sum(1 for i in range(1, DRAW_SIZE) if nums[i] == nums[i - 1] + 1)
    band_counts = [sum(1 for x in nums if lo <= x <= hi) for _, lo, hi in DECADE_RANGES]
    profile = tuple(sorted(band_counts, reverse=True))

    sum_dist = exact_sum_distribution()
    sum_cdf_pct = round(100.0 * sum(p for s, p in sum_dist.items() if s <= soma), 2)
    parity_prob_pct = round(100.0 * parity_distribution()[pares], 4)
    profile_prob_pct = round(100.0 * decade_profile_distribution().get(profile, 0.0), 4)
    consec_prob_pct = round(100.0 * exact_consecutive_pairs_distribution().get(consec_pairs, 0.0), 4)

    result: dict[str, Any] = {
        "dezenas": nums,
        "soma": soma,
        "soma_percentil_teorico": sum_cdf_pct,
        "pares": pares,
        "impares": impares,
        "paridade_prob_teorica_pct": parity_prob_pct,
        "pares_consecutivos": consec_pairs,
        "consecutivos_prob_teorica_pct": consec_prob_pct,
        "distribuicao_faixas": {
            label: band_counts[idx] for idx, (label, _, _) in enumerate(DECADE_RANGES)
        },
        "perfil_faixas": "-".join(str(x) for x in profile),
        "perfil_prob_teorica_pct": profile_prob_pct,
        "probabilidade_individual": f"1 em {total_combinations():,}".replace(",", "."),
    }

    if all_contests is not None:
        target = set(nums)
        counts_all = {0: 0, 1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0}
        counts_vir = {0: 0, 1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0}
        best_matches: list[dict[str, Any]] = []
        virada_matches: list[dict[str, Any]] = []

        for c in all_contests:
            draw = [c["d1"], c["d2"], c["d3"], c["d4"], c["d5"], c["d6"]]
            hits = len(target.intersection(draw))
            counts_all[hits] += 1
            if c.get("is_mega_da_virada"):
                counts_vir[hits] += 1
                if hits >= 3:
                    virada_matches.append(
                        {
                            "ano": c.get("virada_year"),
                            "concurso": int(c["numero"]),
                            "data": c["data_apuracao"],
                            "dezenas": draw,
                            "acertos": hits,
                            "comuns": sorted(target.intersection(draw)),
                        }
                    )
            if hits >= 4:
                best_matches.append(
                    {
                        "concurso": int(c["numero"]),
                        "data": c["data_apuracao"],
                        "dezenas": draw,
                        "acertos": hits,
                        "comuns": sorted(target.intersection(draw)),
                        "is_mega_da_virada": bool(c.get("is_mega_da_virada")),
                    }
                )

        best_matches.sort(key=lambda x: (-x["acertos"], -x["concurso"]))
        virada_matches.sort(key=lambda x: (-x["acertos"], -x["concurso"]))

        result["historico"] = {
            "total_concursos_comparados": len(all_contests),
            "contagem_acertos": {str(k): v for k, v in counts_all.items()},
            "ja_saiu_sena": counts_all[6] > 0,
            "quinas": counts_all[5],
            "quadras": counts_all[4],
            "ternos": counts_all[3],
            "melhores_ocorrencias": best_matches[:25],
            "mega_da_virada": {
                "total_edicoes": sum(counts_vir.values()),
                "contagem_acertos": {str(k): v for k, v in counts_vir.items()},
                "melhores_ocorrencias": virada_matches[:17],
            },
        }
    return result


def generate_games(
    req: GeneratorRequest,
    historical_contests: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Gera combinações no Modo A (aleatório) ou Modo B (exploratório com filtros)."""
    overlap_in_ex = set(req.include_numbers) & set(req.exclude_numbers)
    if overlap_in_ex:
        raise ValueError(f"Dezenas simultaneamente incluídas e excluídas: {sorted(overlap_in_ex)}")
    if len(req.include_numbers) > DRAW_SIZE:
        raise ValueError("Você pode fixar no máximo 6 dezenas.")
    if req.sum_min > req.sum_max:
        raise ValueError("sum_min não pode ser maior que sum_max.")

    pool = [n for n in range(BALL_MIN, BALL_MAX + 1) if n not in set(req.exclude_numbers)]
    if len(pool) < DRAW_SIZE:
        raise ValueError("Pool insuficiente após exclusões (mínimo 6 dezenas).")

    needed_from_pool = DRAW_SIZE - len(req.include_numbers)
    remaining_pool = np.array([n for n in pool if n not in set(req.include_numbers)], dtype=np.int32)
    if len(remaining_pool) < needed_from_pool:
        raise ValueError("Pool restante insuficiente para completar 6 dezenas.")

    rng = np.random.default_rng(req.seed)
    historical_set: set[tuple[int, ...]] = set()
    if req.avoid_historical_exact and historical_contests:
        historical_set = {
            (int(c["d1"]), int(c["d2"]), int(c["d3"]), int(c["d4"]), int(c["d5"]), int(c["d6"]))
            for c in historical_contests
        }

    allowed_evens_set = set(req.allowed_evens) if req.allowed_evens is not None else set(range(DRAW_SIZE + 1))

    generated: list[tuple[int, ...]] = []
    seen: set[tuple[int, ...]] = set()
    attempts = 0
    fixed = list(req.include_numbers)

    while len(generated) < req.quantity and attempts < req.max_attempts:
        attempts += 1
        if needed_from_pool > 0:
            picked = rng.choice(remaining_pool, size=needed_from_pool, replace=False)
            combo = tuple(sorted(fixed + [int(x) for x in picked]))
        else:
            combo = tuple(sorted(fixed))

        if combo in seen:
            continue
        if req.avoid_historical_exact and combo in historical_set:
            continue

        if req.mode == "exploratory":
            s = sum(combo)
            if not (req.sum_min <= s <= req.sum_max):
                continue
            evens = sum(1 for x in combo if x % 2 == 0)
            if evens not in allowed_evens_set:
                continue
            consec = sum(1 for i in range(1, DRAW_SIZE) if combo[i] == combo[i - 1] + 1)
            if consec > req.max_consecutive_pairs:
                continue
            if req.max_per_decade < DRAW_SIZE:
                if any(sum(1 for x in combo if lo <= x <= hi) > req.max_per_decade for _, lo, hi in DECADE_RANGES):
                    continue

        seen.add(combo)
        generated.append(combo)

    games_out = [describe_combination(list(cb), all_contests=None) for cb in generated]
    n_gen = len(generated)
    prob_sena = coverage_probability_sena(n_gen)
    # Limite superior simples (união) para Quina e Quadra (independentes é ~aproximado)
    prob_quina_single = (math.comb(6, 5) * math.comb(54, 1)) / total_combinations()
    prob_quadra_single = (math.comb(6, 4) * math.comb(54, 2)) / total_combinations()

    return {
        "mode": req.mode,
        "seed": req.seed,
        "requested_quantity": req.quantity,
        "generated_quantity": n_gen,
        "attempts": attempts,
        "reached_limit": n_gen < req.quantity,
        "warning": (
            "AVISO ESTATÍSTICO: Filtros exploratórios NÃO aumentam a probabilidade individual "
            "de nenhuma combinação ser sorteada. Cada aposta simples mantém exatamente a chance "
            "de 1 em 50.063.860."
        ),
        "coverage": {
            "apostas_distintas": n_gen,
            "prob_sena_exata": prob_sena,
            "prob_sena_pct": f"{prob_sena * 100:.8f}%",
            "odds_sena": f"1 em {int(round(total_combinations() / n_gen)):,}".replace(",", ".") if n_gen > 0 else "N/A",
            "prob_quina_limite_superior": min(1.0, n_gen * prob_quina_single),
            "prob_quadra_limite_superior": min(1.0, n_gen * prob_quadra_single),
            "nota_cobertura": (
                "Sena é exata porque combinações distintas são mutuamente exclusivas. "
                "Quina e Quadra exibem o limite superior pela desigualdade de Boole (soma linear)."
            ),
        },
        "games": games_out,
    }
