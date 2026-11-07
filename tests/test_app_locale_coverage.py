"""Tests des contrats API/UI locaux avec des cibles et un faux navigateur."""
from __future__ import annotations

from pathlib import Path

import pytest
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from agent import app_locale
from tests.fixtures.serveur_fautif import ServeurFautif


class _Element:
    def __init__(self, texte: str = "", manquer: bool = False) -> None:
        self.texte = texte
        self.manquer = manquer

    @property
    def first(self) -> "_Element":
        return self

    def wait_for(self, state: str = "visible", timeout: int = 0) -> None:
        if self.manquer:
            raise PlaywrightTimeoutError("verdict absent")

    def fill(self, valeur: str, timeout: int = 0) -> None:
        return

    def click(self, timeout: int = 0) -> None:
        return

    def inner_text(self) -> str:
        return self.texte


class _Page:
    def __init__(self, verdict: str, manquer: bool = False, echouer: bool = False) -> None:
        self.verdict = verdict
        self.manquer = manquer
        self.echouer = echouer
        self.body = "Corps de page sans verdict"

    def goto(self, url: str, wait_until: str = "load", timeout: int = 0) -> None:
        if self.echouer:
            raise RuntimeError("navigation impossible")

    def get_by_text(self, texte: str, exact: bool = False) -> _Element:
        return _Element()

    def get_by_role(self, role: str, name: str) -> _Element:
        return _Element()

    def locator(self, selecteur: str) -> _Element:
        if selecteur == '[data-testid="stMetric"]':
            return _Element(self.verdict, self.manquer)
        return _Element()

    def inner_text(self, selecteur: str) -> str:
        return self.body


class _Navigateur:
    def __init__(self, page: _Page) -> None:
        self.page = page
        self.capture_effectuee = False

    def __enter__(self) -> "_Navigateur":
        return self

    def __exit__(self, *args: object) -> None:
        return

    def capture(self, chemin: Path) -> None:
        self.capture_effectuee = True
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_bytes(b"capture")


def _installer(monkeypatch: pytest.MonkeyPatch, page: _Page) -> _Navigateur:
    navigateur = _Navigateur(page)
    monkeypatch.setattr(app_locale, "Navigateur", lambda: navigateur)
    return navigateur


def test_poster_reel_et_erreur_http() -> None:
    with ServeurFautif("score_limite_haut") as serveur:
        statut, corps = app_locale._poster(serveur.url, "avis")
    assert statut == 200
    assert isinstance(corps, dict)
    with ServeurFautif("http_500_positive") as serveur:
        statut, corps = app_locale._poster(serveur.url, "avis")
    assert statut == 500
    assert isinstance(corps, str)


def test_evaluer_contrat_api_reel_et_invalide() -> None:
    avis = [{"review": "bon"}, {"review": "mauvais"}]
    with ServeurFautif("score_limite_haut") as serveur:
        resultat = app_locale.evaluer_contrat_api(serveur.url, avis)
    assert resultat.conforme
    assert resultat.details["valides"] == 2
    with ServeurFautif("json_invalide_positive") as serveur:
        resultat = app_locale.evaluer_contrat_api(serveur.url, avis)
    assert not resultat.conforme
    with ServeurFautif("http_500_positive") as serveur:
        resultat = app_locale.evaluer_contrat_api(serveur.url, avis)
    assert not resultat.conforme
    resultat = app_locale.evaluer_contrat_api("http://127.0.0.1:9", avis)
    assert not resultat.conforme


def test_contrat_ui_succes_et_capture(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    page = _Page("Avis positif\n80%")
    navigateur = _installer(monkeypatch, page)
    capture = tmp_path / "ui.png"
    resultat = app_locale.evaluer_contrat_ui(
        "http://ui.test", {"review": "bon"}, capture_path=capture
    )
    assert resultat.conforme
    assert resultat.details["label"] == "POSITIVE"
    assert navigateur.capture_effectuee
    assert capture.is_file()


def test_contrat_ui_verdict_invalide(monkeypatch: pytest.MonkeyPatch) -> None:
    _installer(monkeypatch, _Page("Avis positif\n40%"))
    resultat = app_locale.evaluer_contrat_ui("http://ui.test", {"review": "bon"})
    assert not resultat.conforme


def test_contrat_ui_verdict_absent(monkeypatch: pytest.MonkeyPatch) -> None:
    _installer(monkeypatch, _Page("", manquer=True))
    resultat = app_locale.evaluer_contrat_ui("http://ui.test", {"review": "bon"})
    assert not resultat.conforme
    assert resultat.details["verdict"] == "Corps de page sans verdict"


def test_contrat_ui_erreur_de_navigation(monkeypatch: pytest.MonkeyPatch) -> None:
    _installer(monkeypatch, _Page("", echouer=True))
    resultat = app_locale.evaluer_contrat_ui("http://ui.test", {"review": "bon"})
    assert resultat.conforme
    assert resultat.details["teste"] is False
    assert "RuntimeError" in resultat.details["erreur"]


def test_charger_avis_refuse_un_fichier_vide(tmp_path: Path) -> None:
    chemin = tmp_path / "vide.csv"
    chemin.write_text("review,label\n", encoding="utf-8")
    with pytest.raises(ValueError, match="aucun avis"):
        app_locale.charger_avis(chemin)


def test_erreur_contrat_cas_supplementaires() -> None:
    assert app_locale.erreur_contrat("POSITIVE", 0.8) is None
    assert app_locale.erreur_contrat("POSITIVE", True) is not None
    assert app_locale.erreur_contrat("POSITIVE", "0.8") is not None
    assert app_locale.erreur_contrat("POSITIVE", 1.1) is not None
    assert app_locale.erreur_contrat("INDETERMINE", 0.7) is not None
