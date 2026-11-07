"""Execution des scenarios, chronometrage et collecte des anomalies."""
from __future__ import annotations

import json
import math
import os
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from agent import checks, config, latence, selecteurs
from agent.browser import Navigateur
from agent.scenarios import valider_scenario
from agent.targets import Authentification, Cible


class AuthentificationIndisponible(RuntimeError):
    """Les variables d'environnement necessaires a la cible sont absentes."""

    def __init__(self, variables: list[str]) -> None:
        super().__init__(
            "authentification impossible : variables d'environnement absentes "
            + ", ".join(variables)
        )
        self.variables = variables


@dataclass
class ResultatScenario:
    """Resultat d'un scenario, conforme ou porteur d'anomalies."""

    scenario_id: str
    nom: str
    type: str
    conforme: bool
    anomalies: list[checks.Anomalie] = field(default_factory=list)
    avertissements: list[dict[str, str]] = field(default_factory=list)
    duree_ms: int = 0
    capture: str | None = None
    details: dict[str, Any] = field(default_factory=dict)

    def vers_dict(self) -> dict[str, Any]:
        return {
            "id": self.scenario_id,
            "nom": self.nom,
            "type": self.type,
            "conforme": self.conforme,
            "duree_ms": self.duree_ms,
            "capture": self.capture,
            "avertissements": self.avertissements,
            "anomalies": [
                {
                    "type": anomalie.type,
                    "message": anomalie.message,
                    "details": anomalie.details,
                }
                for anomalie in self.anomalies
            ],
            "details": self.details,
        }


def _timeout(etape: dict[str, Any], defaut: int) -> int:
    valeur = etape.get("timeout_ms")
    if isinstance(valeur, int) and valeur > 0:
        return valeur
    return defaut


def _cible_heritee(
    api_url: str | None,
    ui_url: str | None,
    dossier_cible: Path | None,
) -> Cible:
    return Cible(
        nom="cible-heritee",
        description="Cible construite depuis les anciens arguments du runner.",
        base_url=ui_url or config.DEFAULT_UI_URL,
        api_url=api_url or config.DEFAULT_API_URL,
        ui_url=ui_url or config.DEFAULT_UI_URL,
        ignore_https_errors=False,
        dossier_cible=dossier_cible or config.SENTIMENT_APP_DIR,
        seuils={
            "api_ms": config.API_LATENCY_THRESHOLD_MS,
            "ui_ms": config.UI_LATENCY_THRESHOLD_MS,
            "navigation_ms": config.NAVIGATION_TIMEOUT_MS,
            "action_ms": config.ACTION_TIMEOUT_MS,
            "lot_ms": config.LOT_TIMEOUT_MS,
        },
        scenarios_dir=config.CIBLES_DIR / "sentiment-app" / "scenarios",
    )


def _remplacer_url(url: str, cible: Cible) -> str:
    remplacee = (
        url.replace("{api_url}", cible.api_url)
        .replace("{ui_url}", cible.ui_url)
        .replace("{base_url}", cible.base_url)
    )
    if remplacee.startswith(("http://", "https://")):
        return remplacee
    return urljoin(cible.ui_url, remplacee)


def _resoudre_fichier(fichier: str, dossier_cible: Path | None) -> Path:
    chemin = Path(fichier)
    if chemin.is_absolute():
        return chemin
    return (dossier_cible or Path.cwd()) / chemin


def _candidats(cible: Cible, valeur: Any) -> tuple[str, ...]:
    if isinstance(valeur, list):
        return tuple(str(item) for item in valeur)
    if not isinstance(valeur, str) or not valeur:
        raise ValueError("selecteur vide")
    return cible.selecteurs_de(valeur)


def _ajouter_avertissement(
    avertissements: list[dict[str, str]],
    resolu: selecteurs.SelecteurResolu,
) -> None:
    if resolu.avertissement is not None:
        avertissements.append(resolu.avertissement)


