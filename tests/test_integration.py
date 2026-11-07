"""Test d'integration : API -> runner -> rapport JSON."""
from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from agent.targets import Cible
from api.main import creer_app
from tests.fixtures.serveur_fautif import ServeurFautif


def _ecrire_scenario(dossier: Path, nom: str) -> None:
    scenario = {
        "id": nom,
        "nom": "Sante de l'API locale",
        "type": "api",
        "etapes": [{"action": "get", "url": "{api_url}/health"}],
        "attendus": [
            {"type": "status", "valeur": 200},
            {"type": "json_valide"},
            {"type": "json_champ", "champ": "status", "valeur": "OK"},
        ],
        "max_duration_ms": 5000,
    }
    (dossier / f"{nom}.json").write_text(
        json.dumps(scenario), encoding="utf-8"
    )


def test_api_runner_et_rapport_de_bout_en_bout(tmp_path: Path) -> None:
    scenarios_dir = tmp_path / "scenarios"
    scenarios_dir.mkdir()
    _ecrire_scenario(scenarios_dir, "integration")
    with ServeurFautif("score_limite_haut") as serveur:
        cible = Cible(
            nom="cible-integrale",
            description="Cible d'integration",
            base_url=serveur.url,
            api_url=serveur.url,
            ui_url=serveur.url,
            ignore_https_errors=False,
            scenarios_dir=scenarios_dir,
            dossier_cible=tmp_path,
            seuils={
                "api_ms": 2000,
                "ui_ms": 6000,
                "navigation_ms": 30000,
                "action_ms": 5000,
                "lot_ms": 60000,
            },
        )
        app = creer_app({"cible-integrale": cible}, reports_dir=tmp_path)
        with TestClient(app) as client:
            creation = client.post(
                "/runs",
                json={"cible": "cible-integrale", "scenarios": ["integration"]},
            )
            assert creation.status_code == 202
            identifiant = creation.json()["id"]
            etat = client.get(f"/runs/{identifiant}").json()

    assert etat["statut"] == "termine"
    assert etat["erreur"] is None
    resultat = etat["rapport"]["resultats"][0]
    assert resultat["id"] == "integration"
    assert resultat["conforme"] is True
    assert resultat["anomalies"] == []
    assert resultat["details"]["statut"] == 200
    chemin = tmp_path / "runs" / f"{identifiant}.json"
    assert chemin.is_file()
    rapport = json.loads(chemin.read_text(encoding="utf-8"))
    assert rapport["resultats"][0]["id"] == "integration"
