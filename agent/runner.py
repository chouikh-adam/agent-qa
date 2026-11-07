"""Execution des scenarios, chronometrage et collecte des anomalies."""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from agent import checks, config, latence
from agent.browser import Navigateur
from agent.scenarios import valider_scenario


@dataclass
class ResultatScenario:
    """Resultat d'un scenario, conforme ou porteur d'anomalies."""

    scenario_id: str
    nom: str
    type: str
    conforme: bool
    anomalies: list[checks.Anomalie] = field(default_factory=list)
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


def _remplacer_url(url: str, api_url: str, ui_url: str) -> str:
    return url.replace("{api_url}", api_url).replace("{ui_url}", ui_url)


def _resoudre_fichier(fichier: str, dossier_cible: Path) -> Path:
    chemin = Path(fichier)
    if chemin.is_absolute():
        return chemin
    return dossier_cible / chemin


def _dernier_texte_attendu(scenario: dict[str, Any]) -> str:
    for etape in reversed(scenario["etapes"]):
        if etape.get("action") == "attendre_texte":
            return str(etape.get("texte", "resultat"))
    for attendu in scenario["attendus"]:
        if attendu.get("type") == "texte_visible":
            return str(attendu.get("texte", "resultat"))
    return "resultat"


def _executer_api(
    scenario: dict[str, Any], api_url: str
) -> tuple[list[checks.Anomalie], dict[str, Any]]:
    anomalies: list[checks.Anomalie] = []
    details: dict[str, Any] = {"etapes": 0}
    statut = 0
    corps = ""

    for etape in scenario["etapes"]:
        url = _remplacer_url(str(etape["url"]), api_url, api_url)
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


def _executer_ui(
    scenario: dict[str, Any],
    ui_url: str,
    capture_path: Path | None,
    dossier_cible: Path,
) -> tuple[list[checks.Anomalie], dict[str, Any], str | None]:
    anomalies: list[checks.Anomalie] = []
    details: dict[str, Any] = {"etapes": 0}
    capture: str | None = None
    texte = ""

    with Navigateur() as navigateur:
        try:
            for etape in scenario["etapes"]:
                action = etape["action"]
                timeout = _timeout(etape, config.ACTION_TIMEOUT_MS)
                if action == "goto":
                    url = _remplacer_url(str(etape["url"]), ui_url, ui_url)
                    navigateur.ouvrir(url, _timeout(etape, config.NAVIGATION_TIMEOUT_MS))
                elif action == "remplir":
                    navigateur.remplir(str(etape["selecteur"]), str(etape["valeur"]), timeout)
                elif action == "cliquer":
                    navigateur.cliquer(str(etape["role"]), str(etape["nom"]), timeout)
                elif action == "attendre_texte":
                    navigateur.attendre_texte(str(etape["texte"]), timeout)
                elif action == "televerser":
                    chemin = _resoudre_fichier(str(etape["fichier"]), dossier_cible)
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
                    navigateur.televerser(str(etape["selecteur"]), chemin, timeout)
                details["etapes"] += 1
        except PlaywrightTimeoutError as erreur:
            contenu = _contenu_ou_vide(navigateur)
            anomalies.append(
                checks.classer_echec_page(contenu, _dernier_texte_attendu(scenario))
            )
            details["erreur"] = str(erreur).splitlines()[0] if str(erreur) else "timeout"
        except Exception as erreur:  # noqa: BLE001
            contenu = _contenu_ou_vide(navigateur)
            anomalies.append(
                checks.classer_echec_page(contenu, _dernier_texte_attendu(scenario))
            )
            details["erreur"] = f"{type(erreur).__name__}: {erreur}"

        if not anomalies:
            texte = navigateur.texte()
            details["texte"] = texte[:1000]
            for attendu in scenario["attendus"]:
                type_attendu = attendu["type"]
                if type_attendu == "texte_visible":
                    anomalies.extend(
                        checks.verifier_texte(texte, str(attendu["texte"]))
                    )
                elif type_attendu == "score":
                    anomalies.extend(
                        checks.verifier_score(
                            texte, int(attendu["min"]), int(attendu["max"])
                        )
                    )

        if capture_path is not None:
            navigateur.capture(capture_path)
            capture = str(capture_path)

    return anomalies, details, capture


def executer_scenario(
    scenario: dict[str, Any],
    api_url: str | None = None,
    ui_url: str | None = None,
    capture_path: Path | None = None,
    dossier_cible: Path | None = None,
    reference_latence: latence.ReferenceLatence | None = None,
    actif_relatif: bool | None = None,
) -> ResultatScenario:
    """Execute un scenario et renvoie son resultat, sans lever d'exception de test."""
    scenario = valider_scenario(scenario)
    type_scenario = str(scenario["type"])
    debut = time.perf_counter()

    if type_scenario == "api":
        anomalies, details = _executer_api(
            scenario, api_url or config.DEFAULT_API_URL
        )
        capture = None
    else:
        anomalies, details, capture = _executer_ui(
            scenario,
            ui_url or config.DEFAULT_UI_URL,
            capture_path,
            dossier_cible or config.SENTIMENT_APP_DIR,
        )

    duree_ms = int((time.perf_counter() - debut) * 1000)
    seuil = latence.seuil_latence(
        type_scenario, reference_latence, actif=actif_relatif
    )
    max_duree = scenario.get("max_duration_ms")
    if isinstance(max_duree, int):
        seuil = min(seuil, max_duree)
    if not anomalies:
        anomalies.extend(checks.verifier_duree(duree_ms, seuil))
    details["duree_ms"] = duree_ms

    return ResultatScenario(
        scenario_id=str(scenario["id"]),
        nom=str(scenario["nom"]),
        type=type_scenario,
        conforme=not anomalies,
        anomalies=anomalies,
        duree_ms=duree_ms,
        capture=capture,
        details=details,
    )