def _dernier_texte_attendu(scenario: dict[str, Any]) -> str:
    for etape in reversed(scenario["etapes"]):
        if etape.get("action") == "attendre_texte":
            return str(etape.get("texte", "resultat"))
    for attendu in scenario["attendus"]:
        if attendu.get("type") in {"texte_visible", "texte_selecteur_contient"}:
            return str(attendu.get("texte", "resultat"))
    return "resultat"


def _executer_api(
    scenario: dict[str, Any], cible: Cible
) -> tuple[list[checks.Anomalie], dict[str, Any]]:
    anomalies: list[checks.Anomalie] = []
    details: dict[str, Any] = {"etapes": 0}
    statut = 0
    corps = ""

    for etape in scenario["etapes"]:
        url = (
            str(etape["url"])
            .replace("{api_url}", cible.api_url)
            .replace("{ui_url}", cible.ui_url)
            .replace("{base_url}", cible.base_url)
        )
        if not url.startswith(("http://", "https://")):
            url = urljoin(cible.api_url, url)
        action = etape["action"]
        try:
            if action == "get":
                with urllib.request.urlopen(url, timeout=30) as reponse:
                    statut = int(reponse.status)
                    corps = reponse.read().decode("utf-8", errors="replace")
            elif action == "post":
                charge = json.dumps(etape.get("json", {})).encode("utf-8")
                requete = urllib.request.Request(
                    url,
                    data=charge,
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(requete, timeout=30) as reponse:
                    statut = int(reponse.status)
                    corps = reponse.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as erreur:
            statut = int(erreur.code)
            corps = erreur.read().decode("utf-8", errors="replace")
        except urllib.error.URLError as erreur:
            anomalies.append(
                checks.Anomalie(
                    checks.ERREUR_HTTP,
                    f"API injoignable : {erreur.reason}",
                    {"url": url},
                )
            )
            details["erreur"] = str(erreur)
            return anomalies, details
        details["etapes"] += 1

    details["statut"] = statut
    details["corps"] = corps[:500]
    data, anomalie_json = checks.verifier_json(corps)
    if anomalie_json is not None:
        anomalies.append(anomalie_json)
    details["json"] = data
    json_signale = anomalie_json is not None

    for attendu in scenario["attendus"]:
        type_attendu = attendu["type"]
        if type_attendu == "status":
            anomalies.extend(checks.verifier_statut(statut, int(attendu["valeur"])))
        elif type_attendu in {"json_valide", "json_champ"}:
            if data is None:
                if not json_signale:
                    anomalies.append(
                        checks.Anomalie(
                            checks.CONTENU_INATTENDU,
                            "JSON absent ou invalide",
                            {"corps": corps[:200]},
                        )
                    )
                    json_signale = True
                continue
            if type_attendu == "json_champ":
                anomalies.extend(
                    checks.verifier_champ_json(
                        data,
                        str(attendu["champ"]),
                        attendu.get("valeur"),
                        attendu.get("contient"),
                    )
                )
    return anomalies, details


def _contenu_ou_vide(navigateur: Navigateur) -> str:
    try:
        return navigateur.contenu()
    except Exception:  # noqa: BLE001 - la page peut etre en cours de navigation
        return ""


def _url_auth(cible: Cible, auth: Authentification) -> str:
    url = (
        auth.url.replace("{api_url}", cible.api_url)
        .replace("{ui_url}", cible.ui_url)
        .replace("{base_url}", cible.base_url)
    )
    if url.startswith(("http://", "https://")):
        return url
    return urljoin(cible.ui_url, url)


def _stockage_session(cible: Cible, auth: Authentification) -> Path | None:
    if not auth.stockage_session:
        return None
    chemin = Path(auth.stockage_session)
    if chemin.is_absolute():
        return chemin
    racine = cible.chemin.parent if cible.chemin is not None else Path.cwd()
    return racine / chemin


def _authentifier(
    navigateur: Navigateur,
    cible: Cible,
    auth: Authentification,
    timeout_ms: int,
) -> list[dict[str, str]]:
    manquantes = auth.variables_manquantes()
    if manquantes:
        raise AuthentificationIndisponible(manquantes)
    page = navigateur.page
    if page is None:
        raise RuntimeError("navigateur non ouvert")
    avertissements: list[dict[str, str]] = []
    navigateur.ouvrir(_url_auth(cible, auth), timeout_ms)
    identifiant = os.environ[auth.identifiant.variable]
    mot_de_passe = os.environ[auth.mot_de_passe.variable]
    resolu = selecteurs.remplir(
        page, auth.identifiant.selecteurs, identifiant, timeout_ms
    )
    _ajouter_avertissement(avertissements, resolu)
    resolu = selecteurs.remplir(
        page, auth.mot_de_passe.selecteurs, mot_de_passe, timeout_ms
    )
    _ajouter_avertissement(avertissements, resolu)
    resolu = selecteurs.cliquer(page, auth.valider, timeout_ms)
    _ajouter_avertissement(avertissements, resolu)

    if auth.succes_url_contient:
        page.wait_for_url(
            re.compile(re.escape(auth.succes_url_contient)),
            timeout=timeout_ms,
        )
    if auth.succes_selecteurs:
        selecteurs.resoudre(page, auth.succes_selecteurs, timeout_ms, etat="visible")
    if auth.succes_texte:
        page.get_by_text(auth.succes_texte, exact=False).first.wait_for(
            state="visible", timeout=timeout_ms
        )
    if not auth.succes_url_contient and not auth.succes_selecteurs and not auth.succes_texte:
        page.wait_for_load_state("domcontentloaded", timeout=timeout_ms)

    stockage = _stockage_session(cible, auth)
    if stockage is not None:
        navigateur.sauvegarder_session(stockage)
    return avertissements


def _verifier_attendus_ui(
    navigateur: Navigateur,
    cible: Cible,
    scenario: dict[str, Any],
    avertissements: list[dict[str, str]],
    timeout_ms: int,
) -> list[checks.Anomalie]:
    page = navigateur.page
    if page is None:
        raise RuntimeError("navigateur non ouvert")
    anomalies: list[checks.Anomalie] = []
    texte_page = ""
    for attendu in scenario["attendus"]:
        type_attendu = attendu["type"]
        if type_attendu == "texte_visible":
            if not texte_page:
                texte_page = navigateur.texte()
            anomalies.extend(checks.verifier_texte(texte_page, str(attendu["texte"])))
        elif type_attendu == "score":
            if not texte_page:
                texte_page = navigateur.texte()
            anomalies.extend(
                checks.verifier_score(
                    texte_page, int(attendu["min"]), int(attendu["max"])
                )
            )
        elif type_attendu == "url_contient":
            anomalies.extend(
                checks.verifier_url(navigateur.url(), str(attendu["texte"]))
            )
        elif type_attendu == "selecteur_visible":
            resolu = selecteurs.resoudre(
                page, _candidats(cible, attendu["selecteur"]), timeout_ms, "visible"
            )
            _ajouter_avertissement(avertissements, resolu)
        elif type_attendu == "nombre_elements":
            resolu = selecteurs.nombre(
                page, _candidats(cible, attendu["selecteur"]), timeout_ms
            )
            _ajouter_avertissement(avertissements, resolu)
            observe = resolu.locator.count()
            anomalies.extend(
                checks.verifier_nombre(
                    observe,
                    int(attendu["egal"]) if "egal" in attendu else None,
                    int(attendu["minimum"]) if "minimum" in attendu else None,
                )
            )
        elif type_attendu == "texte_selecteur_contient":
            contenu, resolu = selecteurs.texte(
                page, _candidats(cible, attendu["selecteur"]), timeout_ms
            )
            _ajouter_avertissement(avertissements, resolu)
            anomalies.extend(checks.verifier_texte(contenu, str(attendu["texte"])))
        elif type_attendu == "somme_egale":
            resolu = selecteurs.nombre(
                page, _candidats(cible, attendu["selecteur_elements"]), timeout_ms
            )
            _ajouter_avertissement(avertissements, resolu)
            valeurs: list[float] = []
            for element in resolu.locator.all():
                try:
                    valeurs.append(float(element.inner_text(timeout=timeout_ms)))
                except (ValueError, PlaywrightTimeoutError):
                    continue
            somme_observee = math.fsum(valeurs)
            attendu_somme = float(attendu["egal"])
            tolerance = float(attendu.get("tolerance", 0))
            if abs(somme_observee - attendu_somme) > tolerance:
                anomalies.append(
                    checks.Anomalie(
                        checks.CONTENU_INATTENDU,
                        f"somme {somme_observee} differente de {attendu_somme} "
                        f"(tolerance {tolerance})",
                        {"observe": somme_observee, "attendu": attendu_somme},
                    )
                )
    return anomalies


def _capturer(navigateur: Navigateur, capture_path: Path | None) -> str | None:
    if capture_path is None:
        return None
    navigateur.capture(capture_path)
    return str(capture_path)


def _executer_ui(
    scenario: dict[str, Any],
    cible: Cible,
    capture_path: Path | None,
) -> tuple[
    list[checks.Anomalie],
    list[dict[str, str]],
    dict[str, Any],
    str | None,
]:
    anomalies: list[checks.Anomalie] = []
    avertissements: list[dict[str, str]] = []
    details: dict[str, Any] = {"etapes": 0}
    capture: str | None = None
    auth_echouee = False
    stockage = (
        _stockage_session(cible, cible.authentification)
        if cible.authentification is not None
        else None
    )

    with Navigateur(
        ignore_https_errors=cible.ignore_https_errors,
        stockage_session=stockage,
    ) as navigateur:
        page = navigateur.page
        if page is None:
            raise RuntimeError("navigateur non ouvert")
        try:
            if cible.authentification is not None:
                avertissements.extend(
                    _authentifier(
                        navigateur,
                        cible,
                        cible.authentification,
                        cible.seuils["navigation_ms"],
                    )
                )
            for etape in scenario["etapes"]:
                action = etape["action"]
                timeout = _timeout(etape, cible.seuils["action_ms"])
                if action == "goto":
                    navigateur.ouvrir(
                        _remplacer_url(str(etape["url"]), cible),
                        _timeout(etape, cible.seuils["navigation_ms"]),
                    )
                elif action == "remplir":
                    resolu = selecteurs.remplir(
                        page,
                        _candidats(cible, etape["selecteur"]),
                        str(etape["valeur"]),
                        timeout,
                    )
                    _ajouter_avertissement(avertissements, resolu)
                elif action == "cliquer":
                    if "selecteur" in etape:
                        candidats = _candidats(cible, etape["selecteur"])
                    else:
                        candidats = (f"role={etape['role']}|{etape['nom']}",)
                    resolu = selecteurs.cliquer(page, candidats, timeout)
                    _ajouter_avertissement(avertissements, resolu)
                elif action == "choisir":
                    resolu = selecteurs.choisir(
                        page,
                        _candidats(cible, etape["selecteur"]),
                        str(etape["valeur"]),
                        timeout,
                    )
                    _ajouter_avertissement(avertissements, resolu)
                elif action == "attendre_texte":
                    page.get_by_text(str(etape["texte"]), exact=False).first.wait_for(
                        state="visible", timeout=timeout
                    )
                elif action == "attendre_selecteur":
                    resolu = selecteurs.resoudre(
                        page,
                        _candidats(cible, etape["selecteur"]),
                        timeout,
                        etat="visible",
                    )
                    _ajouter_avertissement(avertissements, resolu)
                elif action == "televerser":
                    chemin = _resoudre_fichier(
                        str(etape["fichier"]), cible.dossier_cible
                    )
                    if not chemin.is_file():
                        anomalies.append(
                            checks.Anomalie(
                                checks.CONTENU_INATTENDU,
                                f"fichier absent : {chemin}",
                                {"fichier": str(chemin)},
                            )
                        )
                        details["erreur"] = "fichier absent"
                        break
                    resolu = selecteurs.televerser(
                        page,
                        _candidats(cible, etape["selecteur"]),
                        str(chemin),
                        timeout,
                    )
                    _ajouter_avertissement(avertissements, resolu)
                details["etapes"] += 1

            if not anomalies:
                anomalies.extend(
                    _verifier_attendus_ui(
                        navigateur,
                        cible,
                        scenario,
                        avertissements,
                        cible.seuils["action_ms"],
                    )
                )
        except AuthentificationIndisponible as erreur:
            auth_echouee = True
            anomalies.append(
                checks.Anomalie(
                    checks.AUTHENTIFICATION_REQUISE,
                    str(erreur),
                    {"variables": erreur.variables, "non_execute": True},
                )
            )
            details["non_execute"] = True
            details["erreur"] = str(erreur)
        except (PlaywrightTimeoutError, selecteurs.TousSelecteursAbsents) as erreur:
            contenu = _contenu_ou_vide(navigateur)
            anomalies.append(
                checks.classer_echec_page(
                    contenu,
                    _dernier_texte_attendu(scenario),
                    cible.vocabulaire_erreur,
                )
            )
            details["erreur"] = str(erreur).splitlines()[0] if str(erreur) else "timeout"
        except Exception as erreur:  # noqa: BLE001
            contenu = _contenu_ou_vide(navigateur)
            anomalies.append(
                checks.classer_echec_page(
                    contenu,
                    _dernier_texte_attendu(scenario),
                    cible.vocabulaire_erreur,
                )
            )
            details["erreur"] = f"{type(erreur).__name__}: {erreur}"

        try:
            details["url_finale"] = navigateur.url()
        except Exception:  # noqa: BLE001 - navigateur deja ferme
            details["url_finale"] = ""
        if not anomalies:
            details["texte"] = navigateur.texte()[:1000]
        if not auth_echouee:
            try:
                capture = _capturer(navigateur, capture_path)
            except Exception as erreur:  # noqa: BLE001
                details["capture_erreur"] = f"{type(erreur).__name__}: {erreur}"

    return anomalies, avertissements, details, capture


def executer_scenario(
    scenario: dict[str, Any],
    cible: Cible | None = None,
    api_url: str | None = None,
    ui_url: str | None = None,
    capture_path: Path | None = None,
    dossier_cible: Path | None = None,
    reference_latence: latence.ReferenceLatence | None = None,
    actif_relatif: bool | None = None,
) -> ResultatScenario:
    """Execute un scenario et renvoie son resultat, sans lever d'exception de test."""
    scenario = valider_scenario(scenario)
    cible_execution = cible or _cible_heritee(api_url, ui_url, dossier_cible)
    type_scenario = str(scenario["type"])
    debut = time.perf_counter()

    avertissements: list[dict[str, str]] = []
    if type_scenario == "api":
        anomalies, details = _executer_api(scenario, cible_execution)
        capture = None
    else:
        anomalies, avertissements, details, capture = _executer_ui(
            scenario,
            cible_execution,
            capture_path,
        )

    duree_ms = int((time.perf_counter() - debut) * 1000)
    seuil = latence.seuil_latence(
        type_scenario, reference_latence, actif=actif_relatif
    )
    if reference_latence is None and not actif_relatif:
        seuil = cible_execution.seuils["api_ms" if type_scenario == "api" else "ui_ms"]
    max_duree = scenario.get("max_duration_ms")
    if isinstance(max_duree, int):
        seuil = min(seuil, max_duree)
    if not anomalies:
        anomalies.extend(checks.verifier_duree(duree_ms, seuil))
    details["duree_ms"] = duree_ms
    details["cible"] = cible_execution.nom

    return ResultatScenario(
        scenario_id=str(scenario["id"]),
        nom=str(scenario["nom"]),
        type=type_scenario,
        conforme=not anomalies,
        anomalies=anomalies,
        avertissements=avertissements,
        duree_ms=duree_ms,
        capture=capture,
        details=details,
    )
