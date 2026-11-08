"""Tests de bout en bout des replis de selecteurs dans le runner."""
from __future__ import annotations

from pathlib import Path

from agent import checks, runner
from agent.targets import Cible
from tests.fixtures.serveur_fautif import ServeurFautif


def _cible(serveur: ServeurFautif, selecteurs: dict[str, tuple[str, ...]]) -> Cible:
    return Cible(
        nom="cible-replis",
        description="Cible locale pour les replis",
        base_url=serveur.url,
        api_url=serveur.url,
        ui_url=serveur.url,
        ignore_https_errors=False,
        dossier_cible=None,
        selecteurs=selecteurs,
        seuils={
            "api_ms": 2000,
            "ui_ms": 15000,
            "navigation_ms": 10000,
            "action_ms": 5000,
            "lot_ms": 60000,
        },
        scenarios_dir=Path("."),
    )


def _scenario() -> dict[str, object]:
    return {
        "id": "R1",
        "nom": "Parcours avec selecteurs nommes",
        "type": "ui",
        "max_duration_ms": 15000,
        "etapes": [
            {"action": "goto", "url": "/", "timeout_ms": 10000},
            {
                "action": "remplir",
                "selecteur": "@champ",
                "valeur": "Ce film est excellent.",
                "timeout_ms": 600,
            },
            {
                "action": "cliquer",
                "selecteur": "@bouton",
                "timeout_ms": 600,
            },
        ],
        "attendus": [{"type": "texte_visible", "texte": "Avis positif"}],
    }


def test_repli_est_un_avertissement_et_non_une_anomalie() -> None:
    with ServeurFautif("score_limite_haut") as serveur:
        cible = _cible(
            serveur,
            {
                "champ": ("id=ancien", "id=avis"),
                "bouton": ("id=ancien-bouton", "role=button|Analyser"),
            },
        )
        resultat = runner.executer_scenario(_scenario(), cible=cible)

    assert resultat.conforme is True
    assert resultat.anomalies == []
    assert len(resultat.avertissements) == 2
    assert all(
        avertissement["type"] == "interface_modifiee"
        for avertissement in resultat.avertissements
    )
    assert resultat.avertissements[0]["selecteur_principal"] == "id=ancien"
    assert resultat.avertissements[1]["selecteur_principal"] == "id=ancien-bouton"
    assert resultat.details["etapes"] == 3


def test_tous_les_replis_absents_produisent_une_anomalie() -> None:
    with ServeurFautif("selecteur_absent") as serveur:
        cible = _cible(
            serveur,
            {
                "champ": ("id=ancien", "css=.absent"),
                "bouton": ("id=ancien-bouton", "css=.absent"),
            },
        )
        resultat = runner.executer_scenario(_scenario(), cible=cible)

    assert resultat.conforme is False
    assert len(resultat.anomalies) == 1
    assert resultat.anomalies[0].type == checks.ELEMENT_ABSENT
    assert resultat.avertissements == []
