"""Ponto de entrada CLI para sincronizar a base oficial, validar e gerar o relatório."""

import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from mega_analytics.report import run_pipeline  # noqa: E402


if __name__ == "__main__":
    import json

    result = run_pipeline(sync_remote=True)
    print("\n=== RESUMO FINAL ===")
    print(json.dumps(result["metadata"], ensure_ascii=False, indent=2))
    print(f"Base válida: {result['validation']['is_valid']}")
    print(f"Concursos ausentes: {len(result['validation']['missing_contests'])}")
    print(f"Anomalias: {len(result['validation']['anomalies'])}")
    print(f"Edições Mega da Virada: {result['validation']['virada_summary']['count']}")
