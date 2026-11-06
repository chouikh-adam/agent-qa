"""Chargement et validation des scenarios JSON."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, cast

ACTIONS_API = {"get", "post"}
ACTIONS_UI = {"goto", "remplir", "cliquer", "attendre_texte", "televerser"}
TYPES_ATTENDUS = {"status", "json_valide", "json_champ", "texte_visible", "score"}


class ScenarioInvalide(ValueError):
    """Scenario JSON absent, illisible ou non conforme au contrat."""


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise ScenarioInvalide(message)


def _valider_etape(etape: Any, index: int, actions: set[str]) -> None:
    _exiger(isinstance(etape, dict), f"etape {index} : objet JSON attendu")
    action = etape.get("action")
    _exiger(action in actions, f"etape {index} : action {action!r} inconnue")
    if action in {"get", "post", "goto"}:
        _exiger(
            isinstance(etape.get("url"), str) and bool(etape["url"]),
            f"etape {index} : url non vide attendue",
        )
    if action in {"remplir", "televerser"}:
        _exiger(
            isinstance(etape.get("selecteur"), str) and bool(etape["selecteur"]),
            f"etape {index} : selecteur non vide attendu",
        )
    if action == "remplir":
        _exiger("valeur" in etape, f"etape {index} : valeur attendue")
    if action == "televerser":
        _exiger(
            isinstance(etape.get("fichier"), str) and bool(etape["fichier"]),
            f"etape {index} : fichier non vide attendu",
        )
    if action == "cliquer":
        _exiger(
            isinstance(etape.get("role"), str) and bool(etape["role"]),
            f"etape {index} : role non vide attendu",
        )
        _exiger(
            isinstance(etape.get("nom"), str) and bool(etape["nom"]),
            f"etape {index} : nom non vide attendu",
        )
    if action == "attendre_texte":
        _exiger(
            isinstance(etape.get("texte"), str) and bool(etape["texte"]),
            f"etape {index} : texte non vide attendu",
        )


def _valider_attendu(attendu: Any, index: int) -> None:
    _exiger(isinstance(attendu, dict), f"attendu {index} : objet JSON attendu")
    type_attendu = attendu.get("type")
    _exiger(
        type_attendu in TYPES_ATTENDUS,
        f"attendu {index} : type {type_attendu!r} inconnu",
    )
    if type_attendu == "status":
        _exiger(
            isinstance(attendu.get("valeur"), int),
            f"attendu {index} : statut entier attendu",
        )
    if type_attendu == "json_champ":
        _exiger(
            isinstance(attendu.get("champ"), str) and bool(attendu["champ"]),
            f"attendu {index} : champ non vide attendu",
        )
        _exiger(
            "valeur" in attendu or "contient" in attendu,
            f"attendu {index} : valeur ou contient attendu",
        )
    if type_attendu == "texte_visible":
        _exiger(
            isinstance(attendu.get("texte"), str) and bool(attendu["texte"]),
            f"attendu {index} : texte non vide attendu",
        )
    if type_attendu == "score":
        minimum = attendu.get("min")
        maximum = attendu.get("max")
        _exiger(
            isinstance(minimum, int) and isinstance(maximum, int),
            f"attendu {index} : min et max entiers attendus",
        )
        _exiger(
            0 <= minimum <= maximum <= 100,
            f"attendu {index} : 0 <= min <= max <= 100 attendu",
        )


def valider_scenario(data: Any) -> dict[str, Any]:
    """Valide un scenario et le renvoie tel quel."""
    _exiger(isinstance(data, dict), "un scenario doit etre un objet JSON")
    scenario = cast(dict[str, Any], data)
    for cle in ["id", "nom", "type", "etapes", "attendus"]:
        _exiger(cle in scenario, f"cle {cle!r} absente")
    _exiger(
        isinstance(scenario["id"], str) and bool(scenario["id"].strip()),
        "id non vide attendu",
    )
    _exiger(
        isinstance(scenario["nom"], str) and bool(scenario["nom"].strip()),
        "nom non vide attendu",
    )
    type_scenario = scenario["type"]
    _exiger(type_scenario in {"api", "ui"}, f"type {type_scenario!r} inconnu")
    etapes = scenario["etapes"]
    _exiger(isinstance(etapes, list) and bool(etapes), "etapes non vide attendu")
    actions = ACTIONS_API if type_scenario == "api" else ACTIONS_UI
    for index, etape in enumerate(etapes):
        _valider_etape(etape, index, actions)
    attendus = scenario["attendus"]
    _exiger(isinstance(attendus, list) and bool(attendus), "attendus non vide attendu")
    for index, attendu in enumerate(attendus):
        _valider_attendu(attendu, index)
    max_duree = scenario.get("max_duration_ms")
    if max_duree is not None:
        _exiger(
            isinstance(max_duree, int) and max_duree > 0,
            "max_duration_ms doit etre un entier positif",
        )
    return scenario


def charger_scenario(chemin: Path) -> dict[str, Any]:
    """Charge un fichier JSON et le valide."""
    try:
        data = json.loads(chemin.read_text(encoding="utf-8"))
    except json.JSONDecodeError as erreur:
        raise ScenarioInvalide(f"{chemin.name} : JSON invalide ({erreur})") from erreur
    return valider_scenario(data)


def charger_scenarios(dossier: Path) -> list[dict[str, Any]]:
    """Charge tous les scenarios d'un dossier, dans l'ordre des noms de fichiers."""
    chemins = sorted(dossier.glob("*.json"))
    _exiger(bool(chemins), f"aucun scenario JSON dans {dossier}")
    scenarios = [charger_scenario(chemin) for chemin in chemins]
    ids = [str(scenario["id"]) for scenario in scenarios]
    doublons = sorted({identifiant for identifiant in ids if ids.count(identifiant) > 1})
    _exiger(not doublons, "identifiants dupliques : " + ", ".join(doublons))
    return scenarios
