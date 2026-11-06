"""Tests du contrat local sur les avis Allocine."""
from __future__ import annotations

from pathlib import Path

import pytest

from agent import app_locale


@pytest.mark.parametrize(
    ("label", "score"),
    [
        ("POSITIVE", 0.80),
        ("NEGATIVE", 0.61),
        ("INDETERMINE", 0.59),
        ("INDETERMINE", 0.0),
    ],
)
def test_erreur_contrat_accepte_les_sorties_valides(label: str, score: float) -> None:
    assert app_locale.erreur_contrat(label, score) is None


@pytest.mark.parametrize(
    ("label", "score"),
    [
        ("POSITIF", 0.8),
        ("POSITIVE", 1.1),
        ("NEGATIVE", -0.1),
        ("POSITIVE", 0.4),
        ("INDETERMINE", 0.6),
        ("POSITIVE", True),
        ("POSITIVE", "0.8"),
    ],
)
def test_erreur_contrat_refuse_les_sorties_invalides(label: str, score: object) -> None:
    assert app_locale.erreur_contrat(label, score) is not None


def test_lire_verdict_interface() -> None:
    assert app_locale._lire_verdict("Avis positif\n80%") == ("POSITIVE", 80)
    assert app_locale._lire_verdict("Avis négatif\n12%") == ("NEGATIVE", 12)
    assert app_locale._lire_verdict(
        "Je ne sais pas : à faire vérifier par un humain\n55%"
    ) == ("INDETERMINE", 55)


def test_charger_avis_respecte_le_maximum(tmp_path: Path) -> None:
    chemin = tmp_path / "avis.csv"
    chemin.write_text("review,label\nbon,1\nmauvais,0\n", encoding="utf-8")
    assert app_locale.charger_avis(chemin, maximum=1) == [{"review": "bon", "label": "1"}]
