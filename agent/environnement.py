"""Collecte des versions et des statuts HTTP pour les metadonnees de run."""
from __future__ import annotations

import json
import platform
import socket
import urllib.error
import urllib.request
from functools import lru_cache
from importlib.metadata import PackageNotFoundError, version
from typing import Any


@lru_cache(maxsize=1)
def versions_navigateur() -> dict[str, str]:
    resultat = {"python": platform.python_version()}
    try:
        resultat["playwright"] = version("playwright")
    except PackageNotFoundError:
        resultat["playwright"] = "absente"
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as playwright:
            navigateur = playwright.chromium.launch(headless=True)
            resultat["chromium"] = navigateur.version
            navigateur.close()
    except Exception as erreur:  # noqa: BLE001 - version informative
        resultat["chromium"] = f"indisponible ({type(erreur).__name__}: {erreur})"
    return resultat


def sonder(url: str, timeout_s: float = 15.0) -> dict[str, Any]:
    requete = urllib.request.Request(url, headers={"User-Agent": "agent-qa"})
    try:
        with urllib.request.urlopen(requete, timeout=timeout_s) as reponse:
            corps = reponse.read(1_000_000).decode("utf-8", errors="replace")
            resultat: dict[str, Any] = {
                "url": url,
                "statut_http": int(reponse.status),
            }
            try:
                resultat["json"] = json.loads(corps)
            except json.JSONDecodeError:
                resultat["json"] = None
            return resultat
    except (urllib.error.URLError, TimeoutError, OSError, socket.error) as erreur:
        return {
            "url": url,
            "statut_http": 0,
            "json": None,
            "erreur": f"{type(erreur).__name__}: {erreur}",
        }
