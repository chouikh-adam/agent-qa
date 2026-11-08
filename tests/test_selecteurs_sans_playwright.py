"""Tests unitaires des selecteurs avec un faux Playwright."""
from __future__ import annotations

from typing import Any

import pytest

from agent import selecteurs


class FakeLocator:
    def __init__(self, page: FakePage, cle: str, echec: bool = False) -> None:
        self.page = page
        self.cle = cle
        self.echec = echec
        self.texte = "contenu du selecteur"

    @property
    def first(self) -> FakeLocator:
        return self

    def wait_for(self, state: str, timeout: int) -> None:
        self.page.appels.append(("wait_for", self.cle, state, timeout))
        if self.echec:
            raise RuntimeError(f"absent: {self.cle}")

    def fill(self, valeur: str, timeout: int) -> None:
        self.page.appels.append(("fill", self.cle, valeur, timeout))

    def click(self, timeout: int) -> None:
        self.page.appels.append(("click", self.cle, timeout))

    def select_option(self, valeur: str, timeout: int) -> None:
        self.page.appels.append(("select_option", self.cle, valeur, timeout))

    def set_input_files(self, chemin: str, timeout: int) -> None:
        self.page.appels.append(("set_input_files", self.cle, chemin, timeout))

    def inner_text(self, timeout: int) -> str:
        self.page.appels.append(("inner_text", self.cle, timeout))
        return self.texte


class FakePage:
    def __init__(self) -> None:
        self.appels: list[tuple[Any, ...]] = []
        self.echecs: set[str] = set()

    def _locator(self, cle: str) -> FakeLocator:
        self.appels.append(("locator", cle))
        return FakeLocator(self, cle, cle in self.echecs)

    def locator(self, selecteur: str) -> FakeLocator:
        return self._locator(selecteur)

    def get_by_role(self, role: str, name: str | None = None) -> FakeLocator:
        cle = role if name is None else f"{role}|{name}"
        self.appels.append(("get_by_role", role, name))
        return FakeLocator(self, cle, cle in self.echecs)

    def get_by_text(self, texte: str, exact: bool = False) -> FakeLocator:
        self.appels.append(("get_by_text", texte, exact))
        return FakeLocator(self, f"text={texte}", texte in self.echecs)


def test_locator_prend_en_charge_tous_les_prefixes() -> None:
    page = FakePage()

    assert selecteurs._locator(page, "css=.carte").cle == ".carte"
    assert page.appels[-1] == ("locator", ".carte")
    selecteurs._locator(page, 'id=champ "special"')
    assert page.appels[-1] == ("locator", '[id="champ \\"special\\""]')
    selecteurs._locator(page, "data-testid=prix")
    assert page.appels[-1] == ("locator", '[data-testid="prix"]')
    selecteurs._locator(page, "aria=Panier")
    assert page.appels[-1] == ("locator", '[aria-label="Panier"]')
    assert selecteurs._locator(page, "role=button").cle == "button"
    assert selecteurs._locator(page, "role=button|Valider").cle == "button|Valider"
    assert selecteurs._locator(page, "role=link|Retour").cle == "link|Retour"
    assert selecteurs._locator(page, "text=Bonjour").cle == "text=Bonjour"
    assert selecteurs._locator(page, "button.principal").cle == "button.principal"


def test_resoudre_principal_repli_et_absence_totale() -> None:
    page = FakePage()
    resolu = selecteurs.resoudre(page, ("css=.present",), 1000)
    assert resolu.candidat == "css=.present"
    assert resolu.rang == 0
    assert resolu.avertissement is None
    assert resolu.fallback_utilise is False

    page = FakePage()
    page.echecs.add(".absent")
    resolu = selecteurs.resoudre(page, ("css=.absent", "css=.repli"), 1000)
    assert resolu.candidat == "css=.repli"
    assert resolu.rang == 1
    assert resolu.fallback_utilise is True
    assert resolu.avertissement is not None
    assert resolu.avertissement["selecteur_utilise"] == "css=.repli"
    assert resolu.avertissement["rang"] == "2"

    with pytest.raises(selecteurs.TousSelecteursAbsents):
        selecteurs.resoudre(page, (), 1000)

    page = FakePage()
    page.echecs.update({".a", ".b"})
    with pytest.raises(selecteurs.TousSelecteursAbsents):
        selecteurs.resoudre(page, ("css=.a", "css=.b"), 1000)


def test_actions_remplir_cliquer_choisir_televerser_nombre_texte() -> None:
    page = FakePage()

    resultat = selecteurs.remplir(page, ("css=#nom",), "Alice", 1000)
    assert resultat.candidat == "css=#nom"
    assert ("fill", "#nom", "Alice", 1000) in page.appels

    resultat = selecteurs.cliquer(page, ("role=button|Valider",), 2000)
    assert resultat.candidat == "role=button|Valider"
    assert ("click", "button|Valider", 2000) in page.appels

    resultat = selecteurs.choisir(page, ("css=#note",), "5", 3000)
    assert resultat.candidat == "css=#note"
    assert ("select_option", "#note", "5", 3000) in page.appels

    resultat = selecteurs.televerser(page, ("css=#fichier",), "avis.txt", 4000)
    assert resultat.candidat == "css=#fichier"
    assert ("set_input_files", "#fichier", "avis.txt", 4000) in page.appels

    resultat = selecteurs.nombre(page, ("css=.prix",), 5000)
    assert resultat.candidat == "css=.prix"
    assert ("wait_for", ".prix", "attached", 2000) in page.appels

    contenu, resultat = selecteurs.texte(page, ("css=.message",), 6000)
    assert contenu == "contenu du selecteur"
    assert resultat.candidat == "css=.message"
    assert ("wait_for", ".message", "visible", 2000) in page.appels
    assert ("inner_text", ".message", 6000) in page.appels


def test_timeout_par_candidat_est_borne() -> None:
    page = FakePage()

    selecteurs.resoudre(page, ("css=.a", "css=.b", "css=.c"), 100)
    assert ("wait_for", ".a", "visible", 500) in page.appels

    selecteurs.resoudre(page, ("css=.a",), 9000)
    assert ("wait_for", ".a", "visible", 2000) in page.appels
