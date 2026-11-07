"""Tests de l'interface en ligne de commande."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from agent import cli, runner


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
    assert capsys.readouterr().out.strip() == "agent-qa 0.6.0"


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
