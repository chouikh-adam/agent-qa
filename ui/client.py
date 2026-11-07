"""Client HTTP minimal de l'API de l'agent QA pour l'interface Streamlit."""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any


class ErreurClient(RuntimeError):
    """Erreur lisible par l'utilisateur de l'interface."""


def _requete(
    methode: str,
    url: str,
    charge: dict[str, Any] | None = None,
    timeout_s: float = 15.0,
) -> dict[str, Any]:
    data = None
    entetes = {"Accept": "application/json"}
    if charge is not None:
        data = json.dumps(charge).encode("utf-8")
        entetes["Content-Type"] = "application/json"
    requete = urllib.request.Request(url, data=data, headers=entetes, method=methode)
    try:
        with urllib.request.urlopen(requete, timeout=timeout_s) as reponse:
            corps = reponse.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as erreur:
        corps = erreur.read().decode("utf-8", errors="replace")
        try:
            detail = json.loads(corps).get("detail")
        except (json.JSONDecodeError, AttributeError):
            detail = corps[:300]
        raise ErreurClient(f"HTTP {erreur.code} : {detail}") from erreur
    except (urllib.error.URLError, TimeoutError, OSError) as erreur:
        raise ErreurClient(f"API injoignable ({url}) : {erreur}") from erreur

    try:
        resultat = json.loads(corps)
    except json.JSONDecodeError as erreur:
        raise ErreurClient(f"Reponse JSON invalide depuis {url}") from erreur
    if not isinstance(resultat, dict):
        raise ErreurClient(f"Objet JSON attendu depuis {url}")
    return resultat


def sante(base_url: str) -> dict[str, Any]:
    """Lit GET /health et renvoie l'etat de l'API."""
    return _requete("GET", base_url.rstrip("/") + "/health")


def lancer_run(
    base_url: str,
    cible: str,
    scenarios: list[str] | None = None,
) -> dict[str, Any]:
    """Cree un run avec POST /runs."""
    charge: dict[str, Any] = {"cible": cible}
    if scenarios is not None:
        charge["scenarios"] = scenarios
    return _requete("POST", base_url.rstrip("/") + "/runs", charge)


def lire_run(base_url: str, identifiant: str) -> dict[str, Any]:
    """Lit l'etat d'un run avec GET /runs/{id}."""
    identifiant_encode = urllib.parse.quote(identifiant, safe="")
    return _requete("GET", base_url.rstrip("/") + "/runs/" + identifiant_encode)
