"""Schemas Pydantic de l'API de l'agent QA."""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

StatutRun = Literal["en_attente", "en_cours", "termine", "echoue"]


class DemandeRun(BaseModel):
    """Demande de lancement d'un ensemble de scenarios."""

    model_config = ConfigDict(extra="forbid")

    cible: str = Field(min_length=1)
    scenarios: list[str] | None = Field(default=None, min_length=1)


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


class Erreur(BaseModel):
    """Corps d'erreur explicite de l'API."""

    detail: str
