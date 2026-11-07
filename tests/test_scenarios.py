"""Tests du chargement et de la validation des scenarios."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from agent import config
from agent.scenarios import (
    ScenarioInvalide,
    charger_scenario,
    charger_scenarios,
    valider_scenario,
)


def _scenario_valide() -> dict[str, object]:
    return {
        "id": "test",
        "nom": "Test",
        "type": "api",
        "etapes": [{"action": "get", "url": "{api_url}/health"}],
        "attendus": [{"type": "status", "valeur": 200}],
        "max_duration_ms": 2000,
    }


def test_les_six_scenarios_sont_valides() -> None:
    scenarios = charger_scenarios(
        config.CIBLES_DIR / "sentiment-app" / "scenarios"
    )
    assert len(scenarios) == 6
    assert [scenario["id"] for scenario in scenarios] == [
        "S1",
        "S2",
        "S3",
        "S4",
        "S5",
        "S6",
    ]
    assert scenarios[0]["type"] == "api"
    assert all(scenario["type"] == "ui" for scenario in scenarios[1:])
    assert valider_scenario(_scenario_valide())["id"] == "test"


def test_fichier_json_invalide(tmp_path: Path) -> None:
    chemin = tmp_path / "mauvais.json"
    chemin.write_text("{pas du json", encoding="utf-8")
    with pytest.raises(ScenarioInvalide, match="JSON invalide"):
        charger_scenario(chemin)


@pytest.mark.parametrize(
    "cle",
    ["id", "nom", "type", "etapes", "attendus"],
)
def test_cle_obligatoire_absente(cle: str) -> None:
    scenario = _scenario_valide()
    del scenario[cle]
    with pytest.raises(ScenarioInvalide, match=cle):
        valider_scenario(scenario)


def test_type_inconnu() -> None:
    scenario = _scenario_valide()
    scenario["type"] = "vision"
    with pytest.raises(ScenarioInvalide, match="type"):
        valider_scenario(scenario)


def test_action_inconnue() -> None:
    scenario = _scenario_valide()
    scenario["etapes"] = [{"action": "supprimer", "url": "x"}]
    with pytest.raises(ScenarioInvalide, match="action"):
        valider_scenario(scenario)


def test_attendu_inconnu() -> None:
    scenario = _scenario_valide()
    scenario["attendus"] = [{"type": "couleur"}]
    with pytest.raises(ScenarioInvalide, match="type"):
        valider_scenario(scenario)


def test_identifiants_dupliques(tmp_path: Path) -> None:
    scenario = _scenario_valide()
    for numero in (1, 2):
        chemin = tmp_path / f"{numero}.json"
        chemin.write_text(json.dumps(scenario), encoding="utf-8")
    with pytest.raises(ScenarioInvalide, match="dupliques"):
        charger_scenarios(tmp_path)
