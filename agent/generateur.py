"""Generation deterministe de scenarios JSON a partir d'une specification Markdown."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from agent.scenarios import ScenarioInvalide, valider_scenario

COMMANDES_ETAPE = {
    "goto",
    "get",
    "post",
    "remplir",
    "cliquer",
    "choisir",
    "attendre_texte",
    "attendre_selecteur",
    "televerser",
}
TYPES_ATTENDU = {
    "status",
    "json_valide",
    "json_champ",
    "texte_visible",
    "score",
    "selecteur_visible",
    "nombre_elements",
    "url_contient",
    "texte_selecteur_contient",
}
ALIAS_ATTENDU = {"statut": "status"}
CLES_ENTETE = {
    "nom",
    "type",
    "base_url",
    "api_url",
    "ui_url",
    "navigation_timeout_ms",
    "attente_timeout_ms",
    "action_timeout_ms",
    "max_duration_ms",
}
CLES_SCENARIO = {"type", "max_duration_ms", "etape", "attendu"}
DEFAUT_TIMEOUTS = {
    "navigation_timeout_ms": 30000,
    "attente_timeout_ms": 15000,
    "action_timeout_ms": 5000,
    "max_duration_ms": 15000,
}
RE_HEADING = re.compile(r"^##\s+(\S+)\s+-\s+(.+)$")
RE_ID = re.compile(r"^[A-Za-z][A-Za-z0-9_-]*$")
RE_NOMBRE = re.compile(r"^(\S+)\s*(>=|=)\s*(\d+)$")
RE_SCORE = re.compile(r"^(\d+)\s*(?:\.\.|-)\s*(\d+)$")


class SpecInvalide(ValueError):
    """Specification Markdown absente ou non conforme au langage de generation."""


def _decouper(contenu: str) -> tuple[str, str]:
    contenu = contenu.strip()
    if not contenu:
        return "", ""
    parties = contenu.split(None, 1)
    commande = parties[0]
    reste = parties[1].strip() if len(parties) == 2 else ""
    if reste.startswith("="):
        reste = reste[1:].strip()
    return commande, reste


def _entier(texte: str, index: int, champ: str) -> int:
    try:
        return int(texte)
    except ValueError as erreur:
        raise SpecInvalide(f"ligne {index} : entier attendu pour {champ}") from erreur


def _valeur(texte: str) -> Any:
    try:
        return json.loads(texte)
    except json.JSONDecodeError:
        return texte


def _cle_valeur(reste: str, index: int) -> tuple[str, str]:
    if " = " not in reste:
        raise SpecInvalide(f"ligne {index} : 'cle = valeur' attendu")
    cle, valeur = reste.split(" = ", 1)
    return cle.strip(), valeur.strip()


def _url(chemin: str, type_scenario: str, entete: dict[str, Any]) -> str:
    remplacements = {
        "base_url": str(entete.get("base_url", "")).rstrip("/"),
        "api_url": str(entete.get("api_url", "")).rstrip("/"),
        "ui_url": str(entete.get("ui_url", "")).rstrip("/"),
    }
    for nom, valeur in remplacements.items():
        chemin = chemin.replace("{" + nom + "}", valeur)
    if chemin.startswith(("http://", "https://")):
        return chemin
    racine = (
        remplacements["api_url"]
        if type_scenario == "api"
        else remplacements["ui_url"] or remplacements["base_url"]
    )
    if not racine:
        raise SpecInvalide(
            f"URL de base absente pour un scenario de type {type_scenario}"
        )
    return racine + "/" + chemin.lstrip("/")


def _etape(contenu: str, index: int, type_scenario: str, entete: dict[str, Any]) -> dict[str, Any]:
    commande, reste = _decouper(contenu)
    if commande not in COMMANDES_ETAPE:
        raise SpecInvalide(f"ligne {index} : etape inconnue {commande!r}")
    if type_scenario == "api" and commande not in {"get", "post"}:
        raise SpecInvalide(
            f"ligne {index} : action {commande!r} interdite dans un scenario api"
        )
    if type_scenario == "ui" and commande in {"get", "post"}:
        raise SpecInvalide(
            f"ligne {index} : action {commande!r} interdite dans un scenario ui"
        )
    if commande in {"goto", "get", "post"}:
        if not reste:
            raise SpecInvalide(f"ligne {index} : URL attendue pour {commande}")
        if commande == "post" and " json=" in reste:
            chemin, json_texte = reste.split(" json=", 1)
            try:
                donnees = json.loads(json_texte)
            except json.JSONDecodeError as erreur:
                raise SpecInvalide(
                    f"ligne {index} : JSON invalide apres 'json=' ({erreur})"
                ) from erreur
            etape: dict[str, Any] = {
                "action": commande,
                "url": _url(chemin.strip(), type_scenario, entete),
                "json": donnees,
            }
        else:
            etape = {"action": commande, "url": _url(reste, type_scenario, entete)}
        etape["timeout_ms"] = int(entete["navigation_timeout_ms"])
        return etape
    if commande == "attendre_texte":
        if not reste:
            raise SpecInvalide(f"ligne {index} : texte attendu")
        return {
            "action": "attendre_texte",
            "texte": reste,
            "timeout_ms": int(entete["attente_timeout_ms"]),
        }
    if commande == "attendre_selecteur":
        if not reste:
            raise SpecInvalide(f"ligne {index} : selecteur attendu")
        return {
            "action": "attendre_selecteur",
            "selecteur": reste,
            "timeout_ms": int(entete["attente_timeout_ms"]),
        }
    if commande in {"remplir", "choisir", "televerser"}:
        cle, valeur = _cle_valeur(reste, index)
        etape = {"action": commande, "selecteur": cle}
        etape["fichier" if commande == "televerser" else "valeur"] = valeur
        etape["timeout_ms"] = int(entete["action_timeout_ms"])
        return etape
    if commande == "cliquer":
        if not reste:
            raise SpecInvalide(f"ligne {index} : selecteur attendu")
        return {
            "action": "cliquer",
            "selecteur": reste,
            "timeout_ms": int(entete["action_timeout_ms"]),
        }
    raise SpecInvalide(f"ligne {index} : etape non prise en charge {commande!r}")


def _attendu(contenu: str, index: int) -> dict[str, Any]:
    type_attendu, reste = _decouper(contenu)
    type_attendu = ALIAS_ATTENDU.get(type_attendu, type_attendu)
    if type_attendu not in TYPES_ATTENDU:
        raise SpecInvalide(f"ligne {index} : attendu inconnu {type_attendu!r}")
    attendu: dict[str, Any] = {"type": type_attendu}
    if type_attendu in {"status", "texte_visible", "selecteur_visible", "url_contient"}:
        if not reste:
            raise SpecInvalide(f"ligne {index} : valeur attendue pour {type_attendu}")
        if type_attendu == "status":
            attendu["valeur"] = _entier(reste, index, "status")
        elif type_attendu == "texte_visible":
            attendu["texte"] = reste
        elif type_attendu == "url_contient":
            attendu["texte"] = reste
        else:
            attendu["selecteur"] = reste
    elif type_attendu == "json_valide":
        if reste:
            raise SpecInvalide(f"ligne {index} : json_valide ne prend pas de valeur")
    elif type_attendu == "json_champ":
        if " ~ " in reste:
            champ, extrait = reste.split(" ~ ", 1)
            attendu["champ"] = champ.strip()
            attendu["contient"] = extrait.strip()
        else:
            champ, valeur = _cle_valeur(reste, index)
            attendu["champ"] = champ
            attendu["valeur"] = _valeur(valeur)
    elif type_attendu == "nombre_elements":
        resultat = RE_NOMBRE.match(reste)
        if resultat is None:
            raise SpecInvalide(f"ligne {index} : 'selecteur >= N' ou 'selecteur = N' attendu")
        attendu["selecteur"] = resultat.group(1)
        attendu["minimum" if resultat.group(2) == ">=" else "egal"] = int(resultat.group(3))
    elif type_attendu == "score":
        resultat = RE_SCORE.match(reste)
        if resultat is None:
            raise SpecInvalide(f"ligne {index} : 'min..max' attendu pour score")
        attendu["min"] = int(resultat.group(1))
        attendu["max"] = int(resultat.group(2))
    elif type_attendu == "texte_selecteur_contient":
        cle, valeur = _cle_valeur(reste, index)
        attendu["selecteur"] = cle
        attendu["texte"] = valeur
    return attendu


def analyser_spec(texte: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Analyse une specification Markdown et renvoie l'entete et les scenarios."""
    entete: dict[str, Any] = dict(DEFAUT_TIMEOUTS)
    scenarios: list[dict[str, Any]] = []
    courant: dict[str, Any] | None = None
    for index, brute in enumerate(texte.splitlines(), start=1):
        ligne = brute.strip()
        if not ligne or ligne.startswith("# ") or ligne.startswith("<!--"):
            continue
        resultat_heading = RE_HEADING.match(ligne)
        if resultat_heading:
            identifiant = resultat_heading.group(1)
            if RE_ID.fullmatch(identifiant) is None:
                raise SpecInvalide(
                    f"ligne {index} : identifiant invalide {identifiant!r}"
                )
            courant = {
                "id": identifiant,
                "nom": resultat_heading.group(2).strip(),
                "type": str(entete.get("type", "ui")),
                "max_duration_ms": int(entete["max_duration_ms"]),
                "etapes": [],
                "attendus": [],
            }
            scenarios.append(courant)
            continue
        if not ligne.startswith("- "):
            raise SpecInvalide(
                f"ligne {index} : ligne non reconnue ; utiliser '- cle: valeur'"
            )
        contenu = ligne[2:].strip()
        if ":" not in contenu:
            raise SpecInvalide(f"ligne {index} : 'cle: valeur' attendu")
        cle, valeur = contenu.split(":", 1)
        cle = cle.strip()
        valeur = valeur.strip()
        if courant is None:
            if cle not in CLES_ENTETE:
                raise SpecInvalide(f"ligne {index} : cle d'entete inconnue {cle!r}")
            if cle == "type":
                if valeur not in {"api", "ui"}:
                    raise SpecInvalide(f"ligne {index} : type api ou ui attendu")
                entete[cle] = valeur
            elif cle in {
                "navigation_timeout_ms",
                "attente_timeout_ms",
                "action_timeout_ms",
                "max_duration_ms",
            }:
                entete[cle] = _entier(valeur, index, cle)
            else:
                entete[cle] = valeur
            continue
        if cle not in CLES_SCENARIO:
            raise SpecInvalide(f"ligne {index} : cle de scenario inconnue {cle!r}")
        if cle == "type":
            if valeur not in {"api", "ui"}:
                raise SpecInvalide(f"ligne {index} : type api ou ui attendu")
            courant["type"] = valeur
        elif cle == "max_duration_ms":
            courant["max_duration_ms"] = _entier(valeur, index, cle)
        elif cle == "etape":
            courant["etapes"].append(_etape(valeur, index, str(courant["type"]), entete))
        elif cle == "attendu":
            courant["attendus"].append(_attendu(valeur, index))

    if not scenarios:
        raise SpecInvalide("aucun scenario '## ID - nom' dans la specification")
    for scenario in scenarios:
        if not scenario["etapes"]:
            raise SpecInvalide(f"scenario {scenario['id']} : aucune etape")
        if not scenario["attendus"]:
            raise SpecInvalide(f"scenario {scenario['id']} : aucun attendu")
        try:
            valider_scenario(scenario)
        except ScenarioInvalide as erreur:
            raise SpecInvalide(f"scenario {scenario['id']} : {erreur}") from erreur
    identifiants = [str(scenario["id"]) for scenario in scenarios]
    doublons = sorted({identifiant for identifiant in identifiants if identifiants.count(identifiant) > 1})
    if doublons:
        raise SpecInvalide("identifiants dupliques : " + ", ".join(doublons))
    return entete, scenarios


def charger_spec(chemin: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    try:
        texte = chemin.read_text(encoding="utf-8")
    except OSError as erreur:
        raise SpecInvalide(f"specification illisible : {chemin} ({erreur})") from erreur
    return analyser_spec(texte)


def generer(spec: Path, sortie: Path, force: bool = False) -> list[Path]:
    """Genere un fichier JSON par scenario, apres validation complete."""
    _, scenarios = charger_spec(spec)
    if sortie.exists() and any(sortie.glob("*.json")) and not force:
        raise SpecInvalide(
            f"le dossier {sortie} contient deja des scenarios ; utiliser --force"
        )
    sortie.mkdir(parents=True, exist_ok=True)
    chemins: list[Path] = []
    for index, scenario in enumerate(scenarios, start=1):
        chemin = sortie / f"{index:02d}-{scenario['id'].lower()}.json"
        chemin.write_text(
            json.dumps(scenario, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        chemins.append(chemin)
    return chemins
