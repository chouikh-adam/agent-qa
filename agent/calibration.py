"""Calibration des seuils de lenteur sur une application saine."""
from __future__ import annotations

import time
import urllib.error
import urllib.request
from collections.abc import Callable

from agent.browser import Navigateur
from agent.latence import ReferenceLatence

MesureApi = Callable[[str, int], int]
MesureUi = Callable[[str, int], int]


def mesurer_api(api_url: str, repetitions: int = 3) -> int:
    """Mesure la latence de GET /health et renvoie le maximum en ms."""
    if repetitions < 1:
        raise ValueError("repetitions doit etre positif")
    valeurs: list[int] = []
    for _ in range(repetitions):
        debut = time.perf_counter()
        try:
            with urllib.request.urlopen(
                api_url.rstrip("/") + "/health", timeout=10
            ) as reponse:
                if reponse.status != 200:
                    raise RuntimeError(f"health HTTP {reponse.status}")
                reponse.read()
        except (urllib.error.URLError, OSError) as erreur:
            raise RuntimeError(f"calibration API impossible : {erreur}") from erreur
        valeurs.append(int((time.perf_counter() - debut) * 1000))
    return max(valeurs)


def mesurer_ui(ui_url: str, repetitions: int = 3) -> int:
    """Mesure l'ouverture de l'interface et renvoie le maximum en ms."""
    if repetitions < 1:
        raise ValueError("repetitions doit etre positif")
    valeurs: list[int] = []
    with Navigateur() as navigateur:
        for _ in range(repetitions):
            debut = time.perf_counter()
            navigateur.ouvrir(ui_url, 30000)
            navigateur.attendre_texte("Avis client", 30000)
            valeurs.append(int((time.perf_counter() - debut) * 1000))
    return max(valeurs)


def calibrer(
    api_url: str,
    ui_url: str,
    repetitions: int = 3,
    mesure_api: MesureApi = mesurer_api,
    mesure_ui: MesureUi = mesurer_ui,
) -> ReferenceLatence:
    """Calibre les deux references sur une application saine."""
    return ReferenceLatence(
        api_ms=mesure_api(api_url, repetitions),
        ui_ms=mesure_ui(ui_url, repetitions),
    )

