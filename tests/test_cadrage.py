"""Tests du cadrage : trois fiches, rubriques remplies et marque de relecture."""
import re
from pathlib import Path

import pytest

FICHES = {
    "Fiche 1": [
        "Problème",
        "Utilisateurs",
        "Application cible",
        "Approche retenue",
        "Justification",
        "Périmètre",
        "Risques",
    ],
    "Fiche 2": [
        "Scénarios",
        "Données d'entrée",
        "Données de sortie",
        "Critères d'acceptation",
    ],
    "Fiche 3": [
        "Taux de détection des défauts documentés",
        "Taux de faux positifs",
        "Durée d'exécution",
        "Seuils d'acceptation",
        "Méthode de mesure",
    ],
}
MARKER = "Brouillon à relire par Adam"


def fiche_text(text: str, prefix: str) -> str:
    """Renvoie le texte d'une fiche, du titre '## Fiche n' au titre suivant."""
    pattern = re.compile(rf"^## {re.escape(prefix)}.*?$\n(.*?)(?=^## |\Z)", re.M | re.S)
    match = pattern.search(text)
    return match.group(1) if match else ""


def section_body(text: str, title: str) -> str:
    """Renvoie le corps d'une rubrique '### titre' jusqu'a la rubrique suivante."""
    pattern = re.compile(rf"^### {re.escape(title)}.*?$\n(.*?)(?=^### |^## |\Z)", re.M | re.S)
    match = pattern.search(text)
    return match.group(1).strip() if match else ""


def test_cadrage_file_exists(cadrage_path: Path):
    assert cadrage_path.is_file(), "docs/cadrage.md attendu"


def test_three_fiches_exist(cadrage_path: Path):
    text = cadrage_path.read_text(encoding="utf-8")
    for prefix in FICHES:
        assert f"## {prefix}" in text, f"{prefix} absente de docs/cadrage.md"


@pytest.mark.parametrize(("prefix", "titles"), FICHES.items())
def test_sections_present(cadrage_path: Path, prefix: str, titles: list[str]):
    text = fiche_text(cadrage_path.read_text(encoding="utf-8"), prefix)
    for title in titles:
        assert f"### {title}" in text, f"{prefix} : rubrique '{title}' absente"


@pytest.mark.parametrize(("prefix", "titles"), FICHES.items())
def test_sections_are_filled(cadrage_path: Path, prefix: str, titles: list[str]):
    text = fiche_text(cadrage_path.read_text(encoding="utf-8"), prefix)
    empty = []
    for title in titles:
        body = section_body(text, title)
        body = "\n".join(
            line
            for line in body.splitlines()
            if line.strip() and not line.lstrip().startswith(">")
        )
        if len(body) < 40:
            empty.append(title)
    assert not empty, f"{prefix} : rubriques vides ou trop courtes : {', '.join(empty)}"


@pytest.mark.parametrize("prefix", FICHES)
def test_fiche_has_review_marker(cadrage_path: Path, prefix: str):
    text = fiche_text(cadrage_path.read_text(encoding="utf-8"), prefix)
    assert MARKER in text, f"{prefix} : marque '{MARKER}' absente"


def test_six_scenarios_are_listed(cadrage_path: Path):
    text = fiche_text(cadrage_path.read_text(encoding="utf-8"), "Fiche 2")
    attendus = ["S1", "S2", "S3", "S4", "S5", "S6", "Santé API", "Avis positif",
                "Avis négatif", "Abstention", "Texte refusé", "Lot CSV"]
    absents = [nom for nom in attendus if nom not in text]
    assert not absents, "scenarios absents : " + ", ".join(absents)


def test_numeric_thresholds_are_present(cadrage_path: Path):
    text = fiche_text(cadrage_path.read_text(encoding="utf-8"), "Fiche 3")
    for seuil in ["90 %", "10 %", "120 secondes"]:
        assert seuil in text, f"seuil '{seuil}' absent de la fiche 3"
