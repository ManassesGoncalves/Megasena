"""Testes de persistência SQLite, idempotência e preservação do payload bruto."""

from mega_analytics.database import (
    fetch_all_contests,
    get_connection,
    init_db,
    upsert_contests,
)
from mega_analytics.models import ContestRecord


def test_upsert_idempotent_and_raw_preserved(tmp_path):
    db_file = tmp_path / "mega.db"
    init_db(db_file)

    payload = {
        "numero": 1,
        "dataApuracao": "11/03/1996",
        "listaDezenas": ["04", "05", "30", "33", "41", "52"],
        "dezenasSorteadasOrdemSorteio": ["41", "05", "04", "52", "30", "33"],
        "tipoJogo": "MEGA_SENA",
        "indicadorConcursoEspecial": 1,
        "acumulado": True,
        "valorArrecadado": 0.0,
        "listaRateioPremio": [
            {"faixa": 1, "descricaoFaixa": "6 acertos", "numeroDeGanhadores": 0, "valorPremio": 0.0},
            {"faixa": 2, "descricaoFaixa": "5 acertos", "numeroDeGanhadores": 17, "valorPremio": 39158.92},
            {"faixa": 3, "descricaoFaixa": "4 acertos", "numeroDeGanhadores": 2016, "valorPremio": 330.21},
        ],
    }
    rec = ContestRecord.from_caixa_json(payload)

    with get_connection(db_file) as conn:
        upsert_contests(conn, [rec])
        upsert_contests(conn, [rec])  # idempotente
        rows = fetch_all_contests(conn)

    assert len(rows) == 1
    row = rows[0]
    assert row["soma"] == 165
    assert row["pares"] == 3
    assert row["impares"] == 3
    assert row["ganhadores_quina"] == 17
    assert '"dataApuracao": "11/03/1996"' in row["raw_payload"]
