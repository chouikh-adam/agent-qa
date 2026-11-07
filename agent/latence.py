"""Calcul du seuil de lenteur absolu ou relatif a une mesure de reference."""
from __future__ import annotations

from dataclasses import dataclass

from agent import config


@dataclass(frozen=True)
class ReferenceLatence:
    """Mesures de reference relevees sur une application saine."""

    api_ms: int
    ui_ms: int


def seuil_latence(
    type_scenario: str,
    reference: ReferenceLatence | None = None,
    *,
    actif: bool | None = None,
    facteur: float | None = None,
) -> int:
    """Renvoie le seuil en ms, absolu ou proportionnel a la reference fournie."""
    absolu = (
        config.API_LATENCY_THRESHOLD_MS
        if type_scenario == "api"
        else config.UI_LATENCY_THRESHOLD_MS
    )
    relatif_actif = config.RELATIVE_LATENCY_ENABLED if actif is None else actif
    if not relatif_actif:
        return absolu
    reference = reference or ReferenceLatence(
        config.REFERENCE_API_LATENCY_MS,
        config.REFERENCE_UI_LATENCY_MS,
    )
    mesure = reference.api_ms if type_scenario == "api" else reference.ui_ms
    if mesure <= 0:
        return absolu
    multiplicateur = config.RELATIVE_LATENCY_FACTOR if facteur is None else facteur
    return max(1, int(mesure * multiplicateur))
