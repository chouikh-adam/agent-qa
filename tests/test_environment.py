"""Tests de l'environnement du TP1 : Python, venv, Playwright et cible."""
import os
import sys
from importlib.metadata import version
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MS_PLAYWRIGHT = Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright"
CHROMIUM_1234 = MS_PLAYWRIGHT / "chromium-1234"
CHROME = CHROMIUM_1234 / "chrome-win64" / "chrome.exe"


def test_python_312():
    assert sys.version_info[:2] == (3, 12), f"Python 3.12 attendu, obtenu {sys.version.split()[0]}"


def test_virtualenv_is_active():
    assert sys.prefix != getattr(sys, "base_prefix", sys.prefix), "environnement virtuel non actif"


def test_playwright_importable():
    from playwright.sync_api import sync_playwright

    installee = version("playwright")
    assert installee == "1.62.0", f"Playwright 1.62.0 attendu, obtenu {installee}"
    assert callable(sync_playwright)


def test_chromium_1234_is_installed():
    assert CHROMIUM_1234.is_dir(), f"dossier absent : {CHROMIUM_1234}"
    assert (CHROMIUM_1234 / "INSTALLATION_COMPLETE").is_file(), "installation Chromium incomplete"
    assert CHROME.is_file(), f"executable absent : {CHROME}"


def test_required_project_files_exist():
    requis = [
        ".gitignore",
        ".editorconfig",
        "README.md",
        "requirements.txt",
        "requirements-dev.txt",
        "pyproject.toml",
        "pytest.ini",
        "docs/cadrage.md",
    ]
    absents = [nom for nom in requis if not (ROOT / nom).is_file()]
    assert not absents, "fichiers absents : " + ", ".join(absents)


def test_sentiment_app_available(sentiment_app_dir: Path):
    if not sentiment_app_dir.is_dir():
        pytest.skip(f"application cible absente : {sentiment_app_dir}")
    requis = ["api/main.py", "ui/app.py", "models/sentiment.joblib"]
    absents = [nom for nom in requis if not (sentiment_app_dir / nom).is_file()]
    assert not absents, "fichiers cibles absents : " + ", ".join(absents)
