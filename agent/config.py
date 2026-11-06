"""Configuration de l'agent QA."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS_DIR = ROOT / "scenarios"
REPORTS_DIR = ROOT / "reports"
DOCS_CAPTURES_DIR = ROOT / "docs" / "captures"

DEFAULT_SENTIMENT_APP = (
    r"C:\Users\user\Desktop\dev_ia\Tp1\Tp1\sentiment-app (2)\sentiment-app"
)
SENTIMENT_APP_DIR = Path(os.environ.get("SENTIMENT_APP_DIR", DEFAULT_SENTIMENT_APP))

DEFAULT_API_URL = os.environ.get("SENTIMENT_API_URL", "http://127.0.0.1:8000")
DEFAULT_UI_URL = os.environ.get("SENTIMENT_UI_URL", "http://127.0.0.1:8501")

API_LATENCY_THRESHOLD_MS = 2000
UI_LATENCY_THRESHOLD_MS = 6000
NAVIGATION_TIMEOUT_MS = 30000
ACTION_TIMEOUT_MS = 5000
LOT_TIMEOUT_MS = 60000

SEUIL_DETECTION = 0.90
SEUIL_FAUX_POSITIFS = 0.10
SEUIL_DUREE_TOTALE_MS = 120000
