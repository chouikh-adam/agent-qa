"""Tests des selecteurs avec replis et avertissement d'interface modifiee."""
from __future__ import annotations

from pathlib import Path

import pytest

from agent import selecteurs
from agent.browser import Navigateur


def _page(tmp_path: Path, html: str) -> Path:
    chemin = tmp_path / "page.html"
    chemin.write_text(html, encoding="utf-8")
    return chemin


def test_repli_utilise_et_signale(tmp_path: Path) -> None:
    chemin = _page(
        tmp_path,
        "<html><body><textarea id='nouveau'></textarea></body></html>",
    )
    with Navigateur() as navigateur:
        navigateur.ouvrir(chemin.as_uri(), 10000)
        assert navigateur.page is not None
        resolu = selecteurs.resoudre(
            navigateur.page,
            ("id=ancien", "css=textarea"),
            1000,
        )
        assert resolu.rang == 1
        assert resolu.avertissement is not None
        assert resolu.avertissement["type"] == "interface_modifiee"
        selecteurs.remplir(
            navigateur.page,
            ("id=ancien", "css=textarea"),
            "bon",
            1000,
        )
        assert navigateur.page.locator("textarea").input_value() == "bon"


def test_tous_les_selecteurs_absents(tmp_path: Path) -> None:
    _page(tmp_path, "<html><body><p>autre page</p></body></html>")
    with Navigateur() as navigateur:
        assert navigateur.page is not None
        with pytest.raises(selecteurs.TousSelecteursAbsents):
            selecteurs.resoudre(
                navigateur.page,
                ("id=absent", "css=.absent"),
                1000,
            )


def test_selecteurs_role_texte_aria_et_nombre(tmp_path: Path) -> None:
    chemin = _page(
        tmp_path,
        "<html><body>"
        "<button aria-label='Valider'>Envoyer</button>"
        "<div data-testid='ligne'>a</div>"
        "<div data-testid='ligne'>b</div>"
        "</body></html>",
    )
    with Navigateur() as navigateur:
        navigateur.ouvrir(chemin.as_uri(), 10000)
        assert navigateur.page is not None
        page = navigateur.page
        resolu = selecteurs.resoudre(page, ("aria=Valider",), 1000)
        assert resolu.candidat == "aria=Valider"
        resolu = selecteurs.resoudre(page, ("role=button|Valider",), 1000)
        assert resolu.candidat == "role=button|Valider"
        resolu = selecteurs.resoudre(page, ("text=Envoyer",), 1000)
        assert resolu.candidat == "text=Envoyer"
        resolu = selecteurs.nombre(page, ("data-testid=ligne",), 1000)
        assert resolu.locator.count() == 2
