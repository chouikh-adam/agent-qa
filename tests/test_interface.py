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

def test_resume_et_lignes_exploration() -> None:
    rapport = {
        "resume": {
            "pages_visitees": 2,
            "pages_refusees_robots": 1,
            "pages_non_explorees": 3,
            "anomalies": 4,
        },
        "pages": [
            {
                "url": "https://exemple.test/",
                "profondeur": 0,
                "statut": 200,
                "titre": "Accueil",
                "duree_ms": 12,
                "anomalies": [{"type": "lenteur", "message": "lent"}],
                "capture": "reports/explo/explo-0001/captures/page-001.png",
            },
            {
                "url": "https://exemple.test/a",
                "profondeur": 1,
                "statut": 404,
                "titre": "",
                "duree_ms": 3,
                "anomalies": [],
                "capture": None,
            },
            "valeur ignoree",
        ],
    }
    assert app.resume_exploration(rapport) == {
        "pages": 2,
        "refusees": 1,
        "non_explorees": 3,
        "anomalies": 4,
    }
    assert app.lignes_pages_exploration(rapport) == [
        {
            "URL": "https://exemple.test/",
            "Profondeur": 0,
            "Statut": 200,
            "Titre": "Accueil",
            "Duree (ms)": 12,
            "Anomalies": 1,
            "Capture": "page-001.png",
        },
        {
            "URL": "https://exemple.test/a",
            "Profondeur": 1,
            "Statut": 404,
            "Titre": "",
            "Duree (ms)": 3,
            "Anomalies": 0,
            "Capture": "",
        },
    ]


def test_resume_exploration_vide() -> None:
    assert app.resume_exploration({}) == {
        "pages": 0,
        "refusees": 0,
        "non_explorees": 0,
        "anomalies": 0,
    }
    assert app.lignes_pages_exploration({}) == []


def test_parser_attendus_exploration() -> None:
    assert app.parser_attendus_exploration(
        "titre contient: Accueil\ntexte contient: Bienvenue\nurl contient: /home"
    ) == [
        {"type": "titre_contient", "valeur": "Accueil"},
        {"type": "texte_contient", "valeur": "Bienvenue"},
        {"type": "url_contient", "valeur": "/home"},
    ]


def test_parser_attendus_refuse_instruction_non_reconnue() -> None:
    import pytest

    with pytest.raises(ValueError, match="Ligne 1 invalide"):
        app.parser_attendus_exploration("cliquer: Acheter")
