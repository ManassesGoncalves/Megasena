"""Cliente assíncrono para importação auditada da API oficial das Loterias Caixa."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import random
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import httpx

from mega_analytics.config import CAIXA_API_BASE_URL, CAIXA_HEADERS, DB_PATH, RAW_DIR
from mega_analytics.database import (
    finish_sync_run,
    get_connection,
    get_existing_numbers,
    init_db,
    log_sync_error,
    start_sync_run,
    upsert_contests,
)
from mega_analytics.models import ContestRecord

logger = logging.getLogger(__name__)


async def _get_json_with_retry(
    client: httpx.AsyncClient,
    url: str,
    max_retries: int = 5,
    base_delay: float = 0.6,
) -> dict:
    last_exc: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            resp = await client.get(url)
            if resp.status_code == 200:
                return resp.json()
            if resp.status_code in (429, 500, 502, 503, 504):
                last_exc = RuntimeError(f"HTTP {resp.status_code} para {url}")
            else:
                # 404 ou outros 4xx permanentes não devem ficar insistindo indefinidamente
                raise RuntimeError(f"HTTP {resp.status_code} permanente para {url}")
        except (httpx.TimeoutException, httpx.TransportError, json.JSONDecodeError) as exc:
            last_exc = exc

        if attempt < max_retries:
            wait = base_delay * (2 ** (attempt - 1)) + random.uniform(0.0, 0.35)
            await asyncio.sleep(wait)

    assert last_exc is not None
    raise last_exc


async def fetch_latest_contest(client: httpx.AsyncClient) -> ContestRecord:
    payload = await _get_json_with_retry(client, CAIXA_API_BASE_URL)
    return ContestRecord.from_caixa_json(payload, fetched_at=datetime.now(timezone.utc))


async def sync_all_contests(
    db_path: Path = DB_PATH,
    concurrency: int = 8,
    batch_size: int = 50,
    max_retries: int = 5,
    force_refresh: bool = False,
    start_concurso: int = 1,
    end_concurso: int | None = None,
    export_raw_jsonl: bool = True,
    progress_cb: Callable[[int, int, int], None] | None = None,
) -> dict:
    """Sincroniza todos os concursos da Mega-Sena a partir da API oficial da Caixa.

    - Incremental e retomável: ignora concursos já armazenados (salvo force_refresh=True).
    - Nunca inventa resultados ausentes: registra falhas em sync_errors.
    - Preserva o payload JSON original recebido.
    """
    init_db(db_path)
    timeout = httpx.Timeout(20.0, connect=10.0)
    limits = httpx.Limits(max_connections=concurrency * 2, max_keepalive_connections=concurrency)

    async with httpx.AsyncClient(
        headers=CAIXA_HEADERS,
        timeout=timeout,
        limits=limits,
        follow_redirects=True,
    ) as client:
        latest_record = await fetch_latest_contest(client)
        latest_num = latest_record.numero
        target_end = min(end_concurso, latest_num) if end_concurso is not None else latest_num

        with get_connection(db_path) as conn:
            run_id = start_sync_run(conn, source="caixa_api", latest_remote=latest_num)
            existing = set() if force_refresh else get_existing_numbers(conn)
            # Sempre atualiza o concurso mais recente
            upsert_contests(conn, [latest_record])
            existing.add(latest_num)

            to_fetch = [n for n in range(start_concurso, target_end + 1) if n not in existing]
            total_to_fetch = len(to_fetch)

            if total_to_fetch == 0:
                finish_sync_run(
                    conn,
                    run_id=run_id,
                    total_fetched=1,
                    total_errors=0,
                    status="completed",
                    notes="Base já atualizada até o concurso mais recente.",
                )
                return {
                    "run_id": run_id,
                    "latest_remote": latest_num,
                    "latest_date": latest_record.data_apuracao.isoformat(),
                    "requested": 0,
                    "fetched": 1,
                    "errors": 0,
                    "failed_contests": [],
                }

            sem = asyncio.Semaphore(concurrency)
            buffer: list[ContestRecord] = []
            fetched_count = 0
            failed_contests: list[tuple[int, str]] = []
            lock = asyncio.Lock()

            async def worker(concurso_num: int) -> None:
                nonlocal fetched_count
                async with sem:
                    url = f"{CAIXA_API_BASE_URL}/{concurso_num}"
                    try:
                        payload = await _get_json_with_retry(
                            client, url, max_retries=max_retries
                        )
                        rec = ContestRecord.from_caixa_json(
                            payload, fetched_at=datetime.now(timezone.utc)
                        )
                        if rec.numero != concurso_num:
                            raise ValueError(
                                f"API retornou concurso {rec.numero} ao solicitar {concurso_num}."
                            )
                    except Exception as exc:
                        async with lock:
                            failed_contests.append((concurso_num, str(exc)))
                            log_sync_error(conn, run_id, concurso_num, str(exc))
                        return

                    async with lock:
                        buffer.append(rec)
                        fetched_count += 1
                        if len(buffer) >= batch_size:
                            upsert_contests(conn, buffer)
                            buffer.clear()
                        if progress_cb and (fetched_count % 100 == 0 or fetched_count == total_to_fetch):
                            progress_cb(fetched_count, total_to_fetch, len(failed_contests))

            await asyncio.gather(*(worker(n) for n in to_fetch))

            if buffer:
                upsert_contests(conn, buffer)
                buffer.clear()
            conn.commit()

            status = "completed" if not failed_contests else "completed_with_errors"
            notes = (
                f"Sincronizados {fetched_count}/{total_to_fetch} concursos faltantes "
                f"(mais o concurso {latest_num})."
            )
            finish_sync_run(
                conn,
                run_id=run_id,
                total_fetched=fetched_count,
                total_errors=len(failed_contests),
                status=status,
                notes=notes,
            )

            if export_raw_jsonl and os.environ.get("VERCEL") != "1":
                RAW_DIR.mkdir(parents=True, exist_ok=True)
                raw_path = RAW_DIR / "caixa_contests_raw.jsonl"
                rows = conn.execute(
                    "SELECT raw_payload FROM contests ORDER BY numero ASC"
                ).fetchall()
                with raw_path.open("w", encoding="utf-8") as fp:
                    for row in rows:
                        fp.write(row["raw_payload"])
                        fp.write("\n")

            return {
                "run_id": run_id,
                "latest_remote": latest_num,
                "latest_date": latest_record.data_apuracao.isoformat(),
                "requested": total_to_fetch,
                "fetched": fetched_count,
                "errors": len(failed_contests),
                "failed_contests": [num for num, _ in sorted(failed_contests)],
            }
