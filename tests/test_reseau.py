"""Tests reseau optionnels des cibles externes."""
from __future__ import annotations

import urllib.request
from pathlib import Path

import pytest

pytestmark = pytest.mark.reseau


@pytest.mark.parametrize(
    "url",
    [
        "https://www.saucedemo.com/",
        "https://the-internet.herokuapp.com/",
        "http://uitestingplayground.com/",
    ],
)
def test_cible_externe_repond(url: str) -> None:
    with urllib.request.urlopen(url, timeout=20) as reponse:
        assert reponse.status == 200


@pytest.mark.parametrize(
    "url",
    [
        "https://the-internet.herokuapp.com/",
        "http://uitestingplayground.com/",
    ],
)
def test_exploration_reelle_structuree(url: str, tmp_path: Path) -> None:
    from agent import explorateur

    resultat = explorateur.explorer(
        url,
        explorateur.OptionsExploration(
            profondeur=1,
            max_pages=3,
            timeout_ms=30000,
            delai_s=1,
            max_liens_par_page=3,
            delai_liens_s=1,
            captures_dir=tmp_path / "captures",
        ),
    )
    assert resultat.pages
    assert all(page.url.startswith(url.rstrip("/")) for page in resultat.pages)
    assert resultat.preuve.methode == "liste_blanche"
    assert (tmp_path / "captures").is_dir()
    assert list((tmp_path / "captures").glob("page-*.png"))
