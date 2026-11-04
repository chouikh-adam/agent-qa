"""Fixtures partagees par les tests du projet agent-qa."""
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SENTIMENT_APP = (
    r"C:\Users\user\Desktop\dev_ia\Tp1\Tp1\sentiment-app (2)\sentiment-app"
)


@pytest.fixture(scope="session")
def root() -> Path:
    """Racine du depot agent-qa."""
    return ROOT


@pytest.fixture(scope="session")
def cadrage_path(root: Path) -> Path:
    """Chemin du document de cadrage unique."""
    return root / "docs" / "cadrage.md"


@pytest.fixture(scope="session")
def sentiment_app_dir() -> Path:
    """Application cible, surchargeable par SENTIMENT_APP_DIR."""
    return Path(os.environ.get("SENTIMENT_APP_DIR", DEFAULT_SENTIMENT_APP))
