"""Chargement et validation des cibles declarees dans cibles/<nom>.json."""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import jsonschema

from agent import config
from agent.scenarios import charger_scenarios


class CibleInvalide(ValueError):
    """Cible absente, illisible ou non conforme au schema."""


@dataclass(frozen=True)
class ChampAuthentification:
    variable: str
    selecteurs: tuple[str, ...]


@dataclass(frozen=True)
class Authentification:
    url: str
    identifiant: ChampAuthentification
    mot_de_passe: ChampAuthentification
    valider: tuple[str, ...]
    succes_url_contient: str | None = None
    succes_texte: str | None = None
    succes_selecteurs: tuple[str, ...] = ()
    stockage_session: str | None = None

    def variables_manquantes(self) -> list[str]:
        return [
            champ.variable
            for champ in (self.identifiant, self.mot_de_passe)
            if not os.environ.get(champ.variable)
        ]

    def valeurs_secretes(self) -> list[str]:
        valeurs = []
        for champ in (self.identifiant, self.mot_de_passe):
            valeur = os.environ.get(champ.variable)
            if valeur:
                valeurs.append(valeur)
        return valeurs


@dataclass(frozen=True)
class Cible:
    nom: str
    description: str
    base_url: str
    api_url: str
    ui_url: str
    ignore_https_errors: bool
    dossier_cible: Path | None
    seuils: dict[str, int] = field(default_factory=dict)
    authentification: Authentification | None = None
    selecteurs: dict[str, tuple[str, ...]] = field(default_factory=dict)
    vocabulaire_erreur: tuple[str, ...] = ()
    scenarios_dir: Path = Path(".")
    version_url: str | None = None
    version_champ: str | None = None
    chemin: Path | None = None

    def selecteurs_de(self, nom_ou_selecteur: str | list[str]) -> tuple[str, ...]:
        """Resout un selecteur nomme (@nom) ou une liste explicite avec replis."""
        if isinstance(nom_ou_selecteur, list):
            return tuple(nom_ou_selecteur)
        if nom_ou_selecteur.startswith("@"):
            nom = nom_ou_selecteur[1:]
            if nom not in self.selecteurs:
                raise CibleInvalide(
                    f"selecteur nomme inconnu pour {self.nom!r} : {nom!r}"
                )
            return self.selecteurs[nom]
        return (nom_ou_selecteur,)

    def scenario_ids(self) -> list[str]:
        return [str(scenario["id"]) for scenario in charger_scenarios(self.scenarios_dir)]

    def urls_secrets_manquants(self) -> list[str]:
        if self.authentification is None:
            return []
        return self.authentification.variables_manquantes()


_VARIABLE = re.compile(r"\$\{([A-Z][A-Z0-9_]*)\}")
_DEFAUTS_ENV = {"SENTIMENT_APP_DIR": str(config.SENTIMENT_APP_DIR)}


def _chemin_schema(nom: str) -> Path:
    candidats = [
        config.SCHEMAS_DIR / nom,
        config.ROOT / "schemas" / nom,
        Path.cwd() / "schemas" / nom,
        Path(__file__).resolve().parents[1] / "schemas" / nom,
    ]
    for candidat in candidats:
        if candidat.is_file():
            return candidat
    raise CibleInvalide(f"schema introuvable : {nom}")


def _expandre(valeur: str) -> str:
    def remplacer(correspondance: re.Match[str]) -> str:
        nom = correspondance.group(1)
        remplacement = os.environ.get(nom, _DEFAUTS_ENV.get(nom))
        if remplacement is None:
            raise CibleInvalide(f"variable d'environnement absente : {nom}")
        return remplacement

    return _VARIABLE.sub(remplacer, valeur)


def _chemin_cible(nom: str, dossier: Path | None = None) -> Path:
    racine = dossier or config.CIBLES_DIR
    plats = racine / f"{nom}.json"
    if plats.is_file():
        return plats
    dossier_cible = racine / nom / "cible.json"
    if dossier_cible.is_file():
        return dossier_cible
    raise CibleInvalide(f"cible inconnue : {nom!r} dans {racine}")


def lister_cibles(dossier: Path | None = None) -> list[str]:
    """Liste les cibles declarees, triees et sans doublon."""
    racine = dossier or config.CIBLES_DIR
    noms = {chemin.stem for chemin in racine.glob("*.json")}
    noms.update(
        chemin.parent.name
        for chemin in racine.glob("*/cible.json")
        if chemin.is_file()
    )
    return sorted(noms)


