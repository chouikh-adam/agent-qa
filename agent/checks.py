"""Comparaison attendu / observe et classification des anomalies."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

ERREUR_HTTP = "erreur_http"
PAGE_CASSEE = "page_cassee"
ELEMENT_ABSENT = "element_absent"
CONTENU_INATTENDU = "contenu_inattendu"
LENTEUR = "lenteur"
AUTHENTIFICATION_REQUISE = "authentification_requise"

MOTS_RESULTAT = (
    "Avis positif",
    "Avis négatif",
    "Je ne sais pas",
    "Texte refusé",
    "Réponse invalide",
)


@dataclass(frozen=True)
class Anomalie:
    """Une anomalie detectee, avec son type et les valeurs observees."""

    type: str
    message: str
    details: dict[str, Any] = field(default_factory=dict)


def verifier_statut(statut: int, attendu: int) -> list[Anomalie]:
    if statut == attendu:
        return []
    return [
        Anomalie(
            ERREUR_HTTP,
            f"statut HTTP {statut} au lieu de {attendu}",
            {"statut": statut, "attendu": attendu},
        )
    ]


def verifier_json(corps: str) -> tuple[Any | None, Anomalie | None]:
    try:
        return json.loads(corps), None
    except json.JSONDecodeError as erreur:
        return None, Anomalie(
            CONTENU_INATTENDU,
            f"JSON invalide : {erreur.msg}",
            {"corps": corps[:200]},
        )


def verifier_champ_json(
    data: Any,
    champ: str,
    valeur: Any | None = None,
    contient: str | None = None,
) -> list[Anomalie]:
    if not isinstance(data, dict):
        return [
            Anomalie(
                CONTENU_INATTENDU,
                f"reponse JSON inattendue pour le champ '{champ}'",
                {"champ": champ},
            )
        ]
    if champ not in data:
        return [
            Anomalie(
                CONTENU_INATTENDU,
                f"champ '{champ}' absent de la reponse",
                {"champ": champ, "cles": sorted(data)},
            )
        ]
    observe = data[champ]
    if valeur is not None and observe != valeur:
        return [
            Anomalie(
                CONTENU_INATTENDU,
                f"champ '{champ}' = {observe!r} au lieu de {valeur!r}",
                {"champ": champ, "observe": observe, "attendu": valeur},
            )
        ]
    if contient is not None and contient not in str(observe):
        return [
            Anomalie(
                CONTENU_INATTENDU,
                f"champ '{champ}' ne contient pas {contient!r}",
                {"champ": champ, "observe": observe, "contient": contient},
            )
        ]
    return []


def verifier_texte(texte: str, attendu: str) -> list[Anomalie]:
    if attendu in texte:
        return []
    return [
        Anomalie(
            CONTENU_INATTENDU,
            f"texte {attendu!r} absent de la page",
            {"attendu": attendu, "extrait": texte[:300]},
        )
    ]


def extraire_pourcentages(texte: str) -> list[int]:
    return [int(valeur) for valeur in re.findall(r"(\d+)\s*%", texte)]


def verifier_score(texte: str, minimum: int, maximum: int) -> list[Anomalie]:
    pourcentages = extraire_pourcentages(texte)
    if not pourcentages:
        return [
            Anomalie(
                CONTENU_INATTENDU,
                "aucun pourcentage de confiance trouve",
                {"extrait": texte[:300]},
            )
        ]
    if any(minimum <= valeur <= maximum for valeur in pourcentages):
        return []
    return [
        Anomalie(
            CONTENU_INATTENDU,
            f"score {pourcentages} hors de [{minimum}, {maximum}]",
            {"pourcentages": pourcentages, "minimum": minimum, "maximum": maximum},
        )
    ]


def verifier_duree(duree_ms: int, maximum_ms: int) -> list[Anomalie]:
    if duree_ms <= maximum_ms:
        return []
    return [
        Anomalie(
            LENTEUR,
            f"duree {duree_ms} ms au-dela du seuil {maximum_ms} ms",
            {"duree_ms": duree_ms, "maximum_ms": maximum_ms},
        )
    ]


def verifier_url(url: str, contient: str) -> list[Anomalie]:
    if contient in url:
        return []
    return [
        Anomalie(
            CONTENU_INATTENDU,
            f"URL {url!r} ne contient pas {contient!r}",
            {"url": url, "contient": contient},
        )
    ]


def verifier_nombre(
    observe: int,
    egal: int | None = None,
    minimum: int | None = None,
) -> list[Anomalie]:
    if egal is not None and observe != egal:
        return [
            Anomalie(
                CONTENU_INATTENDU,
                f"nombre d'elements {observe} au lieu de {egal}",
                {"observe": observe, "attendu": egal},
            )
        ]
    if minimum is not None and observe < minimum:
        return [
            Anomalie(
                ELEMENT_ABSENT,
                f"nombre d'elements {observe} inferieur au minimum {minimum}",
                {"observe": observe, "minimum": minimum},
            )
        ]
    return []


def classer_echec_page(
    contenu: str,
    texte_attendu: str,
    vocabulaire_erreur: tuple[str, ...] = (),
) -> Anomalie:
    """Classe un echec d'interface a partir du contenu HTML reellement affiche."""
    for message in vocabulaire_erreur:
        if message and message in contenu:
            return Anomalie(
                PAGE_CASSEE,
                f"la page affiche le message d'erreur {message!r}",
                {"extrait": contenu[:300], "message": message},
            )
    if "Page temporairement indisponible" in contenu:
        return Anomalie(
            PAGE_CASSEE,
            "la page affiche un message d'indisponibilite",
            {"extrait": contenu[:300]},
        )
    if "Erreur HTTP" in contenu:
        return Anomalie(
            ERREUR_HTTP,
            "la page affiche une erreur HTTP",
            {"extrait": contenu[:300]},
        )
    if any(mot in contenu for mot in MOTS_RESULTAT):
        return Anomalie(
            CONTENU_INATTENDU,
            f"texte {texte_attendu!r} absent ; un autre resultat est affiche",
            {"attendu": texte_attendu, "extrait": contenu[:300]},
        )
    return Anomalie(
        ELEMENT_ABSENT,
        f"element ou texte {texte_attendu!r} introuvable",
        {"attendu": texte_attendu, "extrait": contenu[:300]},
    )


def resumer(anomalies: list[Anomalie]) -> str:
    if not anomalies:
        return "aucune anomalie"
    return " ; ".join(f"{anomalie.type}: {anomalie.message}" for anomalie in anomalies)
