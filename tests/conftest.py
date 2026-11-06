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


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Saute les tests reseau quand TP2_RESEAU n'est pas explicitement demande."""
    if os.environ.get("TP2_RESEAU") == "1":
        return
    saut = pytest.mark.skip(reason="test reseau desactive ; definir TP2_RESEAU=1")
    for item in items:
        if "reseau" in item.keywords:
            item.add_marker(saut)
