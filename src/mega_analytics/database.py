"""Camada de persistência SQLite (esquema preparado para migração futura para PostgreSQL)."""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from mega_analytics.config import DB_PATH
from mega_analytics.models import ContestRecord

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS contests (
    numero INTEGER PRIMARY KEY,
    data_apuracao TEXT NOT NULL,
    d1 INTEGER NOT NULL CHECK (d1 BETWEEN 1 AND 60),
    d2 INTEGER NOT NULL CHECK (d2 BETWEEN 1 AND 60),
    d3 INTEGER NOT NULL CHECK (d3 BETWEEN 1 AND 60),
    d4 INTEGER NOT NULL CHECK (d4 BETWEEN 1 AND 60),
    d5 INTEGER NOT NULL CHECK (d5 BETWEEN 1 AND 60),
    d6 INTEGER NOT NULL CHECK (d6 BETWEEN 1 AND 60),
    dezenas_ordem_sorteio TEXT NOT NULL,
    soma INTEGER NOT NULL,
    pares INTEGER NOT NULL,
    impares INTEGER NOT NULL,
    tipo_jogo TEXT NOT NULL,
    indicador_concurso_especial INTEGER NOT NULL DEFAULT 0,
    acumulado INTEGER NOT NULL DEFAULT 0,
    local_sorteio TEXT NOT NULL DEFAULT '',
    municipio_uf_sorteio TEXT NOT NULL DEFAULT '',
    numero_concurso_anterior INTEGER,
    numero_concurso_proximo INTEGER,
    numero_concurso_final_0_5 INTEGER,
    valor_arrecadado REAL NOT NULL DEFAULT 0.0,
    valor_acumulado_proximo REAL NOT NULL DEFAULT 0.0,
    valor_estimado_proximo REAL NOT NULL DEFAULT 0.0,
    valor_acumulado_especial REAL NOT NULL DEFAULT 0.0,
    ganhadores_sena INTEGER NOT NULL DEFAULT 0,
    premio_sena REAL NOT NULL DEFAULT 0.0,
    ganhadores_quina INTEGER NOT NULL DEFAULT 0,
    premio_quina REAL NOT NULL DEFAULT 0.0,
    ganhadores_quadra INTEGER NOT NULL DEFAULT 0,
    premio_quadra REAL NOT NULL DEFAULT 0.0,
    is_mega_da_virada INTEGER NOT NULL DEFAULT 0,
    virada_year INTEGER,
    virada_reason TEXT,
    source TEXT NOT NULL DEFAULT 'caixa_api',
    raw_payload TEXT NOT NULL,
    fetched_at TEXT NOT NULL,
    CHECK (d1 < d2 AND d2 < d3 AND d3 < d4 AND d4 < d5 AND d5 < d6)
);

CREATE INDEX IF NOT EXISTS idx_contests_data ON contests (data_apuracao);
CREATE INDEX IF NOT EXISTS idx_contests_virada ON contests (is_mega_da_virada, virada_year);

CREATE TABLE IF NOT EXISTS sync_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    source TEXT NOT NULL,
    latest_remote INTEGER,
    total_fetched INTEGER NOT NULL DEFAULT 0,
    total_errors INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS sync_errors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sync_run_id INTEGER NOT NULL,
    concurso INTEGER NOT NULL,
    error_message TEXT NOT NULL,
    occurred_at TEXT NOT NULL,
    FOREIGN KEY (sync_run_id) REFERENCES sync_runs (id)
);

CREATE TABLE IF NOT EXISTS validation_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    checked_at TEXT NOT NULL,
    total_contests INTEGER NOT NULL,
    missing_count INTEGER NOT NULL,
    anomaly_count INTEGER NOT NULL,
    virada_count INTEGER NOT NULL,
    report_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS analysis_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    kind TEXT NOT NULL,  -- 'monte_carlo' | 'game_generation' | 'comparison'
    is_simulated INTEGER NOT NULL DEFAULT 0,
    summary TEXT NOT NULL,
    params_json TEXT NOT NULL,
    result_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_analysis_history_kind ON analysis_history (kind, created_at DESC);
