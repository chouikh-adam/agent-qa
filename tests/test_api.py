"""Tests de l'API FastAPI avec injection d'une cible et d'un executeur de test."""
from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from agent import checks, config, report
from agent.runner import ResultatScenario
from agent.targets import Cible
from api.main import creer_app


def _cible(dossier: Path) -> Cible:
    return Cible(
        nom="cible-test",
        description="Cible de test",
        base_url="http://127.0.0.1:2",
        api_url="http://127.0.0.1:1",
        ui_url="http://127.0.0.1:2",
        ignore_https_errors=False,
        dossier_cible=dossier,
        seuils={
            "api_ms": 2000,
            "ui_ms": 6000,
            "navigation_ms": 30000,
            "action_ms": 5000,
            "lot_ms": 60000,
        },
        scenarios_dir=config.CIBLES_DIR / "sentiment-app" / "scenarios",
    )


def _resultat(scenario: dict[str, object]) -> ResultatScenario:
    return ResultatScenario(
        scenario_id=str(scenario["id"]),
        nom=str(scenario["nom"]),
        type=str(scenario["type"]),
        conforme=True,
        duree_ms=12,
        details={"teste": True},
    )


def test_sante_liste_les_cibles_autorisees(tmp_path: Path) -> None:
    app = creer_app({"cible-test": _cible(tmp_path)}, reports_dir=tmp_path)
    with TestClient(app) as client:
        reponse = client.get("/health")
    assert reponse.status_code == 200
    corps = reponse.json()
    assert corps["status"] == "ok"
    assert corps["cibles"] == ["cible-test"]
    assert corps["horodatage"]


def test_cibles_expose_les_scenarios(tmp_path: Path) -> None:
    app = creer_app({"cible-test": _cible(tmp_path)}, reports_dir=tmp_path)
    with TestClient(app) as client:
        reponse = client.get("/cibles")
    assert reponse.status_code == 200
    corps = reponse.json()
    assert corps[0]["nom"] == "cible-test"
    assert corps[0]["scenarios"][0]["id"] == "S1"


def test_cible_non_autorisee_refusee_en_422(tmp_path: Path) -> None:
    app = creer_app({"cible-test": _cible(tmp_path)}, reports_dir=tmp_path)
    with TestClient(app) as client:
        reponse = client.post("/runs", json={"cible": "https://exemple.test"})
    assert reponse.status_code == 422
    assert "Cible non autorisee" in reponse.json()["detail"]


def test_run_inconnu_refuse_en_404(tmp_path: Path) -> None:
    app = creer_app({"cible-test": _cible(tmp_path)}, reports_dir=tmp_path)
    with TestClient(app) as client:
        reponse = client.get("/runs/run-9999")
    assert reponse.status_code == 404
    assert "Run inconnu" in reponse.json()["detail"]


def test_lancement_et_rapport_en_memoire(tmp_path: Path) -> None:
    appels: list[str] = []

    def executeur(scenario: dict[str, object], cible: Cible) -> ResultatScenario:
        assert cible.nom == "cible-test"
        appels.append(str(scenario["id"]))
        return _resultat(scenario)

    app = creer_app(
        {"cible-test": _cible(tmp_path)}, executeur=executeur, reports_dir=tmp_path
    )
    with TestClient(app) as client:
        creation = client.post(
            "/runs", json={"cible": "cible-test", "scenarios": ["S1"]}
        )
        assert creation.status_code == 202
        identifiant = creation.json()["id"]
        lecture = client.get(f"/runs/{identifiant}")
    assert appels == ["S1"]
    assert lecture.status_code == 200
    corps = lecture.json()
    assert corps["statut"] == "termine"
    assert corps["scenarios"] == ["S1"]
    assert corps["demarre_le"]
    assert corps["termine_le"]
    assert corps["erreur"] is None
    assert corps["rapport"]["resultats"][0]["id"] == "S1"
    assert (tmp_path / "runs" / f"{identifiant}.json").is_file()
    assert (tmp_path / "runs" / f"{identifiant}.md").is_file()
    assert (tmp_path / "runs" / f"{identifiant}.html").is_file()



