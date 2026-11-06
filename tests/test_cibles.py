"""Tests de la verite terrain des cibles externes."""
from __future__ import annotations

from pathlib import Path

from agent import cibles


def test_verite_terrain_est_complete(root: Path) -> None:
    verite = cibles.charger_verite(root / "data" / "verite_terrain.json")
    assert len(verite["defauts"]) == 17
    assert len(verite["controles"]) == 5
    for defaut in verite["defauts"]:
        assert defaut["fichier"]
        assert defaut["lignes"]
        assert defaut["detection"]
        assert defaut["scenario"]


def test_groupes_couvrent_tous_les_defauts() -> None:
    identifiants = [identifiant for groupe, _ in cibles.GROUPES for identifiant in groupe]
    assert len(identifiants) == len(set(identifiants)) == 17
    assert set(identifiants) == {f"D{numero:02d}" for numero in range(1, 18)}


def test_controles_couvrent_les_cibles_externes() -> None:
    identifiants = [identifiant for identifiant, _ in cibles.CONTROLES]
    assert identifiants == ["C01", "C02", "C03"]