def _valider_schema(data: Any) -> dict[str, Any]:
    schema = json.loads(_chemin_schema("cible.schema.json").read_text(encoding="utf-8"))
    try:
        jsonschema.validate(data, schema)
    except jsonschema.ValidationError as erreur:
        chemin = ".".join(str(partie) for partie in erreur.absolute_path)
        raise CibleInvalide(
            f"cible non conforme au schema ({chemin or 'racine'}) : {erreur.message}"
        ) from erreur
    if not isinstance(data, dict):
        raise CibleInvalide("une cible doit etre un objet JSON")
    return data


def _auth_depuis_json(data: dict[str, Any] | None) -> Authentification | None:
    if not data:
        return None
    succes = data.get("succes") or {}

    def champ(cle: str) -> ChampAuthentification:
        valeur = data[cle]
        return ChampAuthentification(
            variable=str(valeur["variable"]),
            selecteurs=tuple(str(item) for item in valeur["selecteurs"]),
        )

    return Authentification(
        url=str(data["url"]),
        identifiant=champ("identifiant"),
        mot_de_passe=champ("mot_de_passe"),
        valider=tuple(str(item) for item in data["valider"]["selecteurs"]),
        succes_url_contient=succes.get("url_contient"),
        succes_texte=succes.get("texte"),
        succes_selecteurs=tuple(str(item) for item in succes.get("selecteurs", [])),
        stockage_session=data.get("stockage_session"),
    )


def cible_depuis_dict(data: Any, chemin: Path | None = None) -> Cible:
    """Construit une cible validee depuis un objet JSON."""
    valide = _valider_schema(data)
    dossier = valide.get("dossier_cible")
    dossier_cible = Path(_expandre(str(dossier))) if dossier else None
    scenarios = str(valide["scenarios_dir"])
    scenarios_dir = Path(_expandre(scenarios))
    if not scenarios_dir.is_absolute():
        racine = chemin.parent if chemin is not None else config.CIBLES_DIR
        scenarios_dir = racine / scenarios_dir
    seuils_defaut = {
        "api_ms": config.API_LATENCY_THRESHOLD_MS,
        "ui_ms": config.UI_LATENCY_THRESHOLD_MS,
        "navigation_ms": config.NAVIGATION_TIMEOUT_MS,
        "action_ms": config.ACTION_TIMEOUT_MS,
        "lot_ms": config.LOT_TIMEOUT_MS,
    }
    seuils_defaut.update(
        {cle: int(valeur) for cle, valeur in (valide.get("seuils") or {}).items()}
    )
    selecteurs = {
        str(nom): tuple(str(item) for item in valeurs)
        for nom, valeurs in (valide.get("selecteurs") or {}).items()
    }
    return Cible(
        nom=str(valide["nom"]),
        description=str(valide.get("description", "")),
        base_url=_expandre(str(valide["base_url"])),
        api_url=_expandre(str(valide.get("api_url") or valide["base_url"])),
        ui_url=_expandre(str(valide.get("ui_url") or valide["base_url"])),
        ignore_https_errors=bool(valide.get("ignore_https_errors", False)),
        dossier_cible=dossier_cible,
        seuils=seuils_defaut,
        authentification=_auth_depuis_json(valide.get("authentification")),
        selecteurs=selecteurs,
        vocabulaire_erreur=tuple(
            str(item) for item in (valide.get("vocabulaire_erreur") or [])
        ),
        scenarios_dir=scenarios_dir.resolve(),
        version_url=valide.get("version_url"),
        version_champ=valide.get("version_champ"),
        chemin=chemin,
    )


def charger_cible(nom: str, dossier: Path | None = None) -> Cible:
    chemin = _chemin_cible(nom, dossier)
    try:
        data = json.loads(chemin.read_text(encoding="utf-8"))
    except json.JSONDecodeError as erreur:
        raise CibleInvalide(f"{chemin} : JSON invalide ({erreur})") from erreur
    cible = cible_depuis_dict(data, chemin)
    if cible.nom != nom:
        raise CibleInvalide(
            f"{chemin} : nom {cible.nom!r} different du nom de fichier {nom!r}"
        )
    return cible


def charger_toutes_cibles(dossier: Path | None = None) -> dict[str, Cible]:
    return {nom: charger_cible(nom, dossier) for nom in lister_cibles(dossier)}
