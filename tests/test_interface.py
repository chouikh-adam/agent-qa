"""Tests des fonctions pures de l'interface Streamlit."""
from __future__ import annotations

from ui import app


def test_lignes_resultats_et_resume() -> None:
    rapport = {
        "resultats": [
            {
                "id": "S1",
                "nom": "Sante",
                "type": "api",
                "conforme": True,
                "duree_ms": 4,
                "anomalies": [],
            },
            {
                "id": "S2",
                "nom": "Avis",
                "type": "ui",
                "conforme": False,
                "duree_ms": 12,
                "anomalies": [{"type": "lenteur", "message": "trop lent"}],
            },
            "valeur ignoree",
        ]
    }
    lignes = app.lignes_resultats(rapport)
    assert lignes == [
        {
            "Scenario": "S1",
            "Nom": "Sante",
            "Type": "api",
            "Verdict": "conforme",
            "Duree (ms)": 4,
            "Anomalies": 0,
            "Avertissements": 0,
        },
        {
            "Scenario": "S2",
            "Nom": "Avis",
            "Type": "ui",
            "Verdict": "anomalie",
            "Duree (ms)": 12,
            "Anomalies": 1,
            "Avertissements": 0,
        },
    ]
    assert app.resume_rapport(rapport) == {
        "total": 2,
        "conformes": 1,
        "anomalies": 1,
    }


def test_resume_rapport_vide() -> None:
    assert app.resume_rapport({}) == {
        "total": 0,
        "conformes": 0,
        "anomalies": 0,
    }


def test_statuts_lisibles() -> None:
    assert app.statut_lisible("en_attente") == "En attente"
    assert app.statut_lisible("en_cours") == "En cours"
    assert app.statut_lisible("termine") == "Termine"
    assert app.statut_lisible("echoue") == "Echoue"
    assert app.statut_lisible("inconnu") == "inconnu"


def test_message_api_injoignable_contient_la_commande() -> None:
    message = app.message_api_injoignable(
        "http://127.0.0.1:9", RuntimeError("connexion refusee")
    )
    assert "http://127.0.0.1:9" in message
    assert "uvicorn api.main:app" in message
    assert "connexion refusee" in message

