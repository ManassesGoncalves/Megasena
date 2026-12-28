"""Configurações centrais e constantes matemáticas do Mega Analytics."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
REPORTS_DIR = PROJECT_ROOT / "reports"
DB_PATH = DATA_DIR / "mega_analytics.db"

# Fonte oficial da Caixa Econômica Federal
CAIXA_API_BASE_URL = "https://servicebus2.caixa.gov.br/portaldeloterias/api/megasena"
CAIXA_HEADERS = {
    "Accept": "application/json",
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
}

# Parâmetros combinatórios da Mega-Sena
BALL_MIN = 1
BALL_MAX = 60
TOTAL_BALLS = 60
DRAW_SIZE = 6
TOTAL_COMBINATIONS = 50_063_860  # C(60, 6), validado em runtime por combinatorics.py

# Janelas móveis padrão
ROLLING_WINDOWS = (50, 100, 200, 500)

# Faixas numéricas (6 grupos de 10 dezenas)
DECADE_RANGES: list[tuple[str, int, int]] = [
    ("01-10", 1, 10),
    ("11-20", 11, 20),
    ("21-30", 21, 30),
    ("31-40", 31, 40),
    ("41-50", 41, 50),
    ("51-60", 51, 60),
]

# Ano de estreia da Mega da Virada
MEGA_DA_VIRADA_START_YEAR = 2009
