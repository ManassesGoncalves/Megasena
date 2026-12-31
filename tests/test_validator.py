"""Testes de validação de registros, anomalias e classificação da Mega da Virada."""

from datetime import date

import pytest
from pydantic import ValidationError

from mega_analytics.database import get_connection, init_db, upsert_contests
from mega_analytics.models import ContestRecord
from mega_analytics.validator import classify_mega_da_virada, validate_database


def _make_record(
    numero: int,
    d_iso: str,
    dezenas: list[int],
    indicador: int = 1,
    arrecadado: float = 30_000_000.0,
    acumulado: bool = True,
) -> ContestRecord:
    return ContestRecord(
        numero=numero,
        data_apuracao=date.fromisoformat(d_iso),
        dezenas=sorted(dezenas),
        dezenas_ordem_sorteio=list(reversed(dezenas)),
        indicador_concurso_especial=indicador,
        valor_arrecadado=arrecadado,
        acumulado=acumulado,
        raw_payload={"numero": numero},
    )


def test_contest_record_rejects_invalid_balls():
    with pytest.raises(ValidationError):
        _make_record(1, "1996-03-11", [1, 2, 3, 4, 5])  # menos de 6
    with pytest.raises(ValidationError):
        _make_record(1, "1996-03-11", [0, 2, 3, 4, 5, 6])  # fora do intervalo
    with pytest.raises(ValidationError):
        _make_record(1, "1996-03-11", [1, 2, 3, 4, 5, 61])  # fora do intervalo
    with pytest.raises(ValidationError):
        _make_record(1, "1996-03-11", [1, 2, 3, 4, 5, 5])  # duplicada


def test_contest_record_rejects_order_mismatch():
    with pytest.raises(ValidationError):
        ContestRecord(
            numero=10,
            data_apuracao=date(2020, 1, 1),
            dezenas=[1, 2, 3, 4, 5, 6],
            dezenas_ordem_sorteio=[1, 2, 3, 4, 5, 7],
        )


def test_classify_virada_handles_legacy_flag_and_jan01_delay():
    contests = [
        {"numero": 1138, "data_apuracao": "2009-12-22", "d1": 1, "d2": 2, "d3": 3, "d4": 4, "d5": 5, "d6": 6, "indicador_concurso_especial": 1, "acumulado": 1, "valor_arrecadado": 40_000_000.0, "ganhadores_sena": 0, "premio_sena": 0.0},
        {"numero": 1139, "data_apuracao": "2009-12-26", "d1": 2, "d2": 3, "d3": 4, "d4": 5, "d5": 6, "d6": 7, "indicador_concurso_especial": 1, "acumulado": 1, "valor_arrecadado": 50_000_000.0, "ganhadores_sena": 0, "premio_sena": 0.0},
        # Caso real: Mega da Virada 2009 veio com indicador=1 na API da Caixa!
        {"numero": 1140, "data_apuracao": "2009-12-31", "d1": 10, "d2": 27, "d3": 40, "d4": 46, "d5": 49, "d6": 58, "indicador_concurso_especial": 1, "acumulado": 0, "valor_arrecadado": 435_000_000.0, "ganhadores_sena": 2, "premio_sena": 72_000_000.0},
        # Caso real: Mega da Virada 2025 foi sorteada em 01/01/2026 com indicador=2!
        {"numero": 2955, "data_apuracao": "2026-01-01", "d1": 9, "d2": 13, "d3": 21, "d4": 32, "d5": 33, "d6": 59, "indicador_concurso_especial": 2, "acumulado": 0, "valor_arrecadado": 3_052_000_000.0, "ganhadores_sena": 6, "premio_sena": 181_000_000.0},
        # Caso real: concurso especial #3010 (24/05/2026) com indicador=2 NÃO é Mega da Virada!
        {"numero": 3010, "data_apuracao": "2026-05-24", "d1": 3, "d2": 30, "d3": 33, "d4": 35, "d5": 45, "d6": 47, "indicador_concurso_especial": 2, "acumulado": 0, "valor_arrecadado": 534_000_000.0, "ganhadores_sena": 2, "premio_sena": 168_000_000.0},
    ]
    _, summary = classify_mega_da_virada(contests)
    found = {(e["numero"], e["virada_year"]) for e in summary["editions"]}
    assert (1140, 2009) in found
    assert (2955, 2025) in found
    assert all(num != 3010 for num, _ in found)
    assert summary["count"] == 2
    assert any(
        b.get("note") == "concurso_especial_nao_virada_fora_de_31_12_ou_01_01" and b["numero"] == 3010
        for b in summary["borderline_or_heuristic"]
    )


def test_validate_database_detects_missing_contests_and_date_inversion(tmp_path):
    db_file = tmp_path / "test.db"
    init_db(db_file)
    with get_connection(db_file) as conn:
        upsert_contests(
            conn,
            [
                _make_record(1, "1996-03-11", [4, 5, 30, 33, 41, 52]),
                # Concurso 2 ausente!
                _make_record(3, "1996-03-10", [10, 11, 29, 30, 36, 47]),  # data invertida
            ],
        )
        rep = validate_database(conn)
    assert not rep["is_valid"]
    assert rep["missing_contests"] == [2]
    assert any(a["type"] == "date_inversion" for a in rep["anomalies"])
