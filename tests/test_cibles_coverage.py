"""Tests unitaires des scenarios de cibles externes avec un faux navigateur."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from agent import cibles


class _Reponse:
    def __init__(self, statut: int) -> None:
        self.status = statut


class _Request:
    def __init__(self, statut: int) -> None:
        self.statut = statut

    def get(self, url: str, timeout: int = 0) -> _Reponse:
        return _Reponse(self.statut)


class _Dialogue:
    def __init__(self, message: str) -> None:
        self.message = message

    def accept(self) -> None:
        return


class _Locator:
    def __init__(self, page: "_Page", selecteur: str) -> None:
        self.page = page
        self.selecteur = selecteur

    @property
    def first(self) -> "_Locator":
        return self

    def wait_for(self, state: str = "visible", timeout: int = 0) -> None:
        return

    def fill(self, valeur: str, timeout: int = 0) -> None:
        self.page.valeurs[self.selecteur] = valeur

    def click(self, timeout: int = 0) -> None:
        return

    def select_option(self, valeur: str) -> None:
        return

    def count(self) -> int:
        return self.page.compteurs.get(self.selecteur, 1)

    def inner_text(self) -> str:
        return self.page.textes.get(self.selecteur, "")

    def all_inner_texts(self) -> list[str]:
        return self.page.listes.get(self.selecteur, [])

    def evaluate_all(self, script: str) -> list[dict[str, Any]]:
        if "img" in self.selecteur:
            return self.page.images
        return []

    def get_attribute(self, nom: str) -> str:
        return self.page.attributs.get(self.selecteur, "")

    def input_value(self) -> str:
        return "Incorrige"


class _Page:
    def __init__(self) -> None:
        self.url = "https://exemple.test/inventory-item.html?id=1"
        self.images: list[dict[str, Any]] = [{"src": "sl-404", "nw": 0}]
        self.textes = {
            '[data-test="shopping-cart-badge"]': "0",
            '[data-test="inventory-item-name"]': "Autre produit",
            '[data-test="subtotal-label"]': "$1.00",
        }
        self.listes = {
            '[data-test="inventory-item-name"]': ["A", "B", "C", "D", "E"],
            '[data-test="inventory-item-price"]': ["$1.00"],
        }
        self.compteurs = {
            '[data-test="shopping-cart-badge"]': 1,
            '[data-test="remove-sauce-labs-bike-light"]': 0,
            '[data-test="inventory-item-desc"]': 0,
            ".inventory_item_name.align_right": 2,
            ".btn_inventory_misaligned": 1,
        }
        self.attributs = {"[data-test=\"checkout\"]": "btn_visual_failure"}
        self.valeurs: dict[str, str] = {}
        self.dialogues = ["Sorting is broken"]
        self.erreurs = ["Failed to add item to the cart."]
        self.statut = 503
        self.corps = "Rien"
        self.titre = "Titre"
        self.request = _Request(503)

    def goto(self, url: str, wait_until: str = "load", timeout: int = 0) -> _Reponse:
        return _Reponse(self.statut)

    def fill(self, selecteur: str, valeur: str, timeout: int = 0) -> None:
        self.valeurs[selecteur] = valeur

    def click(self, selecteur: str, timeout: int = 0) -> None:
        return

    def wait_for_url(self, url: str, timeout: int = 0) -> None:
        return

    def wait_for_timeout(self, ms: int) -> None:
        return

    def locator(self, selecteur: str) -> _Locator:
        return _Locator(self, selecteur)

    def input_value(self, selecteur: str) -> str:
        return "Incorrige"

    def inner_text(self, selecteur: str) -> str:
        return self.corps

    def title(self) -> str:
        return self.titre

    def on(self, evenement: str, callback: Any) -> None:
        if evenement == "dialog":
            for message in self.dialogues:
                callback(_Dialogue(message))
        if evenement == "pageerror":
            for message in self.erreurs:
                callback(RuntimeError(message))


class _Navigateur:
    def __init__(self, page: _Page | None) -> None:
        self.page = page

    def __enter__(self) -> "_Navigateur":
        return self

    def __exit__(self, *args: object) -> None:
        return


def _installer_faux(monkeypatch: pytest.MonkeyPatch, badge: str, retirer: int) -> None:
    page = _Page()
    page.textes['[data-test="shopping-cart-badge"]'] = badge
    page.compteurs['[data-test="shopping-cart-badge"]'] = 1 if badge else 0
    page.compteurs['[data-test="remove-sauce-labs-bike-light"]'] = retirer
    monkeypatch.setattr(cibles, "Navigateur", lambda: _Navigateur(page))
    valeurs = iter(range(0, 2_000_000, 25000))
    monkeypatch.setattr(cibles.time, "perf_counter", lambda: next(valeurs))


def test_tous_les_groupes_et_controles_sont_executes(monkeypatch: pytest.MonkeyPatch, root: Path) -> None:
    _installer_faux(monkeypatch, badge="0", retirer=0)
    defauts, controles = cibles.executer_cibles_reelles(
        root / "data" / "verite_terrain.json"
    )
    assert len(defauts) == 17
    assert len(controles) == 3
    assert all(resultat.details.get("teste") for resultat in defauts)
    assert all(resultat.details.get("teste") for resultat in controles)
    assert all(not resultat.conforme for resultat in controles)


def test_branche_panier_avec_badge_un(monkeypatch: pytest.MonkeyPatch, root: Path) -> None:
    _installer_faux(monkeypatch, badge="1", retirer=1)
    defauts, _ = cibles.executer_cibles_reelles(root / "data" / "verite_terrain.json")
    d04 = next(resultat for resultat in defauts if resultat.scenario_id == "D04")
    assert not d04.conforme


def test_une_panne_dans_un_groupe_marque_les_defauts_indisponibles(
    monkeypatch: pytest.MonkeyPatch, root: Path
) -> None:
    _installer_faux(monkeypatch, badge="0", retirer=0)

    def echouer(defauts: list[dict[str, Any]]) -> list[Any]:
        raise RuntimeError("panne de groupe")

    groupes = tuple(
        (identifiants, echouer) if identifiants == ["D01", "D02", "D03", "D04", "D06"]
        else (identifiants, fonction)
        for identifiants, fonction in cibles.GROUPES
    )
    controles = tuple(
        (identifiant, echouer) if identifiant == "C01" else (identifiant, fonction)
        for identifiant, fonction in cibles.CONTROLES
    )
    monkeypatch.setattr(cibles, "GROUPES", groupes)
    monkeypatch.setattr(cibles, "CONTROLES", controles)
    defauts, controles = cibles.executer_cibles_reelles(
        root / "data" / "verite_terrain.json"
    )
    indisponibles = [resultat for resultat in defauts if not resultat.details["teste"]]
    assert {resultat.scenario_id for resultat in indisponibles} == {
        "D01",
        "D02",
        "D03",
        "D04",
        "D06",
    }
    assert controles[0].details["teste"] is False
    assert "panne de groupe" in controles[0].details.get("erreur", "")


def test_page_absente_leve_une_erreur() -> None:
    with pytest.raises(RuntimeError, match="navigateur non ouvert"):
        cibles._page(_Navigateur(None))  # type: ignore[arg-type]


def test_verite_terrain_invalide(tmp_path: Path) -> None:
    chemin = tmp_path / "verite.json"
    chemin.write_text('{"defauts": []}', encoding="utf-8")
    with pytest.raises(ValueError, match="verite terrain invalide"):
        cibles.charger_verite(chemin)


