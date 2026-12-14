"""Tests de l'interface en ligne de commande."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

import agent
from agent import cli, explorateur, runner


def _scenario() -> dict[str, Any]:
    return {
        "id": "S1",
        "nom": "Sante de l'API",
        "type": "api",
        "etapes": [{"action": "get", "url": "{api_url}/health"}],
        "attendus": [{"type": "status", "valeur": 200}],
        "max_duration_ms": 2000,
    }


def _ecrire_scenario(dossier: Path) -> None:
    dossier.mkdir()
    (dossier / "01-sante.json").write_text(
        json.dumps(_scenario()), encoding="utf-8"
    )


def test_version_affiche_la_version(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["version"]) == 0
    assert capsys.readouterr().out.strip() == f"agent-qa {agent.__version__}"


def test_run_ecrit_le_rapport(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    dossier = tmp_path / "scenarios"
    _ecrire_scenario(dossier)
    sortie = tmp_path / "rapport.json"

    def faux_executer(
        scenario: dict[str, Any], **_: Any
    ) -> runner.ResultatScenario:
        return runner.ResultatScenario(
            scenario_id=str(scenario["id"]),
            nom=str(scenario["nom"]),
            type="api",
            conforme=True,
            duree_ms=5,
        )

    monkeypatch.setattr(cli.runner, "executer_scenario", faux_executer)
    code = cli.main(
        [
            "run",
            "--dossier-scenarios",
            str(dossier),
            "--scenario",
            "S1",
            "--sortie",
            str(sortie),
        ]
    )
    assert code == 0
    rapport = json.loads(sortie.read_text(encoding="utf-8"))
    assert rapport["resultats"][0]["id"] == "S1"
    assert rapport["resultats"][0]["conforme"] is True
    assert "Resultat : 1/1 conformes" in capsys.readouterr().out


def test_run_refuse_un_scenario_inconnu(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    dossier = tmp_path / "scenarios"
    _ecrire_scenario(dossier)
    code = cli.main(
        [
            "run",
            "--dossier-scenarios",
            str(dossier),
            "--scenario",
            "S9",
            "--sortie",
            str(tmp_path / "rapport.json"),
        ]
    )
    assert code == 2
    assert "Scenarios inconnus : S9" in capsys.readouterr().err


def test_liste_cibles(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["run", "--liste-cibles"]) == 0
    sortie = capsys.readouterr().out
    assert "sentiment-app" in sortie
    assert "sauce-demo" in sortie
    assert "the-internet" in sortie


def test_serve_appelle_uvicorn(monkeypatch: pytest.MonkeyPatch) -> None:
    appels: dict[str, Any] = {}

    def faux_run(application: str, **options: Any) -> None:
        appels["application"] = application
        appels.update(options)

    monkeypatch.setattr(cli.uvicorn, "run", faux_run)
    assert cli.main(["serve", "--host", "0.0.0.0", "--port", "9999"]) == 0
    assert appels == {
        "application": "api.main:app",
        "host": "0.0.0.0",
        "port": 9999,
        "reload": False,
    }

def test_explorer_ecrit_le_rapport(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    appels: dict[str, Any] = {}

    def faux_explorer(
        url: str, options: explorateur.OptionsExploration
    ) -> explorateur.ResultatExploration:
        appels["url"] = url
        appels["options"] = options
        return explorateur.ResultatExploration(
            url_depart=url,
            domaine="exemple.test",
            preuve=explorateur.PreuvePropriete("exemple.test", "liste_blanche"),
            options=options,
            demarre_le="2026-11-08T12:00:00+00:00",
            duree_ms=25,
        )

    monkeypatch.setattr(cli.explorateur, "explorer", faux_explorer)
    sortie = tmp_path / "explo"
    code = cli.main(
        [
            "explorer",
            "https://exemple.test/",
            "--profondeur",
            "1",
            "--max-pages",
            "3",
            "--delai",
            "0",
            "--sortie",
            str(sortie),
        ]
    )
    assert code == 0
    options = appels["options"]
    assert appels["url"] == "https://exemple.test/"
    assert options.profondeur == 1
    assert options.max_pages == 3
    assert options.delai_s == 0
    assert options.captures_dir == sortie / "captures"
    assert (sortie / "exploration.json").is_file()
    assert (sortie / "exploration.md").is_file()
    assert (sortie / "exploration.html").is_file()
    assert "Exploration : 0 page(s)" in capsys.readouterr().out


def test_explorer_ecrit_un_rapport_partiel_et_retourne_non_nul(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def faux_explorer(
        url: str, options: explorateur.OptionsExploration
    ) -> explorateur.ResultatExploration:
        return explorateur.ResultatExploration(
            url_depart=url,
            domaine="exemple.test",
            preuve=explorateur.PreuvePropriete("exemple.test", "liste_blanche"),
            options=options,
            demarre_le="2026-11-08T12:00:00+00:00",
            duree_ms=25,
            interruption="RuntimeError: navigateur indisponible",
        )

    monkeypatch.setattr(cli.explorateur, "explorer", faux_explorer)
    sortie = tmp_path / "explo"
    code = cli.main(
        [
            "explorer",
            "https://exemple.test/",
            "--delai",
            "0",
            "--sortie",
            str(sortie),
        ]
    )
    assert code == 1
    assert (sortie / "exploration.json").is_file()
    assert (sortie / "exploration.md").is_file()
    assert (sortie / "exploration.html").is_file()
    assert "exploration interrompue" in capsys.readouterr().err.lower()


def test_explorer_refuse_une_erreur_lisible(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def faux_explorer(*_: Any, **__: Any) -> explorateur.ResultatExploration:
        raise explorateur.ProprieteNonVerifiee("exemple.test")

    monkeypatch.setattr(cli.explorateur, "explorer", faux_explorer)
    code = cli.main(
        [
            "explorer",
            "https://exemple.test/",
            "--sortie",
            str(tmp_path / "explo"),
        ]
    )
    assert code == 2
    assert "propriete non verifiee" in capsys.readouterr().err


def test_jeton_affiche_et_reutilise_le_jeton(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("AGENT_QA_JETONS_FILE", str(tmp_path / "jetons.json"))
    assert cli.main(["jeton", "exemple.test"]) == 0
    premier = capsys.readouterr().out.strip()
    assert cli.main(["jeton", "https://exemple.test:8443/"]) == 0
    assert capsys.readouterr().out.strip() == premier
    assert premier