"""


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def resolve_runtime_db_path(db_path: Path = DB_PATH) -> Path:
    """Em ambientes serverless read-only (ex.: Vercel), copia o SQLite para /tmp."""
    if os.environ.get("VERCEL") == "1" and db_path.resolve() == DB_PATH.resolve():
        tmp_db = Path("/tmp/mega_analytics.db")
        if not tmp_db.exists() and db_path.exists():
            shutil.copy2(db_path, tmp_db)
        return tmp_db
    return db_path


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    runtime_path = resolve_runtime_db_path(db_path)
    runtime_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(runtime_path), timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    return conn


def init_db(db_path: Path = DB_PATH) -> None:
    with get_connection(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
        conn.commit()


def start_sync_run(conn: sqlite3.Connection, source: str, latest_remote: int | None) -> int:
    cur = conn.execute(
        """
        INSERT INTO sync_runs (started_at, source, latest_remote, status)
        VALUES (?, ?, ?, 'running')
        """,
        (utc_now_iso(), source, latest_remote),
    )
    conn.commit()
    return int(cur.lastrowid)


def finish_sync_run(
    conn: sqlite3.Connection,
    run_id: int,
    total_fetched: int,
    total_errors: int,
    status: str,
    notes: str = "",
) -> None:
    conn.execute(
        """
        UPDATE sync_runs
        SET finished_at = ?, total_fetched = ?, total_errors = ?, status = ?, notes = ?
        WHERE id = ?
        """,
        (utc_now_iso(), total_fetched, total_errors, status, notes, run_id),
    )
    conn.commit()


def log_sync_error(
    conn: sqlite3.Connection,
    run_id: int,
    concurso: int,
    error_message: str,
) -> None:
    conn.execute(
        """
        INSERT INTO sync_errors (sync_run_id, concurso, error_message, occurred_at)
        VALUES (?, ?, ?, ?)
        """,
        (run_id, concurso, error_message, utc_now_iso()),
    )


def upsert_contests(conn: sqlite3.Connection, records: Iterable[ContestRecord]) -> int:
    rows = []
    for rec in records:
        d1, d2, d3, d4, d5, d6 = rec.dezenas
        soma = sum(rec.dezenas)
        pares = sum(1 for n in rec.dezenas if n % 2 == 0)
        impares = 6 - pares
        fetched_at = rec.fetched_at.isoformat() if rec.fetched_at else utc_now_iso()
        rows.append(
            (
                rec.numero,
                rec.data_apuracao.isoformat(),
                d1, d2, d3, d4, d5, d6,
                json.dumps(rec.dezenas_ordem_sorteio),
                soma,
                pares,
                impares,
                rec.tipo_jogo,
                rec.indicador_concurso_especial,
                1 if rec.acumulado else 0,
                rec.local_sorteio,
                rec.municipio_uf_sorteio,
                rec.numero_concurso_anterior,
                rec.numero_concurso_proximo,
                rec.numero_concurso_final_0_5,
                rec.valor_arrecadado,
                rec.valor_acumulado_proximo,
                rec.valor_estimado_proximo,
                rec.valor_acumulado_especial,
                rec.ganhadores_sena,
                rec.premio_sena,
                rec.ganhadores_quina,
                rec.premio_quina,
                rec.ganhadores_quadra,
                rec.premio_quadra,
                1 if rec.is_mega_da_virada else 0,
                rec.virada_year,
                rec.virada_reason,
                rec.source,
                json.dumps(rec.raw_payload, ensure_ascii=False),
                fetched_at,
            )
        )
    if not rows:
        return 0
    conn.executemany(
        """
        INSERT INTO contests (
            numero, data_apuracao, d1, d2, d3, d4, d5, d6,
            dezenas_ordem_sorteio, soma, pares, impares,
            tipo_jogo, indicador_concurso_especial, acumulado,
            local_sorteio, municipio_uf_sorteio,
            numero_concurso_anterior, numero_concurso_proximo, numero_concurso_final_0_5,
            valor_arrecadado, valor_acumulado_proximo, valor_estimado_proximo,
            valor_acumulado_especial,
            ganhadores_sena, premio_sena, ganhadores_quina, premio_quina,
            ganhadores_quadra, premio_quadra,
            is_mega_da_virada, virada_year, virada_reason,
            source, raw_payload, fetched_at
        ) VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?,
            ?, ?, ?,
            ?, ?,
            ?, ?, ?,
            ?, ?, ?,
            ?,
            ?, ?, ?, ?,
            ?, ?,
            ?, ?, ?,
            ?, ?, ?
        )
        ON CONFLICT(numero) DO UPDATE SET
            data_apuracao = excluded.data_apuracao,
            d1 = excluded.d1, d2 = excluded.d2, d3 = excluded.d3,
            d4 = excluded.d4, d5 = excluded.d5, d6 = excluded.d6,
            dezenas_ordem_sorteio = excluded.dezenas_ordem_sorteio,
            soma = excluded.soma, pares = excluded.pares, impares = excluded.impares,
            tipo_jogo = excluded.tipo_jogo,
            indicador_concurso_especial = excluded.indicador_concurso_especial,
            acumulado = excluded.acumulado,
            local_sorteio = excluded.local_sorteio,
            municipio_uf_sorteio = excluded.municipio_uf_sorteio,
            numero_concurso_anterior = excluded.numero_concurso_anterior,
            numero_concurso_proximo = excluded.numero_concurso_proximo,
            numero_concurso_final_0_5 = excluded.numero_concurso_final_0_5,
            valor_arrecadado = excluded.valor_arrecadado,
            valor_acumulado_proximo = excluded.valor_acumulado_proximo,
            valor_estimado_proximo = excluded.valor_estimado_proximo,
            valor_acumulado_especial = excluded.valor_acumulado_especial,
            ganhadores_sena = excluded.ganhadores_sena,
            premio_sena = excluded.premio_sena,
            ganhadores_quina = excluded.ganhadores_quina,
            premio_quina = excluded.premio_quina,
            ganhadores_quadra = excluded.ganhadores_quadra,
            premio_quadra = excluded.premio_quadra,
            is_mega_da_virada = excluded.is_mega_da_virada,
            virada_year = excluded.virada_year,
            virada_reason = excluded.virada_reason,
            source = excluded.source,
            raw_payload = excluded.raw_payload,
            fetched_at = excluded.fetched_at
        """,
        rows,
    )
    conn.commit()
    return len(rows)


def update_virada_flags(
    conn: sqlite3.Connection,
    updates: Iterable[tuple[int, int | None, str | None, int]],
) -> None:
    """Atualiza (is_mega_da_virada, virada_year, virada_reason, numero)."""
    conn.executemany(
        """
        UPDATE contests
        SET is_mega_da_virada = ?, virada_year = ?, virada_reason = ?
        WHERE numero = ?
        """,
        updates,
    )
    conn.commit()


def get_existing_numbers(conn: sqlite3.Connection) -> set[int]:
    rows = conn.execute("SELECT numero FROM contests").fetchall()
    return {int(r["numero"]) for r in rows}


def fetch_all_contests(
    conn: sqlite3.Connection,
    only_virada: bool | None = None,
) -> list[dict]:
    """Retorna concursos ordenados por numero.
    only_virada=True -> somente Mega da Virada
    only_virada=False -> somente regulares
    only_virada=None -> todos
    """
    sql = "SELECT * FROM contests"
    params: tuple = ()
    if only_virada is True:
        sql += " WHERE is_mega_da_virada = 1"
    elif only_virada is False:
        sql += " WHERE is_mega_da_virada = 0"
    sql += " ORDER BY numero ASC"
    rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


def save_validation_log(
    conn: sqlite3.Connection,
    report: dict,
) -> None:
    conn.execute(
        """
        INSERT INTO validation_logs (checked_at, total_contests, missing_count, anomaly_count, virada_count, report_json)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            utc_now_iso(),
            report["total_contests"],
            len(report["missing_contests"]),
            len(report["anomalies"]),
            report["virada_summary"]["count"],
            json.dumps(report, ensure_ascii=False),
        ),
    )
    conn.commit()


