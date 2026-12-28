"""Validação de integridade histórica e classificação auditada da Mega da Virada."""

from __future__ import annotations

import json
import sqlite3
import statistics
from collections import defaultdict
from datetime import date
from typing import Any

from mega_analytics.config import BALL_MAX, BALL_MIN, DRAW_SIZE, MEGA_DA_VIRADA_START_YEAR
from mega_analytics.database import fetch_all_contests, update_virada_flags


def classify_mega_da_virada(contests: list[dict[str, Any]]) -> tuple[list[tuple[int, int | None, str | None, int]], dict[str, Any]]:
    """Classifica edições da Mega da Virada usando múltiplos critérios independentes.

    Por que múltiplos critérios?
    Na API oficial da Caixa:
    - Edições recentes (ex.: 2955, sorteada em 01/01/2026) trazem indicadorConcursoEspecial == 2.
    - Edições antigas (ex.: 1140, 31/12/2009) trazem indicadorConcursoEspecial == 1.
    - Sorteios podem atrasar para 01/01 do ano seguinte (ex.: 2955).

    Critérios combinados:
    1. flag_especial: indicador_concurso_especial == 2
    2. data_virada: data_apuracao em 31/12 (ano >= 2009) ou 01/01 (ano >= 2010)
    3. arrecadacao_anomala: valor_arrecadado >= 4x mediana dos 5 concursos anteriores
       (quando disponível e mediana > 0)
    4. premio_nao_acumulado: acumulado == 0 (a Mega da Virada não acumula)
    """
    updates: list[tuple[int, int | None, str | None, int]] = []
    virada_entries: list[dict[str, Any]] = []
    borderline: list[dict[str, Any]] = []

    for idx, c in enumerate(contests):
        num = int(c["numero"])
        d = date.fromisoformat(c["data_apuracao"])
        indicador = int(c["indicador_concurso_especial"])
        acumulado = bool(c["acumulado"])
        arrec = float(c["valor_arrecadado"] or 0.0)

        prev_revs = [
            float(contests[j]["valor_arrecadado"] or 0.0)
            for j in range(max(0, idx - 6), idx)
            if float(contests[j]["valor_arrecadado"] or 0.0) > 0
        ]
        rev_ratio = (arrec / statistics.median(prev_revs)) if (arrec > 0 and prev_revs) else None

        is_flag = indicador == 2
        is_dec31 = d.month == 12 and d.day == 31 and d.year >= MEGA_DA_VIRADA_START_YEAR
        is_jan01 = d.month == 1 and d.day == 1 and d.year >= MEGA_DA_VIRADA_START_YEAR + 1
        is_date_window = is_dec31 or is_jan01
        is_rev_spike = rev_ratio is not None and rev_ratio >= 4.0

        # Determina o ano-edição (01/01/YYYY pertence à Virada de YYYY-1)
        candidate_year = d.year - 1 if is_jan01 else d.year

        # Decisão principal:
        # - Flag oficial == 2 é definitiva
        # - Ou data de virada (31/12 >= 2009 ou 01/01 >= 2010) corroborada por pico de arrecadação
        #   OU (sem arrecadação registrada) por data exata 31/12 e não-acumulação.
        # - Casos de data de virada sem corroboração são sinalizados em `borderline`.
        reasons: list[str] = []
        if is_flag:
            reasons.append("indicador_concurso_especial=2")
        if is_dec31:
            reasons.append("data_31_12")
        if is_jan01:
            reasons.append("data_01_01_edicao_anterior")
        if is_rev_spike:
            reasons.append(f"pico_arrecadacao={rev_ratio:.1f}x")
        if not acumulado and is_date_window:
            reasons.append("nao_acumulado")

        is_virada = False
        virada_year: int | None = None
        if is_date_window and (is_flag or is_rev_spike or (arrec == 0 and not acumulado)):
            is_virada = True
            virada_year = candidate_year
        elif is_flag and not is_date_window:
            # Concurso especial fora da janela de Ano-Novo (ex.: concurso #3010 em 24/05/2026)
            # NÃO é Mega da Virada — registra separadamente para transparência total.
            borderline.append(
                {
                    "numero": num,
                    "data_apuracao": c["data_apuracao"],
                    "indicador": indicador,
                    "acumulado": acumulado,
                    "valor_arrecadado": arrec,
                    "rev_ratio": round(rev_ratio, 2) if rev_ratio is not None else None,
                    "note": "concurso_especial_nao_virada_fora_de_31_12_ou_01_01",
                    "reasons": ["indicador_concurso_especial=2", "fora_janela_virada"],
                }
            )
        elif is_date_window:
            borderline.append(
                {
                    "numero": num,
                    "data_apuracao": c["data_apuracao"],
                    "indicador": indicador,
                    "acumulado": acumulado,
                    "valor_arrecadado": arrec,
                    "rev_ratio": round(rev_ratio, 2) if rev_ratio is not None else None,
                    "reasons": reasons,
                }
            )

        if is_virada and not is_flag:
            # Transparência: registra quando não veio com flag=2 da API
            borderline.append(
                {
                    "numero": num,
                    "data_apuracao": c["data_apuracao"],
                    "indicador": indicador,
                    "acumulado": acumulado,
                    "valor_arrecadado": arrec,
                    "rev_ratio": round(rev_ratio, 2) if rev_ratio is not None else None,
                    "note": "classificada_sem_flag_2_via_data_e_arrecadacao",
                    "reasons": reasons,
                }
            )

        reason_str = ",".join(reasons) if is_virada else None
        updates.append((1 if is_virada else 0, virada_year, reason_str, num))
        if is_virada:
            virada_entries.append(
                {
                    "numero": num,
                    "virada_year": virada_year,
                    "data_apuracao": c["data_apuracao"],
                    "dezenas": [c["d1"], c["d2"], c["d3"], c["d4"], c["d5"], c["d6"]],
                    "indicador_concurso_especial": indicador,
                    "valor_arrecadado": arrec,
                    "rev_ratio": round(rev_ratio, 2) if rev_ratio is not None else None,
                    "ganhadores_sena": int(c["ganhadores_sena"]),
                    "premio_sena": float(c["premio_sena"]),
                    "reason": reason_str,
                }
            )

    by_year: dict[int, list[int]] = defaultdict(list)
    for item in virada_entries:
        by_year[int(item["virada_year"])].append(int(item["numero"]))

    duplicate_years = {y: nums for y, nums in by_year.items() if len(nums) > 1}
    if virada_entries:
        min_year = min(by_year.keys())
        max_year = max(by_year.keys())
        missing_years = [y for y in range(min_year, max_year + 1) if y not in by_year]
    else:
        missing_years = []

    summary = {
        "count": len(virada_entries),
        "editions": virada_entries,
        "missing_years": missing_years,
        "duplicate_years": duplicate_years,
        "borderline_or_heuristic": borderline,
    }
    return updates, summary


