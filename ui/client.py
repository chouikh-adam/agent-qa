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
) -> Any:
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
    if not isinstance(resultat, (dict, list)):
        raise ErreurClient(f"Objet ou liste JSON attendu depuis {url}")
    return resultat


def sante(base_url: str) -> dict[str, Any]:
    """Lit GET /health et renvoie l'etat de l'API."""
    resultat = _requete("GET", base_url.rstrip("/") + "/health")
    if not isinstance(resultat, dict):
        raise ErreurClient(f"Objet JSON attendu depuis {base_url}/health")
    return resultat


def cibles(base_url: str) -> list[dict[str, Any]]:
    """Lit GET /cibles et renvoie les cibles avec leurs scenarios."""
    resultat = _requete("GET", base_url.rstrip("/") + "/cibles")
    if not isinstance(resultat, list):
        raise ErreurClient("Liste de cibles attendue depuis /cibles")
    return [item for item in resultat if isinstance(item, dict)]


def lancer_run(
    base_url: str,
    cible: str,
    scenarios: list[str] | None = None,
) -> dict[str, Any]:
    """Cree un run avec POST /runs."""
    charge: dict[str, Any] = {"cible": cible}
    if scenarios is not None:
        charge["scenarios"] = scenarios
    resultat = _requete("POST", base_url.rstrip("/") + "/runs", charge)
    if not isinstance(resultat, dict):
        raise ErreurClient("Objet JSON attendu depuis /runs")
    return resultat


def lire_run(base_url: str, identifiant: str) -> dict[str, Any]:
    """Lit l'etat d'un run avec GET /runs/{id}."""
    identifiant_encode = urllib.parse.quote(identifiant, safe="")
    resultat = _requete(
        "GET", base_url.rstrip("/") + "/runs/" + identifiant_encode
    )
    if not isinstance(resultat, dict):
        raise ErreurClient("Objet JSON attendu depuis /runs/{id}")
    return resultat


def lancer_exploration(
    base_url: str,
    url: str,
    profondeur: int = 2,
    max_pages: int = 20,
    timeout_ms: int = 30000,
    captures: bool = True,
    attendus: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Cree une exploration avec POST /explorations."""
    charge = {
        "url": url,
        "profondeur": profondeur,
        "max_pages": max_pages,
        "timeout_ms": timeout_ms,
        "captures": captures,
        "attendus": attendus or [],
    }
    resultat = _requete("POST", base_url.rstrip("/") + "/explorations", charge)
    if not isinstance(resultat, dict):
        raise ErreurClient("Objet JSON attendu depuis /explorations")
    return resultat


def preparer_verification(base_url: str, url: str) -> dict[str, Any]:
    """Obtient le jeton à publier pour prouver le contrôle du domaine."""
    resultat = _requete(
        "POST",
        base_url.rstrip("/") + "/verification",
        {"url": url},
    )
    if not isinstance(resultat, dict):
        raise ErreurClient("Objet JSON attendu depuis /verification")
    return resultat


def lire_exploration(base_url: str, identifiant: str) -> dict[str, Any]:
    """Lit l'etat d'une exploration avec GET /explorations/{id}."""
    identifiant_encode = urllib.parse.quote(identifiant, safe="")
    resultat = _requete(
        "GET", base_url.rstrip("/") + "/explorations/" + identifiant_encode
    )
    if not isinstance(resultat, dict):
        raise ErreurClient("Objet JSON attendu depuis /explorations/{id}")
    return resultat


def rapports(base_url: str) -> list[dict[str, Any]]:
    """Lit l'historique des rapports avec GET /rapports."""
    resultat = _requete("GET", base_url.rstrip("/") + "/rapports")
    if not isinstance(resultat, list):
        raise ErreurClient("Liste de rapports attendue depuis /rapports")
    return [item for item in resultat if isinstance(item, dict)]


def rapport(base_url: str, identifiant: str) -> dict[str, Any]:
    """Lit un rapport complet avec GET /rapports/{id}."""
    identifiant_encode = urllib.parse.quote(identifiant, safe="")
    resultat = _requete(
        "GET", base_url.rstrip("/") + "/rapports/" + identifiant_encode
    )
    if not isinstance(resultat, dict):
        raise ErreurClient("Objet JSON attendu depuis /rapports/{id}")
    return resultat


def metriques(base_url: str) -> dict[str, Any]:
    """Lit les metriques agregees avec GET /metrics."""
    resultat = _requete("GET", base_url.rstrip("/") + "/metrics")
    if not isinstance(resultat, dict):
        raise ErreurClient("Objet JSON attendu depuis /metrics")
    return resultat