def save_analysis_history(
    conn: sqlite3.Connection,
    kind: str,
    is_simulated: bool,
    summary: str,
    params: dict,
    result: dict,
) -> int:
    cur = conn.execute(
        """
        INSERT INTO analysis_history (created_at, kind, is_simulated, summary, params_json, result_json)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            utc_now_iso(),
            kind,
            1 if is_simulated else 0,
            summary,
            json.dumps(params, ensure_ascii=False),
            json.dumps(result, ensure_ascii=False),
        ),
    )
    conn.commit()
    return int(cur.lastrowid)


def list_analysis_history(
    conn: sqlite3.Connection,
    kind: str | None = None,
    limit: int = 50,
) -> list[dict]:
    if kind:
        rows = conn.execute(
            "SELECT id, created_at, kind, is_simulated, summary, params_json FROM analysis_history WHERE kind = ? ORDER BY id DESC LIMIT ?",
            (kind, limit),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT id, created_at, kind, is_simulated, summary, params_json FROM analysis_history ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    out = []
    for r in rows:
        out.append(
            {
                "id": int(r["id"]),
                "created_at": r["created_at"],
                "kind": r["kind"],
                "is_simulated": bool(r["is_simulated"]),
                "summary": r["summary"],
                "params": json.loads(r["params_json"]),
            }
        )
    return out


def list_sync_runs(conn: sqlite3.Connection, limit: int = 20) -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM sync_runs ORDER BY id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    return [dict(r) for r in rows]