def validate_database(
    conn: sqlite3.Connection,
    apply_virada_classification: bool = True,
) -> dict[str, Any]:
    """Executa auditoria completa de integridade do banco histórico."""
    contests = fetch_all_contests(conn)
    if not contests:
        return {
            "total_contests": 0,
            "missing_contests": [],
            "anomalies": [{"type": "empty_db", "message": "Banco de dados vazio."}],
            "virada_summary": {
                "count": 0,
                "editions": [],
                "missing_years": [],
                "duplicate_years": {},
                "borderline_or_heuristic": [],
            },
            "is_valid": False,
        }

    numbers = [int(c["numero"]) for c in contests]
    min_num, max_num = numbers[0], numbers[-1]
    present = set(numbers)
    missing = sorted(set(range(1, max_num + 1)) - present)

    anomalies: list[dict[str, Any]] = []
    seen_nums: set[int] = set()
    prev_date: date | None = None
    prev_num: int | None = None
    missing_revenue_count = 0

    for c in contests:
        num = int(c["numero"])
        if num in seen_nums:
            anomalies.append({"concurso": num, "type": "duplicate", "message": "Concurso duplicado."})
        seen_nums.add(num)

        balls = [int(c[f"d{i}"]) for i in range(1, 7)]
        if len(balls) != DRAW_SIZE or len(set(balls)) != DRAW_SIZE:
            anomalies.append({"concurso": num, "type": "invalid_draw", "message": f"Dezenas inválidas: {balls}"})
        if any(not (BALL_MIN <= b <= BALL_MAX) for b in balls):
            anomalies.append({"concurso": num, "type": "out_of_range", "message": f"Fora de 01-60: {balls}"})
        if balls != sorted(balls):
            anomalies.append({"concurso": num, "type": "unsorted", "message": f"Dezenas não ordenadas: {balls}"})

        if int(c["soma"]) != sum(balls):
            anomalies.append({"concurso": num, "type": "sum_mismatch", "message": "Soma armazenada diverge."})
        expected_evens = sum(1 for b in balls if b % 2 == 0)
        if int(c["pares"]) != expected_evens or int(c["impares"]) != (DRAW_SIZE - expected_evens):
            anomalies.append({"concurso": num, "type": "parity_mismatch", "message": "Paridade armazenada diverge."})

        ordem = json.loads(c["dezenas_ordem_sorteio"])
        if sorted(ordem) != balls:
            anomalies.append(
                {
                    "concurso": num,
                    "type": "order_mismatch",
                    "message": f"ordem={ordem} diverge de dezenas={balls}",
                }
            )

        if c["tipo_jogo"] != "MEGA_SENA":
            anomalies.append({"concurso": num, "type": "tipo_jogo", "message": f"tipo_jogo={c['tipo_jogo']}"})

        d = date.fromisoformat(c["data_apuracao"])
        if prev_date is not None and d < prev_date:
            anomalies.append(
                {
                    "concurso": num,
                    "type": "date_inversion",
                    "message": f"Data {d} anterior ao concurso {prev_num} ({prev_date}).",
                }
            )
        prev_date = d
        prev_num = num

        if float(c["valor_arrecadado"] or 0.0) == 0.0:
            missing_revenue_count += 1

    # Checa contagem de duplicidade de datas (pode acontecer raramente, apenas sinaliza como info)
    date_groups: dict[str, list[int]] = defaultdict(list)
    for c in contests:
        date_groups[c["data_apuracao"]].append(int(c["numero"]))
    same_date_contests = {dt: nums for dt, nums in date_groups.items() if len(nums) > 1}

    updates, virada_summary = classify_mega_da_virada(contests)
    if apply_virada_classification:
        update_virada_flags(conn, updates)

    if virada_summary["missing_years"]:
        anomalies.append(
            {
                "type": "virada_missing_years",
                "message": f"Anos sem Mega da Virada identificada: {virada_summary['missing_years']}",
            }
        )
    if virada_summary["duplicate_years"]:
        anomalies.append(
            {
                "type": "virada_duplicate_years",
                "message": f"Anos com mais de uma Mega da Virada: {virada_summary['duplicate_years']}",
            }
        )

    is_valid = (len(missing) == 0) and (len(anomalies) == 0)
    return {
        "total_contests": len(contests),
        "first_contest": min_num,
        "last_contest": max_num,
        "first_date": contests[0]["data_apuracao"],
        "last_date": contests[-1]["data_apuracao"],
        "missing_contests": missing,
        "anomalies": anomalies,
        "same_date_contests": same_date_contests,
        "contests_with_zero_revenue": missing_revenue_count,
        "virada_summary": virada_summary,
        "is_valid": is_valid,
    }
