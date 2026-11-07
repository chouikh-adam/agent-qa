"""Ecriture des rapports JSON et calcul des metriques TP2."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from statistics import median
from typing import Any

from agent import config
from agent.runner import ResultatScenario
from agent.targets import Cible


def maintenant_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _cible_vers_dict(cible: Cible | None) -> dict[str, Any] | None:
    if cible is None:
        return None
    return {
        "nom": cible.nom,
        "base_url": cible.base_url,
        "api_url": cible.api_url,
        "ui_url": cible.ui_url,
        "scenarios_dir": str(cible.scenarios_dir),
    }


def resume_resultats(resultats: list[ResultatScenario]) -> dict[str, int]:
    conformes = sum(1 for resultat in resultats if resultat.conforme)
    return {
        "total": len(resultats),
        "conformes": conformes,
        "anomalies": len(resultats) - conformes,
        "avertissements": sum(
            1 for resultat in resultats if resultat.avertissements
        ),
    }


def ecrire_rapport(
    resultats: list[ResultatScenario],
    chemin: Path,
    cible: Cible | None = None,
    metadonnees: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Ecrit un rapport JSON et renvoie son contenu."""
    rapport: dict[str, Any] = {
        "genere_le": maintenant_iso(),
        "cible": _cible_vers_dict(cible),
        "resume": resume_resultats(resultats),
        "resultats": [resultat.vers_dict() for resultat in resultats],
    }
    if metadonnees:
        rapport["metadonnees"] = metadonnees
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(
        json.dumps(rapport, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return rapport


def charger_rapport(chemin: Path) -> dict[str, Any]:
    return json.loads(chemin.read_text(encoding="utf-8"))


def calculer_metriques(
    resultats_sains: list[ResultatScenario],
    resultats_fautifs: list[ResultatScenario],
    total_pannes: int,
    total_sains: int | None = None,
    faux_positifs: int | None = None,
    p95_ms: int | None = None,
    durees_toutes_executions_ms: list[int] | None = None,
) -> dict[str, Any]:
    """Calcule detection, faux positifs et durees.

    `resultats_sains` sert de reference de duree (une execution des controles sains) ;
    `total_sains` et `faux_positifs` peuvent couvrir les repetitions supplementaires.
    `durees_toutes_executions_ms` couvre toutes les executions pour la moyenne globale.
    """
    detections = sum(1 for resultat in resultats_fautifs if not resultat.conforme)
    if faux_positifs is None:
        faux_positifs = sum(1 for resultat in resultats_sains if not resultat.conforme)
    if total_sains is None:
        total_sains = len(resultats_sains)
    duree_totale_ms = sum(resultat.duree_ms for resultat in resultats_sains)
    durees_toutes = (
        durees_toutes_executions_ms
        if durees_toutes_executions_ms is not None
        else [resultat.duree_ms for resultat in resultats_sains]
    )
    return {
        "detections": detections,
        "total_pannes": total_pannes,
        "taux_detection": detections / total_pannes if total_pannes else 0.0,
        "faux_positifs": faux_positifs,
        "total_scenarios_sains": total_sains,
        "taux_faux_positifs": faux_positifs / total_sains if total_sains else 0.0,
        "duree_totale_ms": duree_totale_ms,
        "duree_moyenne_ms": duree_totale_ms // len(resultats_sains)
        if resultats_sains
        else 0,
        "duree_moyenne_toutes_executions_ms": sum(durees_toutes) // len(durees_toutes)
        if durees_toutes
        else 0,
        "p95_ms": p95_ms if p95_ms is not None else 0,
        "seuils": {
            "detection": config.SEUIL_DETECTION,
            "faux_positifs": config.SEUIL_FAUX_POSITIFS,
            "duree_totale_ms": config.SEUIL_DUREE_TOTALE_MS,
            "p95_ms": 25000,
        },
    }


def verifier_criteres(metriques: dict[str, Any]) -> dict[str, bool]:
    return {
        "detection": metriques["taux_detection"] >= config.SEUIL_DETECTION,
        "faux_positifs": metriques["taux_faux_positifs"]
        <= config.SEUIL_FAUX_POSITIFS,
        "duree_totale": metriques["duree_totale_ms"]
        <= config.SEUIL_DUREE_TOTALE_MS,
        "p95": metriques["p95_ms"] <= 25000,
    }


def lire_metrics(chemin: Path) -> dict[str, Any]:
    """Lit le fichier de metriques, ou renvoie un objet vide s'il n'existe pas."""
    if not chemin.exists():
        return {}
    try:
        data = json.loads(chemin.read_text(encoding="utf-8"))
    except json.JSONDecodeError as erreur:
        raise ValueError(f"metriques illisibles dans {chemin} : {erreur}") from erreur
    if not isinstance(data, dict):
        raise ValueError(f"metriques invalides dans {chemin} : objet JSON attendu")
    return data


def _valeur(run: dict[str, Any], cle: str) -> float:
    valeur = run.get(cle, 0)
    return float(valeur) if isinstance(valeur, (int, float)) else 0.0


def construire_resume(runs: list[dict[str, Any]]) -> dict[str, Any]:
    """Agrege les runs avec min, mediane et max, sans ecraser l'historique."""
    if not runs:
        return {
            "nombre_runs": 0,
            "detection_min": 0,
            "detection_mediane": 0,
            "detection_max": 0,
            "taux_detection_min": 0.0,
            "taux_detection_mediane": 0.0,
            "taux_detection_max": 0.0,
            "faux_positifs_min": 0,
            "faux_positifs_mediane": 0,
            "faux_positifs_max": 0,
            "taux_faux_positifs_min": 0.0,
            "taux_faux_positifs_mediane": 0.0,
            "taux_faux_positifs_max": 0.0,
            "duree_totale_ms_min": 0,
            "duree_totale_ms_mediane": 0,
            "duree_totale_ms_max": 0,
        }

    detections = [int(_valeur(run, "detections")) for run in runs]
    taux_detection = [_valeur(run, "taux_detection") for run in runs]
    faux_positifs = [int(_valeur(run, "faux_positifs")) for run in runs]
    taux_faux_positifs = [_valeur(run, "taux_faux_positifs") for run in runs]
    durees = [int(_valeur(run, "duree_totale_ms")) for run in runs]
    return {
        "nombre_runs": len(runs),
        "detection_min": min(detections),
        "detection_mediane": int(median(detections)),
        "detection_max": max(detections),
        "taux_detection_min": min(taux_detection),
        "taux_detection_mediane": median(taux_detection),
        "taux_detection_max": max(taux_detection),
        "faux_positifs_min": min(faux_positifs),
        "faux_positifs_mediane": int(median(faux_positifs)),
        "faux_positifs_max": max(faux_positifs),
        "taux_faux_positifs_min": min(taux_faux_positifs),
        "taux_faux_positifs_mediane": median(taux_faux_positifs),
        "taux_faux_positifs_max": max(taux_faux_positifs),
        "duree_totale_ms_min": min(durees),
        "duree_totale_ms_mediane": int(median(durees)),
        "duree_totale_ms_max": max(durees),
    }


def enregistrer_run(chemin: Path, metriques: dict[str, Any]) -> dict[str, Any]:
    """Ajoute un run aux metriques officielles et met a jour le resume."""
    data = lire_metrics(chemin)
    runs = data.get("runs", [])
    if not isinstance(runs, list):
        raise ValueError(f"champ runs invalide dans {chemin} : liste attendue")
    run = {cle: valeur for cle, valeur in metriques.items() if cle != "seuils"}
    run["numero"] = len(runs) + 1
    runs.append(run)
    resultat: dict[str, Any] = {
        "runs": runs,
        "resume": construire_resume(runs),
        "seuils": metriques.get("seuils", data.get("seuils", {})),
    }
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(
        json.dumps(resultat, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return resultat
