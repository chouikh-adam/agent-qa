"""Ecriture des rapports JSON et calcul des metriques TP2."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agent import config
from agent.runner import ResultatScenario


def maintenant_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def ecrire_rapport(resultats: list[ResultatScenario], chemin: Path) -> dict[str, Any]:
    """Ecrit un rapport JSON et renvoie son contenu."""
    rapport: dict[str, Any] = {
        "genere_le": maintenant_iso(),
        "resultats": [resultat.vers_dict() for resultat in resultats],
    }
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

    `resultats_sains` sert de reference de duree (une execution des six scenarios) ;
    `total_sains` et `faux_positifs` peuvent couvrir les repetitions supplementaires.
    `durees_toutes_executions_ms` couvre les 18 executions pour la moyenne globale.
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
