"""Tests du chargement, de la validation et de la liste des cibles."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from agent import config
from agent.targets import (
    CibleInvalide,
    charger_cible,
    charger_toutes_cibles,
    cible_depuis_dict,
    lister_cibles,
)


def _cible_json(tmp_path: Path, **surcharges: object) -> dict[str, object]:
    scenarios = tmp_path / "scenarios"
    scenarios.mkdir(exist_ok=True)
    scenario = {
        "id": "T1",
        "nom": "Test",
        "type": "api",
        "etapes": [{"action": "get", "url": "{api_url}/health"}],
        "attendus": [{"type": "status", "valeur": 200}],
    }
    (scenarios / "01-test.json").write_text(json.dumps(scenario), encoding="utf-8")
    data: dict[str, object] = {
        "nom": "cible-test",
        "description": "Cible de test",
        "base_url": "http://127.0.0.1:9000",
        "scenarios_dir": str(scenarios),
    }
    data.update(surcharges)
    return data


def test_les_cibles_du_depot_sont_valides_et_executables() -> None:
    cibles = charger_toutes_cibles()
    assert {"sentiment-app", "sauce-demo", "the-internet"} <= set(cibles)
    for cible in cibles.values():
        assert cible.scenario_ids()


def test_sauce_demo_utilise_l_attribut_data_test_reel() -> None:
    cible = charger_cible("sauce-demo")
    selecteurs = [
        *cible.selecteurs_de("@inventaire"),
        *cible.selecteurs_de("@tri"),
        *cible.selecteurs_de("@lien_produit"),
        *cible.authentification.succes_selecteurs,
    ]
    assert all("data-testid=" not in selecteur for selecteur in selecteurs)
    assert all("[data-test=" in selecteur for selecteur in selecteurs[0::2])


def test_lister_cibles_plat_et_dossier(tmp_path: Path) -> None:
    plate = tmp_path / "plate.json"
    plate.write_text(json.dumps(_cible_json(tmp_path, nom="plate")), encoding="utf-8")
    dossier = tmp_path / "dossier"
    dossier.mkdir()
    (dossier / "cible.json").write_text(
        json.dumps(_cible_json(tmp_path, nom="dossier")), encoding="utf-8"
    )
    assert lister_cibles(tmp_path) == ["dossier", "plate"]
    assert charger_cible("dossier", tmp_path).nom == "dossier"


def test_selecteur_nomme_et_repli(tmp_path: Path) -> None:
    data = _cible_json(
        tmp_path,
        selecteurs={"champ": ["id=avis", "css=textarea"]},
    )
    cible = cible_depuis_dict(data, tmp_path / "cible-test.json")
    assert cible.selecteurs_de("@champ") == ("id=avis", "css=textarea")
    assert cible.selecteurs_de("css=main") == ("css=main",)
    with pytest.raises(CibleInvalide, match="inconnu"):
        cible.selecteurs_de("@absent")


def test_cible_invalide_refusee(tmp_path: Path) -> None:
    data = _cible_json(tmp_path)
    data["nom"] = "Nom Avec Espaces"
    with pytest.raises(CibleInvalide):
        cible_depuis_dict(data)


def test_authentification_variables_absentes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("CIBLE_TEST_USER", raising=False)
    monkeypatch.delenv("CIBLE_TEST_PASSWORD", raising=False)
    data = _cible_json(
        tmp_path,
        authentification={
            "url": "/",
            "identifiant": {
                "variable": "CIBLE_TEST_USER",
                "selecteurs": ["id=user"],
            },
            "mot_de_passe": {
                "variable": "CIBLE_TEST_PASSWORD",
                "selecteurs": ["id=password"],
            },
            "valider": {"selecteurs": ["id=submit"]},
        },
    )
    cible = cible_depuis_dict(data)
    assert cible.urls_secrets_manquants() == [
        "CIBLE_TEST_USER",
        "CIBLE_TEST_PASSWORD",
    ]


def test_expansion_dossier_cible(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CIBLE_TEST_DIR", str(tmp_path))
    data = _cible_json(tmp_path, dossier_cible="${CIBLE_TEST_DIR}")
    cible = cible_depuis_dict(data)
    assert cible.dossier_cible == tmp_path


def test_fichier_cible_absent(tmp_path: Path) -> None:
    with pytest.raises(CibleInvalide, match="inconnue"):
        charger_cible("absente", tmp_path)


def test_catalogue_personnalise_est_utilise_par_defaut() -> None:
    assert "sentiment-app" in lister_cibles(config.CIBLES_DIR)
