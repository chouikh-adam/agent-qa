"""Schemas Pydantic de l'API de l'agent QA."""
from __future__ import annotations

from typing import Any, Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator

StatutRun = Literal["en_attente", "en_cours", "termine", "echoue"]
StatutExploration = StatutRun


class DemandeRun(BaseModel):
    """Demande de lancement d'un ensemble de scenarios."""

    model_config = ConfigDict(extra="forbid")

    cible: str = Field(min_length=1)
    scenarios: list[str] | None = Field(default=None, min_length=1)


class AttenduExploration(BaseModel):
    """Verification declarative, en lecture seule, sur la page de depart."""

    model_config = ConfigDict(extra="forbid")

    type: Literal["titre_contient", "texte_contient", "url_contient"]
    valeur: str = Field(min_length=1, max_length=200)

    @field_validator("valeur")
    @classmethod
    def valeur_non_vide(cls, valeur: str) -> str:
        valeur = valeur.strip()
        if not valeur:
            raise ValueError("la valeur attendue ne peut pas etre vide")
        return valeur


class DemandeExploration(BaseModel):
    """Demande d'exploration d'un site autorise."""

    model_config = ConfigDict(extra="forbid")

    url: str = Field(min_length=1)
    profondeur: int = Field(default=2, ge=0, le=3)
    max_pages: int = Field(default=20, ge=1, le=50)
    timeout_ms: int = Field(default=30000, ge=1000, le=120000)
    captures: bool = True
    attendus: list[AttenduExploration] = Field(default_factory=list, max_length=10)

    @field_validator("url")
    @classmethod
    def valider_url(cls, valeur: str) -> str:
        """N'accepte qu'une URL http/https sans identifiants."""
        morceaux = urlsplit(valeur.strip())
        if morceaux.scheme.lower() not in {"http", "https"} or not morceaux.netloc:
            raise ValueError("URL http ou https requise")
        if morceaux.username is not None or morceaux.password is not None:
            raise ValueError("identifiants interdits dans l'URL")
        return valeur.strip()


class DemandeVerification(BaseModel):
    """Demande de jeton pour prouver le controle d'un domaine."""

    model_config = ConfigDict(extra="forbid")

    url: str = Field(min_length=1)

    @field_validator("url")
    @classmethod
    def valider_url(cls, valeur: str) -> str:
        morceaux = urlsplit(valeur.strip())
        if morceaux.scheme.lower() not in {"http", "https"} or not morceaux.netloc:
            raise ValueError("URL http ou https requise")
        if morceaux.username is not None or morceaux.password is not None:
            raise ValueError("identifiants interdits dans l'URL")
        return valeur.strip()


class Sante(BaseModel):
    """Etat de sante de l'API de l'agent."""

    status: Literal["ok"] = "ok"
    version: str
    cibles: list[str]
    horodatage: str


class EtatRun(BaseModel):
    """Etat et rapport d'une execution, conserves en memoire."""

    id: str
    cible: str
    statut: StatutRun
    scenarios: list[str]
    cree_le: str
    demarre_le: str | None = None
    termine_le: str | None = None
    erreur: str | None = None
    rapport: dict[str, Any] | None = None


class EtatExploration(BaseModel):
    """Etat et rapport d'une exploration, conserves en memoire."""

    id: str
    url: str
    statut: StatutExploration
    profondeur: int
    max_pages: int
    cree_le: str
    demarre_le: str | None = None
    termine_le: str | None = None
    erreur: str | None = None
    rapport: dict[str, Any] | None = None


class Erreur(BaseModel):
    """Corps d'erreur explicite de l'API."""

    detail: str
