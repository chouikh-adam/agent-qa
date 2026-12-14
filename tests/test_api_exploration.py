"""Tests des routes d'exploration de l'API, sans navigateur reel."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from agent import explorateur
from api.main import creer_app


def _resultat(
    url: str, options: explorateur.OptionsExploration
) -> explorateur.ResultatExploration:
    return explorateur.ResultatExploration(
        url_depart=url,
        domaine="exemple.test",
        preuve=explorateur.PreuvePropriete("exemple.test", "liste_blanche"),
        options=options,
        demarre_le="2026-11-08T12:00:00+00:00",
        duree_ms=30,
    )


def test_exploration_en_tache_et_rapport(tmp_path: Path) -> None:
    appels: dict[str, Any] = {}

    def faux_moteur(
        url: str, options: explorateur.OptionsExploration
    ) -> explorateur.ResultatExploration:
        appels["url"] = url
        appels["options"] = options
        return _resultat(url, options)

    app = creer_app(
        {},
        reports_dir=tmp_path,
        moteur_exploration=faux_moteur,
    )
    with TestClient(app) as client:
        creation = client.post(
            "/explorations",
            json={
                "url": "https://exemple.test/",
                "profondeur": 1,
                "max_pages": 3,
                "timeout_ms": 5000,
                "captures": True,
                "attendus": [
                    {"type": "titre_contient", "valeur": "Accueil"},
                    {"type": "texte_contient", "valeur": "Bienvenue"},
                ],
            },
        )
        assert creation.status_code == 202
        corps = creation.json()
        identifiant = corps["id"]
        lecture = client.get(f"/explorations/{identifiant}")

    assert appels["url"] == "https://exemple.test/"
    options = appels["options"]
    assert options.profondeur == 1
    assert options.max_pages == 3
    assert options.timeout_ms == 5000
    assert options.captures_dir == tmp_path / "explo" / identifiant / "captures"
    assert [(item.type, item.valeur) for item in options.attendus] == [
        ("titre_contient", "Accueil"),
        ("texte_contient", "Bienvenue"),
    ]
    assert lecture.status_code == 200
    etat = lecture.json()
    assert etat["statut"] == "termine"
    assert etat["demarre_le"]
    assert etat["termine_le"]
    assert etat["erreur"] is None
    assert etat["rapport"]["resume"]["pages_visitees"] == 0
    dossier = tmp_path / "explo" / identifiant
    assert (dossier / "exploration.json").is_file()
    assert (dossier / "exploration.md").is_file()
    assert (dossier / "exploration.html").is_file()


def test_interruption_ecrit_rapport_partiel_et_marque_echec(
    tmp_path: Path,
) -> None:
    def faux_moteur(
        url: str, options: explorateur.OptionsExploration
    ) -> explorateur.ResultatExploration:
        resultat = _resultat(url, options)
        resultat.interruption = "RuntimeError: navigateur indisponible"
        return resultat

    app = creer_app(
        {},
        reports_dir=tmp_path,
        moteur_exploration=faux_moteur,
    )
    with TestClient(app) as client:
        creation = client.post(
            "/explorations", json={"url": "https://exemple.test/"}
        )
        identifiant = creation.json()["id"]
        lecture = client.get(f"/explorations/{identifiant}")

    etat = lecture.json()
    assert etat["statut"] == "echoue"
    assert etat["erreur"] == "RuntimeError: navigateur indisponible"
    assert etat["rapport"]["interruption"] == etat["erreur"]
    assert (tmp_path / "explo" / identifiant / "exploration.json").is_file()


@pytest.mark.parametrize(
    "url",
    [
        "ftp://exemple.test/",
        "exemple.test",
        "https://user:secret@exemple.test/",
    ],
)
def test_url_invalide_refusee_en_422(url: str, tmp_path: Path) -> None:
    app = creer_app({}, reports_dir=tmp_path)
    with TestClient(app) as client:
        reponse = client.post("/explorations", json={"url": url})
    assert reponse.status_code == 422


def test_champ_inconnu_refuse_en_422(tmp_path: Path) -> None:
    app = creer_app({}, reports_dir=tmp_path)
    with TestClient(app) as client:
        reponse = client.post(
            "/explorations",
            json={"url": "https://exemple.test/", "html": "<script>"},
        )
    assert reponse.status_code == 422


def test_type_attendu_non_pris_en_charge_refuse_en_422(tmp_path: Path) -> None:
    app = creer_app({}, reports_dir=tmp_path)
    with TestClient(app) as client:
        reponse = client.post(
            "/explorations",
            json={
                "url": "https://exemple.test/",
                "attendus": [{"type": "cliquer", "valeur": "Acheter"}],
            },
        )
    assert reponse.status_code == 422


def test_preparer_verification_retourne_jeton_de_domaine(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AGENT_QA_JETONS_FILE", str(tmp_path / "jetons.json"))
    app = creer_app({}, reports_dir=tmp_path)
    with TestClient(app) as client:
        reponse = client.post(
            "/verification", json={"url": "https://www.exemple.test/page"}
        )
    assert reponse.status_code == 200
    resultat = reponse.json()
    assert resultat["domaine"] == "www.exemple.test"
    assert resultat["fichier"] == (
        "https://www.exemple.test/.well-known/agent-qa.txt"
    )
    assert len(resultat["jeton"]) >= 20


def test_echec_conserve_erreur_et_aucun_rapport(tmp_path: Path) -> None:
    def faux_moteur(
        url: str, options: explorateur.OptionsExploration
    ) -> explorateur.ResultatExploration:
        raise explorateur.ProprieteNonVerifiee("exemple.test")

    app = creer_app(
        {},
        reports_dir=tmp_path,
        moteur_exploration=faux_moteur,
    )
    with TestClient(app) as client:
        creation = client.post(
            "/explorations", json={"url": "https://exemple.test/"}
        )
        lecture = client.get(f"/explorations/{creation.json()['id']}")
    etat = lecture.json()
    assert etat["statut"] == "echoue"
    assert "ProprieteNonVerifiee" in etat["erreur"]
    assert etat["rapport"] is None


def test_exploration_inconnue_refusee_en_404(tmp_path: Path) -> None:
    app = creer_app({}, reports_dir=tmp_path)
    with TestClient(app) as client:
        reponse = client.get("/explorations/explo-9999")
    assert reponse.status_code == 404
    assert "Exploration inconnue" in reponse.json()["detail"]
