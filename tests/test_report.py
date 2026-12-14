"""Tests des metriques et de l'ecriture du rapport."""
from __future__ import annotations

from pathlib import Path

from agent import checks, report
from agent.runner import ResultatScenario
from agent.targets import charger_cible


def _resultat(identifiant: str, duree_ms: int, anomalies: list[checks.Anomalie]) -> ResultatScenario:
    return ResultatScenario(
        scenario_id=identifiant,
        nom=identifiant,
        type="ui",
        conforme=not anomalies,
        anomalies=anomalies,
        duree_ms=duree_ms,
    )


def test_metriques_detection_et_faux_positifs() -> None:
    sains = [_resultat(f"S{numero}", 1000, []) for numero in range(1, 7)]
    fautifs = [
        _resultat("P1", 1000, [checks.Anomalie(checks.ERREUR_HTTP, "500")]),
        _resultat("P2", 1000, []),
    ]
    durees_18 = [1000] * 6 + [2000] * 12
    metriques = report.calculer_metriques(
        sains,
        fautifs,
        total_pannes=2,
        total_sains=18,
        faux_positifs=0,
        p95_ms=1500,
        durees_toutes_executions_ms=durees_18,
    )
    assert metriques["detections"] == 1
    assert metriques["taux_detection"] == 0.5
    assert metriques["faux_positifs"] == 0
    assert metriques["duree_totale_ms"] == 6000
    assert metriques["duree_moyenne_ms"] == 1000
    assert metriques["duree_moyenne_toutes_executions_ms"] == 1666
    assert report.verifier_criteres(metriques) == {
        "detection": False,
        "faux_positifs": True,
        "duree_totale": True,
        "p95": True,
    }


def test_ecriture_et_lecture_rapport(tmp_path: Path) -> None:
    resultats = [_resultat("S1", 123, [])]
    chemin = tmp_path / "rapport.json"
    cible = charger_cible("sentiment-app")
    rapport = report.ecrire_rapport(resultats, chemin, cible=cible)
    assert chemin.is_file()
    assert chemin.with_suffix(".md").is_file()
    assert chemin.with_suffix(".html").is_file()
    assert chemin.with_suffix(".pdf").is_file()
    assert rapport["resultats"][0]["id"] == "S1"
    assert rapport["cible"]["nom"] == "sentiment-app"
    assert rapport["verdict"] == "conforme"
    assert set(rapport["fichiers"]) == {"json", "markdown", "html", "pdf"}
    assert chemin.with_suffix(".pdf").stat().st_size > 0
    assert rapport["resume"] == {
        "total": 1,
        "conformes": 1,
        "anomalies": 0,
        "avertissements": 0,
    }
    assert report.charger_rapport(chemin)["resultats"][0]["duree_ms"] == 123


def test_rendu_markdown_et_html_avec_anomalies_et_capture(tmp_path: Path) -> None:
    capture = tmp_path / "captures" / "S1.png"
    capture.parent.mkdir()
    capture.write_bytes(b"png")
    resultat = ResultatScenario(
        scenario_id="S1",
        nom="<script>alerte</script>",
        type="ui",
        conforme=False,
        anomalies=[checks.Anomalie(checks.LENTEUR, "duree trop longue")],
        avertissements=[
            {
                "type": "interface_modifiee",
                "message": "selecteur principal absent",
            }
        ],
        duree_ms=4321,
        capture=str(capture),
    )
    chemin = tmp_path / "runs" / "run-0001.json"
    rapport = report.ecrire_rapport([resultat], chemin, cible=charger_cible("sentiment-app"))

    markdown = chemin.with_suffix(".md").read_text(encoding="utf-8")
    html_contenu = chemin.with_suffix(".html").read_text(encoding="utf-8")
    assert "# Rapport agent-qa - sentiment-app" in markdown
    assert "| S1 |" in markdown
    assert "### lenteur (1)" in markdown
    assert "interface_modifiee" in markdown
    assert "[capture](../captures/S1.png)" in markdown
    assert "<table>" in html_contenu
    assert "<script>alerte</script>" not in html_contenu
    assert "&lt;script&gt;alerte&lt;/script&gt;" in html_contenu
    assert 'href="../captures/S1.png"' in html_contenu
    assert rapport["verdict"] == "anomalies"
    assert rapport["fichiers"]["pdf"].endswith("run-0001.pdf")
    assert chemin.with_suffix(".pdf").is_file()


def test_enregistrer_run_conserve_l_historique(tmp_path: Path) -> None:
    chemin = tmp_path / "metrics.json"
    seuils = {"detection": 0.9, "faux_positifs": 0.1}
    runs = [
        {"detections": 2, "taux_detection": 0.5, "faux_positifs": 0,
         "taux_faux_positifs": 0.0, "duree_totale_ms": 100},
        {"detections": 3, "taux_detection": 0.75, "faux_positifs": 1,
         "taux_faux_positifs": 0.1, "duree_totale_ms": 300},
        {"detections": 4, "taux_detection": 1.0, "faux_positifs": 0,
         "taux_faux_positifs": 0.0, "duree_totale_ms": 200},
    ]
    for run in runs:
        resultat = report.enregistrer_run(chemin, {**run, "seuils": seuils})

    assert resultat["runs"] == [
        {**run, "numero": numero} for numero, run in enumerate(runs, start=1)
    ]
    assert resultat["resume"]["nombre_runs"] == 3
    assert resultat["resume"]["detection_min"] == 2
    assert resultat["resume"]["detection_mediane"] == 3
    assert resultat["resume"]["detection_max"] == 4
    assert resultat["resume"]["faux_positifs_mediane"] == 0
    assert resultat["resume"]["duree_totale_ms_min"] == 100
    assert resultat["resume"]["duree_totale_ms_mediane"] == 200
    assert resultat["resume"]["duree_totale_ms_max"] == 300
    assert resultat["seuils"] == seuils
    assert "seuils" not in resultat["runs"][0]
