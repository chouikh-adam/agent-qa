"""Configuration de l'agent QA."""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _dossier_scenarios() -> Path:
    surcharge = os.environ.get("AGENT_QA_SCENARIOS_DIR")
    if surcharge:
        return Path(surcharge)
    candidats = [ROOT / "scenarios", Path.cwd() / "scenarios", Path(sys.prefix) / "scenarios"]
    for candidat in candidats:
        if candidat.is_dir():
            return candidat
    return ROOT / "scenarios"


def _premier_dossier(nom: str, variable: str) -> Path:
    surcharge = os.environ.get(variable)
    if surcharge:
        return Path(surcharge)
    candidats = [ROOT / nom, Path.cwd() / nom, Path(sys.prefix) / nom]
    for candidat in candidats:
        if candidat.is_dir():
            return candidat
    return ROOT / nom


SCENARIOS_DIR = _dossier_scenarios()
CIBLES_DIR = _premier_dossier("cibles", "AGENT_QA_CIBLES_DIR")
SCHEMAS_DIR = _premier_dossier("schemas", "AGENT_QA_SCHEMAS_DIR")
REPORTS_DIR = Path(
    os.environ.get("AGENT_QA_REPORTS_DIR", str(Path.cwd() / "reports"))
)
DOCS_CAPTURES_DIR = ROOT / "docs" / "captures"

DEFAULT_SENTIMENT_APP = (
    r"C:\Users\user\Desktop\dev_ia\Tp1\Tp1\sentiment-app (2)\sentiment-app"
)
SENTIMENT_APP_DIR = Path(os.environ.get("SENTIMENT_APP_DIR", DEFAULT_SENTIMENT_APP))

DEFAULT_API_URL = os.environ.get("AGENT_QA_API_URL", "http://127.0.0.1:8000")
DEFAULT_UI_URL = os.environ.get("AGENT_QA_UI_URL", "http://127.0.0.1:8501")

API_LATENCY_THRESHOLD_MS = 2000
UI_LATENCY_THRESHOLD_MS = 6000
NAVIGATION_TIMEOUT_MS = 30000
ACTION_TIMEOUT_MS = 5000
LOT_TIMEOUT_MS = 60000


def _env_bool(nom: str, defaut: bool) -> bool:
    valeur = os.environ.get(nom)
    if valeur is None:
        return defaut
    return valeur.strip().lower() in {"1", "true", "oui", "yes", "on"}


def _env_int(nom: str, defaut: int) -> int:
    try:
        return int(os.environ.get(nom, str(defaut)))
    except ValueError:
        return defaut


def _env_float(nom: str, defaut: float) -> float:
    try:
        return float(os.environ.get(nom, str(defaut)))
    except ValueError:
        return defaut


RELATIVE_LATENCY_ENABLED = _env_bool("AGENT_QA_RELATIVE_LATENCY", False)
RELATIVE_LATENCY_FACTOR = _env_float("AGENT_QA_RELATIVE_LATENCY_FACTOR", 3.0)
REFERENCE_API_LATENCY_MS = _env_int("AGENT_QA_REFERENCE_API_LATENCY_MS", 0)
REFERENCE_UI_LATENCY_MS = _env_int("AGENT_QA_REFERENCE_UI_LATENCY_MS", 0)
HEADLESS = _env_bool("AGENT_QA_HEADLESS", True)
SLOW_MO_MS = _env_int("AGENT_QA_SLOW_MO_MS", 0)

SEUIL_DETECTION = 0.90
SEUIL_FAUX_POSITIFS = 0.10
SEUIL_DUREE_TOTALE_MS = 120000