def test_scenario_inconnu_refuse_en_422(tmp_path: Path) -> None:
    app = creer_app({"cible-test": _cible(tmp_path)}, reports_dir=tmp_path)
    with TestClient(app) as client:
        reponse = client.post(
            "/runs", json={"cible": "cible-test", "scenarios": ["S999"]}
        )
    assert reponse.status_code == 422
    assert "Scenarios inconnus" in reponse.json()["detail"]


def test_json_mal_forme_refuse_en_422(tmp_path: Path) -> None:
    app = creer_app({"cible-test": _cible(tmp_path)}, reports_dir=tmp_path)
    with TestClient(app) as client:
        reponse = client.post(
            "/runs",
            content="{ceci n'est pas du json",
            headers={"Content-Type": "application/json"},
        )
    assert reponse.status_code == 422


def test_champ_inconnu_refuse_en_422(tmp_path: Path) -> None:
    app = creer_app({"cible-test": _cible(tmp_path)}, reports_dir=tmp_path)
    with TestClient(app) as client:
        reponse = client.post(
            "/runs", json={"cible": "cible-test", "url": "https://exemple.test"}
        )
    assert reponse.status_code == 422


def test_echec_de_l_executeur_est_conserve(tmp_path: Path) -> None:
    def executeur(scenario: dict[str, object], cible: Cible) -> ResultatScenario:
        raise RuntimeError(f"panne volontaire sur {cible.nom}")

    app = creer_app(
        {"cible-test": _cible(tmp_path)}, executeur=executeur, reports_dir=tmp_path
    )
    with TestClient(app) as client:
        creation = client.post(
            "/runs", json={"cible": "cible-test", "scenarios": ["S1"]}
        )
        identifiant = creation.json()["id"]
        lecture = client.get(f"/runs/{identifiant}")
    corps = lecture.json()
    assert corps["statut"] == "echoue"
    assert "RuntimeError: panne volontaire" in corps["erreur"]
    assert corps["rapport"] is None


def test_resultat_avec_anomalie_reste_serialisable(tmp_path: Path) -> None:
    def executeur(scenario: dict[str, object], cible: Cible) -> ResultatScenario:
        return ResultatScenario(
            scenario_id=str(scenario["id"]),
            nom=str(scenario["nom"]),
            type=str(scenario["type"]),
            conforme=False,
            anomalies=[checks.Anomalie(checks.ERREUR_HTTP, "statut 500")],
            duree_ms=4,
        )

    app = creer_app(
        {"cible-test": _cible(tmp_path)}, executeur=executeur, reports_dir=tmp_path
    )
    with TestClient(app) as client:
        creation = client.post(
            "/runs", json={"cible": "cible-test", "scenarios": ["S1"]}
        )
        lecture = client.get(f"/runs/{creation.json()['id']}")
    resultat = lecture.json()["rapport"]["resultats"][0]
    assert resultat["conforme"] is False
    assert resultat["anomalies"][0]["type"] == checks.ERREUR_HTTP


def test_historique_rapports_et_metriques(tmp_path: Path) -> None:
    cible = _cible(tmp_path)
    chemin = tmp_path / "runs" / "run-0001.json"
    report.ecrire_rapport(
        [_resultat({"id": "S1", "nom": "Sante", "type": "api"})],
        chemin,
        cible=cible,
    )
    metrics = {
        "seuils": {"detection": 0.9, "faux_positifs": 0.1},
        "runs": [
            {
                "numero": 1,
                "detections": 2,
                "total_pannes": 2,
                "faux_positifs": 0,
                "total_scenarios_sains": 6,
                "duree_totale_ms": 120,
                "p95_ms": 80,
            }
        ],
        "resume": {"nombre_runs": 1},
    }
    (tmp_path / "metrics.json").write_text(
        json.dumps(metrics), encoding="utf-8"
    )
    app = creer_app({"cible-test": cible}, reports_dir=tmp_path)
    with TestClient(app) as client:
        liste = client.get("/rapports")
        detail = client.get("/rapports/run-0001")
        inconnu = client.get("/rapports/run.0001")
        metriques = client.get("/metrics")
    assert liste.status_code == 200
    assert liste.json()[0]["id"] == "run-0001"
    assert liste.json()[0]["verdict"] == "conforme"
    assert detail.status_code == 200
    assert detail.json()["fichiers"]["markdown"].endswith("run-0001.md")
    assert inconnu.status_code == 404
    assert metriques.status_code == 200
    assert metriques.json()["runs"][0]["p95_ms"] == 80
