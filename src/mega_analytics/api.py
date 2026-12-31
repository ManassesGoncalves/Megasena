"""API REST FastAPI do Mega Analytics conectada aos cálculos reais e ao banco SQLite."""

from __future__ import annotations

import asyncio
import csv
import io
import json
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel, Field

from mega_analytics.advanced_stats import (
    compute_cooccurrence_matrix,
    compute_exploratory_clusters,
)
from mega_analytics.combinatorics import (
    exact_sum_distribution,
    total_combinations,
    total_combinations_factorial_ref,
)
from mega_analytics.config import DB_PATH
from mega_analytics.database import (
    fetch_all_contests,
    get_connection,
    init_db,
    list_analysis_history,
    list_sync_runs,
    save_analysis_history,
    save_validation_log,
)
from mega_analytics.generator import (
    GeneratorRequest,
    describe_combination,
    generate_games,
)
from mega_analytics.ingestion import sync_all_contests
from mega_analytics.pdf_export import build_pdf_report
from mega_analytics.simulation import run_monte_carlo_simulation
from mega_analytics.stats_engine import run_full_statistical_analysis
from mega_analytics.validator import validate_database


class MonteCarloRequest(BaseModel):
    n_draws: int = Field(default=50_000, ge=100, le=1_000_000)
    seed: int = Field(default=42, ge=0, le=2_147_483_647)


class CompareRequest(BaseModel):
    dezenas: list[int] = Field(min_length=6, max_length=6)


class AnalyticsState:
    """Cache em memória invalidado automaticamente após sincronização."""

    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path
        self.contests: list[dict[str, Any]] = []
        self.validation: dict[str, Any] = {}
        self.stats: dict[str, Any] = {}
        self.cooccurrence: dict[str, Any] = {}
        self.clusters: dict[str, Any] = {}
        self.sum_theoretical: dict[str, Any] = {}

    def reload(self) -> None:
        init_db(self.db_path)
        with get_connection(self.db_path) as conn:
            self.validation = validate_database(conn, apply_virada_classification=True)
            self.contests = fetch_all_contests(conn)
        if self.contests:
            self.stats = run_full_statistical_analysis(self.contests)
            self.cooccurrence = compute_cooccurrence_matrix(self.contests)
            self.clusters = compute_exploratory_clusters(self.contests)
            sum_dist = exact_sum_distribution()
            self.sum_theoretical = {
                "sums": list(sum_dist.keys()),
                "probabilities_pct": [round(100.0 * p, 5) for p in sum_dist.values()],
            }
        else:
            self.stats = {}
            self.cooccurrence = {}
            self.clusters = {}


