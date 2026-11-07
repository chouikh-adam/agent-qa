"""Tests reels de la session Playwright minimale."""
from __future__ import annotations

from pathlib import Path

import pytest

from agent.browser import Navigateur


def test_methodes_du_navigateur_sur_une_page_locale(tmp_path: Path) -> None:
    page = tmp_path / "page.html"
    page.write_text(
        "<html><body><label>Avis client</label>"
        '<textarea id="avis"></textarea>'
        "<button>Analyser</button>"
        '<input id="fichier" type="file">'
        "</body></html>",
        encoding="utf-8",
    )
    fichier = tmp_path / "avis.txt"
    fichier.write_text("bon", encoding="utf-8")
    capture = tmp_path / "capture.png"
    with Navigateur() as navigateur:
        navigateur.ouvrir(page.as_uri(), 10000)
        navigateur.remplir("#avis", "bon", 10000)
        navigateur.cliquer("button", "Analyser", 10000)
        navigateur.attendre_texte("Avis client", 10000)
        navigateur.televerser("#fichier", fichier, 10000)
        assert "Avis client" in navigateur.contenu()
        assert "Avis client" in navigateur.texte()
        navigateur.capture(capture)
    assert capture.is_file()
    assert capture.stat().st_size > 0


def test_navigateur_non_ouvert_leve_une_erreur() -> None:
    navigateur = Navigateur()
    with pytest.raises(RuntimeError, match="navigateur non ouvert"):
        navigateur.ouvrir("about:blank", 1000)


def test_options_headless_slow_mo_et_https() -> None:
    navigateur = Navigateur(
        headless=False,
        slow_mo_ms=25,
        ignore_https_errors=True,
    )
    assert navigateur.headless is False
    assert navigateur.slow_mo_ms == 25
    assert navigateur.ignore_https_errors is True
