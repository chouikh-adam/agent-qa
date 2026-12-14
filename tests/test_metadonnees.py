"""Tests des metadonnees de run : versions, statuts HTTP et version de cible."""
from __future__ import annotations

import re
from pathlib import Path

import agent
from agent import environnement
from scripts.evaluer_agent import version_cible


class FausseReponse:
    status = 200

    def __init__(self, corps: bytes) -> None:
        self.corps = corps

    def read(self, _taille: int) -> bytes:
        return self.corps

    def __enter__(self) -> "FausseReponse":
        return self

    def __exit__(self, *_: object) -> bool:
        return False


def test_sonder_lit_le_statut_et_le_json(monkeypatch) -> None:
    monkeypatch.setattr(
        environnement.urllib.request,
        "urlopen",
        lambda *_args, **_kwargs: FausseReponse(b'{"version": "demo"}'),
    )
    resultat = environnement.sonder("http://127.0.0.1:8000/health")
    assert resultat["statut_http"] == 200
    assert resultat["json"] == {"version": "demo"}
    assert resultat["url"].endswith("/health")


def test_sonder_signale_une_erreur_reseau(monkeypatch) -> None:
    def refuser(*_args: object, **_kwargs: object) -> None:
        raise OSError("connexion refusee")

    monkeypatch.setattr(environnement.urllib.request, "urlopen", refuser)
    resultat = environnement.sonder("http://127.0.0.1:1/health")
    assert resultat["statut_http"] == 0
    assert "connexion refusee" in resultat["erreur"]


def test_version_cible_accepte_plusieurs_cles() -> None:
    assert version_cible({"json": {"version": "1.2.3"}}) == "1.2.3"
    assert version_cible({"json": {"model_version": "v4"}}) == "v4"
    assert version_cible({"json": {"model": "demo"}}) == "demo"
    assert version_cible({"json": {"autre": "valeur"}}) is None
    assert version_cible({"json": None}) is None


def test_versions_contient_python_et_playwright() -> None:
    versions = environnement.versions_navigateur()
    assert versions["python"]
    assert "playwright" in versions
    assert "chromium" in versions


def test_cache_ignore_par_git(root: Path) -> None:
    assert "data/cache/" in (root / ".gitignore").read_text(encoding="utf-8")


def test_version_pyproject_alignee_sur_le_paquet(root: Path) -> None:
    """La version de pyproject.toml et celle du paquet ne doivent pas diverger."""
    contenu = (root / "pyproject.toml").read_text(encoding="utf-8")
    declaree = re.search(r'^version = "([^"]+)"', contenu, re.MULTILINE)
    assert declaree is not None
    assert declaree.group(1) == agent.__version__
