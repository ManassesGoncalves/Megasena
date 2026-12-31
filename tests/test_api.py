"""Testes de integração da API FastAPI usando o banco SQLite real (ou temporário)."""

from fastapi.testclient import TestClient

from mega_analytics.api import create_app
from mega_analytics.config import DB_PATH


def test_api_end_to_end_real_database():
    assert DB_PATH.exists(), "Banco real mega_analytics.db deve existir."
    app = create_app(DB_PATH)
    with TestClient(app) as client:
        r_health = client.get("/api/health")
        assert r_health.status_code == 200
        h = r_health.json()
        assert h["status"] == "ok"
        assert h["total_concursos"] >= 3099
        assert h["base_valida"] is True
        assert h["c_60_6_check"] is True

        r_ov = client.get("/api/overview")
        assert r_ov.status_code == 200
        assert r_ov.json()["validation"]["virada_count"] == 17

        r_vir = client.get("/api/stats/virada")
        assert r_vir.status_code == 200
        assert r_vir.json()["n_edicoes"] == 17

        r_cooc = client.get("/api/stats/cooccurrence")
        assert r_cooc.status_code == 200
        assert len(r_cooc.json()["counts"]) == 60

        r_cl = client.get("/api/stats/clusters")
        assert r_cl.status_code == 200
        assert len(r_cl.json()["clusters"]) == 4

        r_mc = client.post("/api/simulation/monte-carlo", json={"n_draws": 1000, "seed": 42})
        assert r_mc.status_code == 200
        assert r_mc.json()["is_simulated"] is True

        r_gen = client.post(
            "/api/generator/games",
            json={"mode": "exploratory", "quantity": 5, "seed": 11, "allowed_evens": [3], "sum_min": 150, "sum_max": 220},
        )
        assert r_gen.status_code == 200
        assert len(r_gen.json()["games"]) == 5

        r_cmp = client.post("/api/compare", json={"dezenas": [4, 5, 30, 33, 41, 52]})
        assert r_cmp.status_code == 200
        assert r_cmp.json()["historico"]["ja_saiu_sena"] is True

        r_csv = client.get("/api/export/csv?dataset=virada")
        assert r_csv.status_code == 200
        assert "1140" in r_csv.text

        r_pdf = client.get("/api/export/pdf")
        assert r_pdf.status_code == 200
        assert r_pdf.content.startswith(b"%PDF")
