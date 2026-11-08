"""Tests du generateur deterministe de scenarios Markdown."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from agent import cli, generateur
from agent.scenarios import charger_scenarios

SPEC_INTERNET = """\
# Specification de test

- nom: demo
- type: ui
- base_url: https://example.test/
- ui_url: https://example.test/
- api_url: https://api.example.test/
- navigation_timeout_ms: 30000
- attente_timeout_ms: 15000
- action_timeout_ms: 5000
- max_duration_ms: 15000

## U1 - Parcours interface

- etape: goto /page
- etape: attendre_texte = Bienvenue
- etape: remplir = @champ = valeur
- etape: cliquer = @bouton
- attendu: texte_visible = Bienvenue
- attendu: nombre_elements = css=.item >= 2
- attendu: url_contient = /page

## A1 - Sante API

- type: api
- max_duration_ms: 2000
- etape: get {api_url}/health
- etape: post {api_url}/predict json={"text": "bonjour"}
- attendu: statut = 200
- attendu: json_valide
- attendu: json_champ = status = "OK"
- attendu: json_champ = model ~ tfidf
"""


def test_spec_the_internet_est_analysable(root: Path) -> None:
    entete, scenarios = generateur.charger_spec(
        root / "docs" / "specs" / "the-internet.md"
    )
    assert entete["nom"] == "the-internet"
    assert [scenario["id"] for scenario in scenarios] == ["TI1", "TI2", "TI3"]
    assert scenarios[0]["etapes"][0] == {
        "action": "goto",
        "url": "https://the-internet.herokuapp.com/",
        "timeout_ms": 30000,
    }
    assert scenarios[1]["etapes"][0]["url"] == (
        "https://the-internet.herokuapp.com/broken_images"
    )
    assert scenarios[2]["etapes"][2] == {
        "action": "choisir",
        "selecteur": "css=select",
        "valeur": "1",
        "timeout_ms": 5000,
    }


def test_spec_sentiment_app_est_analysable(root: Path) -> None:
    _, scenarios = generateur.charger_spec(
        root / "docs" / "specs" / "sentiment-app.md"
    )
    api = scenarios[0]
    assert api["type"] == "api"
    assert api["etapes"] == [
        {
            "action": "get",
            "url": "http://127.0.0.1:8000/health",
            "timeout_ms": 30000,
        }
    ]
    assert {"type": "json_champ", "champ": "status", "valeur": "OK"} in api["attendus"]
    assert {"type": "json_champ", "champ": "model", "contient": "tfidf"} in api["attendus"]
    ui = scenarios[1]
    assert ui["etapes"][0]["url"] == "http://127.0.0.1:8501/"


def test_analyse_produit_des_scenarios_valides() -> None:
    _, scenarios = generateur.analyser_spec(SPEC_INTERNET)
    assert len(scenarios) == 2
    assert scenarios[1]["etapes"][1] == {
        "action": "post",
        "url": "https://api.example.test/predict",
        "json": {"text": "bonjour"},
        "timeout_ms": 30000,
    }
    assert scenarios[1]["max_duration_ms"] == 2000
    for scenario in scenarios:
        generateur.valider_scenario(scenario)


def test_generation_est_deterministe(tmp_path: Path) -> None:
    spec = tmp_path / "spec.md"
    spec.write_text(SPEC_INTERNET, encoding="utf-8")
    premier = generateur.generer(spec, tmp_path / "un")
    second = generateur.generer(spec, tmp_path / "deux")
    assert [chemin.name for chemin in premier] == ["01-u1.json", "02-a1.json"]
    assert [chemin.read_bytes() for chemin in premier] == [
        chemin.read_bytes() for chemin in second
    ]
    scenarios = charger_scenarios(tmp_path / "un")
    assert [scenario["id"] for scenario in scenarios] == ["U1", "A1"]


def test_generation_refuse_un_dossier_plein_sans_force(tmp_path: Path) -> None:
    spec = tmp_path / "spec.md"
    spec.write_text(SPEC_INTERNET, encoding="utf-8")
    sortie = tmp_path / "sortie"
    sortie.mkdir()
    (sortie / "ancien.json").write_text("{}", encoding="utf-8")
    with pytest.raises(generateur.SpecInvalide, match="--force"):
        generateur.generer(spec, sortie)
    chemins = generateur.generer(spec, sortie, force=True)
    assert len(chemins) == 2


def test_ligne_inconnue_est_refusee() -> None:
    with pytest.raises(generateur.SpecInvalide, match="ligne non reconnue"):
        generateur.analyser_spec(
            "- nom: demo\n\n## S1 - Test\n\netape libre\n- attendu: statut = 200\n"
        )


def test_etape_inconnue_est_refusee() -> None:
    texte = (
        "- nom: demo\n- base_url: https://example.test/\n\n"
        "## S1 - Test\n- etape: sauter /page\n- attendu: statut = 200\n"
    )
    with pytest.raises(generateur.SpecInvalide, match="etape inconnue"):
        generateur.analyser_spec(texte)


def test_action_interdite_selon_le_type() -> None:
    texte = (
        "- nom: demo\n- base_url: https://example.test/\n\n"
        "## S1 - Test\n- type: api\n- etape: goto /\n- attendu: statut = 200\n"
    )
    with pytest.raises(generateur.SpecInvalide, match="interdite"):
        generateur.analyser_spec(texte)


def test_attendu_inconnu_est_refuse() -> None:
    texte = (
        "- nom: demo\n- base_url: https://example.test/\n\n"
        "## S1 - Test\n- etape: goto /\n- attendu: magique = 1\n"
    )
    with pytest.raises(generateur.SpecInvalide, match="attendu inconnu"):
        generateur.analyser_spec(texte)


def test_identifiants_dupliques_sont_refuses() -> None:
    texte = (
        "- nom: demo\n- base_url: https://example.test/\n\n"
        "## S1 - Premier\n- etape: goto /\n- attendu: statut = 200\n\n"
        "## S1 - Deuxieme\n- etape: goto /autre\n- attendu: statut = 200\n"
    )
    with pytest.raises(generateur.SpecInvalide, match="dupliques"):
        generateur.analyser_spec(texte)


def test_identifiant_avec_traversee_de_chemin_est_refuse() -> None:
    texte = (
        "- nom: demo\n- base_url: https://example.test/\n\n"
        "## ../evasion - Test\n- etape: goto /\n- attendu: statut = 200\n"
    )
    with pytest.raises(generateur.SpecInvalide, match="identifiant invalide"):
        generateur.analyser_spec(texte)


def test_etape_vide_est_refusee_proprement() -> None:
    texte = (
        "- nom: demo\n- base_url: https://example.test/\n\n"
        "## S1 - Test\n- etape:\n- attendu: statut = 200\n"
    )
    with pytest.raises(generateur.SpecInvalide, match="etape inconnue"):
        generateur.analyser_spec(texte)


def test_entier_invalide_est_refuse_proprement() -> None:
    texte = (
        "- nom: demo\n- max_duration_ms: beaucoup\n\n"
        "## S1 - Test\n- etape: goto /\n- attendu: statut = 200\n"
    )
    with pytest.raises(generateur.SpecInvalide, match="entier attendu"):
        generateur.analyser_spec(texte)


def test_cli_genere_les_scenarios(tmp_path: Path, capsys) -> None:
    spec = tmp_path / "spec.md"
    spec.write_text(SPEC_INTERNET, encoding="utf-8")
    code = cli.main(
        ["generer", "--spec", str(spec), "--sortie", str(tmp_path / "scenarios")]
    )
    assert code == 0
    sortie = capsys.readouterr().out
    assert "Scenarios generes : 2" in sortie
    fichier = tmp_path / "scenarios" / "01-u1.json"
    assert json.loads(fichier.read_text(encoding="utf-8"))["id"] == "U1"