def create_app(db_path: Path = DB_PATH) -> FastAPI:
    state = AnalyticsState(db_path=db_path)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        state.reload()
        yield

    app = FastAPI(
        title="Mega Analytics API",
        description="Motor estatístico, probabilístico e combinatório auditado da Mega-Sena e Mega da Virada.",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:4173",
            "http://127.0.0.1:4173",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    def _ensure_loaded() -> None:
        if not state.contests:
            raise HTTPException(
                status_code=503,
                detail="Base de dados vazia. Execute a sincronização com a API oficial da Caixa primeiro.",
            )

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "total_concursos": len(state.contests),
            "base_valida": state.validation.get("is_valid", False),
            "c_60_6_check": total_combinations() == total_combinations_factorial_ref() == 50_063_860,
        }

    @app.get("/api/overview")
    def overview() -> dict[str, Any]:
        _ensure_loaded()
        recent = [
            {
                "numero": int(c["numero"]),
                "data_apuracao": c["data_apuracao"],
                "dezenas": [c["d1"], c["d2"], c["d3"], c["d4"], c["d5"], c["d6"]],
                "soma": int(c["soma"]),
                "pares": int(c["pares"]),
                "impares": int(c["impares"]),
                "ganhadores_sena": int(c["ganhadores_sena"]),
                "premio_sena": float(c["premio_sena"]),
                "valor_arrecadado": float(c["valor_arrecadado"]),
                "acumulado": bool(c["acumulado"]),
                "is_mega_da_virada": bool(c["is_mega_da_virada"]),
                "virada_year": c["virada_year"],
            }
            for c in state.contests[-15:][::-1]
        ]
        with get_connection(state.db_path) as conn:
            syncs = list_sync_runs(conn, limit=5)

        return {
            "metadata": state.stats["metadata"],
            "validation": {
                "is_valid": state.validation["is_valid"],
                "missing_count": len(state.validation["missing_contests"]),
                "anomaly_count": len(state.validation["anomalies"]),
                "virada_count": state.validation["virada_summary"]["count"],
                "borderline_audit": state.validation["virada_summary"]["borderline_or_heuristic"],
            },
            "uniformity": state.stats["frequencies"]["uniformity_test"],
            "sum_summary": {
                "mean": state.stats["sums"]["mean"],
                "theoretical_mean": state.stats["sums"]["theoretical_mean"],
                "std": state.stats["sums"]["std"],
                "theoretical_std": state.stats["sums"]["theoretical_std"],
            },
            "latest_sync": syncs[0] if syncs else None,
            "recent_contests": recent,
            "disclaimer": (
                "Padrões históricos descrevem o passado e NÃO aumentam probabilidades futuras. "
                "Toda aposta simples mantém exatamente a chance de 1 em 50.063.860."
            ),
        }

    @app.get("/api/contests")
    def list_contests(
        page: int = Query(default=1, ge=1),
        page_size: int = Query(default=25, ge=5, le=200),
        scope: str = Query(default="all", pattern="^(all|regular|virada)$"),
        search: str | None = Query(default=None),
    ) -> dict[str, Any]:
        _ensure_loaded()
        items = state.contests
        if scope == "regular":
            items = [c for c in items if not c["is_mega_da_virada"]]
        elif scope == "virada":
            items = [c for c in items if c["is_mega_da_virada"]]
        if search:
            q = search.strip()
            items = [c for c in items if q in str(c["numero"]) or q in c["data_apuracao"]]

        total = len(items)
        rev = items[::-1]
        start = (page - 1) * page_size
        slice_items = rev[start : start + page_size]
        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "items": [
                {
                    "numero": int(c["numero"]),
                    "data_apuracao": c["data_apuracao"],
                    "dezenas": [c["d1"], c["d2"], c["d3"], c["d4"], c["d5"], c["d6"]],
                    "soma": int(c["soma"]),
                    "pares": int(c["pares"]),
                    "impares": int(c["impares"]),
                    "ganhadores_sena": int(c["ganhadores_sena"]),
                    "premio_sena": float(c["premio_sena"]),
                    "valor_arrecadado": float(c["valor_arrecadado"]),
                    "acumulado": bool(c["acumulado"]),
                    "is_mega_da_virada": bool(c["is_mega_da_virada"]),
                    "virada_year": c["virada_year"],
                }
                for c in slice_items
            ],
        }

    @app.get("/api/stats/full")
    def stats_full() -> dict[str, Any]:
        _ensure_loaded()
        return {
            **state.stats,
            "sum_theoretical_curve": state.sum_theoretical,
            "sum_observed_values": [int(c["soma"]) for c in state.contests],
        }

    @app.get("/api/stats/frequencies")
    def stats_frequencies() -> dict[str, Any]:
        _ensure_loaded()
        return state.stats["frequencies"]

    @app.get("/api/stats/delays")
    def stats_delays() -> dict[str, Any]:
        _ensure_loaded()
        return state.stats["delays"]

    @app.get("/api/stats/virada")
    def stats_virada() -> dict[str, Any]:
        _ensure_loaded()
        return state.stats["mega_da_virada"]

    @app.get("/api/stats/cooccurrence")
    def stats_cooccurrence() -> dict[str, Any]:
        _ensure_loaded()
        return state.cooccurrence

    @app.get("/api/stats/clusters")
    def stats_clusters() -> dict[str, Any]:
        _ensure_loaded()
        return state.clusters

    @app.get("/api/stats/pairs-triples")
    def stats_pairs_triples() -> dict[str, Any]:
        _ensure_loaded()
        return state.stats["pairs_and_triples"]

    @app.post("/api/simulation/monte-carlo")
    def run_simulation(req: MonteCarloRequest) -> dict[str, Any]:
        _ensure_loaded()
        res = run_monte_carlo_simulation(
            n_draws=req.n_draws,
            seed=req.seed,
            real_contests=state.contests,
        )
        with get_connection(state.db_path) as conn:
            history_id = save_analysis_history(
                conn,
                kind="monte_carlo",
                is_simulated=True,
                summary=f"Monte Carlo: {req.n_draws:,} sorteios simulados (seed={req.seed}) — soma média={res['sum_stats']['mean']}".replace(",", "."),
                params=req.model_dump(),
                result={"sum_stats": res["sum_stats"], "n_draws": res["n_draws"], "seed": res["seed"]},
            )
        res["history_id"] = history_id
        return res

    @app.post("/api/generator/games")
    def api_generate_games(req: GeneratorRequest) -> dict[str, Any]:
        _ensure_loaded()
        try:
            res = generate_games(req, historical_contests=state.contests)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        with get_connection(state.db_path) as conn:
            history_id = save_analysis_history(
                conn,
                kind="game_generation",
                is_simulated=False,
                summary=(
                    f"Geração ({'Aleatório' if req.mode == 'random' else 'Exploratório'}): "
                    f"{res['generated_quantity']} jogos | cobertura={res['coverage']['odds_sena']}"
                ),
                params=req.model_dump(),
                result={"games": [g["dezenas"] for g in res["games"]], "coverage": res["coverage"]},
            )
        res["history_id"] = history_id
        return res

    @app.post("/api/compare")
    def api_compare(req: CompareRequest) -> dict[str, Any]:
        _ensure_loaded()
        try:
            res = describe_combination(req.dezenas, all_contests=state.contests)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        dz_str = "-".join(f"{x:02d}" for x in res["dezenas"])
        hist = res["historico"]
        with get_connection(state.db_path) as conn:
            history_id = save_analysis_history(
                conn,
                kind="comparison",
                is_simulated=False,
                summary=f"Comparação [{dz_str}]: {hist['quinas']} quinas, {hist['quadras']} quadras, {hist['ternos']} ternos",
                params=req.model_dump(),
                result={"dezenas": res["dezenas"], "quinas": hist["quinas"], "quadras": hist["quadras"], "ternos": hist["ternos"]},
            )
        res["history_id"] = history_id
        return res

    @app.get("/api/history/analyses")
    def api_analysis_history(
        kind: str | None = Query(default=None),
        limit: int = Query(default=40, ge=1, le=200),
    ) -> dict[str, Any]:
        with get_connection(state.db_path) as conn:
            analyses = list_analysis_history(conn, kind=kind, limit=limit)
            syncs = list_sync_runs(conn, limit=20)
        return {"analyses": analyses, "sync_runs": syncs}

    @app.post("/api/sync")
    async def api_sync() -> dict[str, Any]:
        try:
            sync_res = await sync_all_contests(db_path=state.db_path, concurrency=6)
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Falha ao consultar API da Caixa: {exc}") from exc

        state.reload()
        with get_connection(state.db_path) as conn:
            save_validation_log(conn, state.validation)
        return {"sync": sync_res, "validation": {"is_valid": state.validation["is_valid"], "total_contests": len(state.contests)}}

    @app.get("/api/export/csv")
    def export_csv(dataset: str = Query(default="frequencies", pattern="^(frequencies|contests|virada)$")):
        _ensure_loaded()
        out = io.StringIO()
        writer = csv.writer(out, delimiter=";")

        if dataset == "frequencies":
            rows = state.stats["frequencies"]["all_balls"]
            headers = list(rows[0].keys())
            writer.writerow(headers)
            for r in rows:
                writer.writerow([r[h] for h in headers])
            filename = "mega_analytics_frequencias.csv"
        elif dataset == "virada":
            eds = state.stats["mega_da_virada"]["editions"]
            writer.writerow(["ano", "concurso", "data", "d1", "d2", "d3", "d4", "d5", "d6", "soma", "pares", "impares", "ganhadores_sena", "valor_arrecadado"])
            for e in eds:
                writer.writerow([e["ano"], e["concurso"], e["data"], *e["dezenas"], e["soma"], e["pares"], e["impares"], e["ganhadores_sena"], e["valor_arrecadado"]])
            filename = "mega_analytics_virada.csv"
        else:
            writer.writerow(["numero", "data_apuracao", "d1", "d2", "d3", "d4", "d5", "d6", "soma", "pares", "impares", "is_mega_da_virada", "virada_year", "ganhadores_sena", "valor_arrecadado"])
            for c in state.contests:
                writer.writerow([c["numero"], c["data_apuracao"], c["d1"], c["d2"], c["d3"], c["d4"], c["d5"], c["d6"], c["soma"], c["pares"], c["impares"], c["is_mega_da_virada"], c["virada_year"] or "", c["ganhadores_sena"], c["valor_arrecadado"]])
            filename = "mega_analytics_concursos.csv"

        content = ("\ufeff" + out.getvalue()).encode("utf-8")
        return Response(
            content=content,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    @app.get("/api/export/pdf")
    def export_pdf():
        _ensure_loaded()
        pdf_bytes = build_pdf_report(state.validation, state.stats)
        return StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="mega_analytics_relatorio.pdf"'},
        )

    return app


app = create_app()
