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


def test_lignes_historique() -> None:
    rapports = [
        {
            "id": "run-0002",
            "cible": "sauce-demo",
            "genere_le": "2026-11-08T10:00:00Z",
            "verdict": "anomalies",
            "resume": {
                "total": 3,
                "conformes": 1,
                "anomalies": 2,
                "avertissements": 1,
            },
        },
        {
            "id": "run-0001",
            "cible": "sentiment-app",
            "genere_le": "2026-11-08T09:00:00Z",
            "verdict": "conforme",
            "resume": {"total": 2, "conformes": 2, "anomalies": 0},
        },
        "valeur ignoree",
    ]
    assert app.lignes_historique(rapports) == [
        {
            "Rapport": "run-0002",
            "Cible": "sauce-demo",
            "Genere le": "2026-11-08T10:00:00Z",
            "Verdict": "anomalies",
            "Scenarios": 3,
            "Conformes": 1,
            "Anomalies": 2,
            "Avertissements": 1,
        },
        {
            "Rapport": "run-0001",
            "Cible": "sentiment-app",
            "Genere le": "2026-11-08T09:00:00Z",
            "Verdict": "conforme",
            "Scenarios": 2,
            "Conformes": 2,
            "Anomalies": 0,
            "Avertissements": 0,
        },
    ]


def test_lignes_metriques() -> None:
    metriques = {
        "runs": [
            {
                "numero": 1,
                "detections": 2,
                "total_pannes": 2,
                "faux_positifs": 0,
                "total_scenarios_sains": 6,
                "duree_totale_ms": 120,
                "p95_ms": 80,
            },
            "valeur ignoree",
        ]
    }
    assert app.lignes_metriques(metriques) == [
        {
            "Run": 1,
            "Detections": 2,
            "Pannes": 2,
            "Faux positifs": 0,
            "Controles sains": 6,
            "Duree totale (ms)": 120,
            "P95 (ms)": 80,
        }
    ]
    assert app.lignes_metriques({}) == []
    assert app.lignes_metriques({"runs": "invalide"}) == []
