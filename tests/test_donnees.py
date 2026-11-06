"""Tests de l'echantillon Allocine versionne et de sa provenance."""
from __future__ import annotations

import csv
import hashlib
from collections import Counter
from pathlib import Path

from scripts.telecharger_donnees import echantillon_equilibre

SHA256_ECHANTILLON = "59204588A2674B949BBA81CA7923100DFD6B5BE68139DD66119D1AC22BD9E9FA"


def _sha256(chemin: Path) -> str:
    return hashlib.sha256(chemin.read_bytes()).hexdigest().upper()


def test_echantillon_allocs_versionne(root: Path) -> None:
    chemin = root / "data" / "allocine_test_500.csv"
    assert chemin.is_file()
    lignes = list(csv.DictReader(chemin.open(encoding="utf-8", newline="")))
    assert len(lignes) == 500
    assert Counter(ligne["label"] for ligne in lignes) == {"0": 250, "1": 250}
    assert all(0 < len(ligne["review"]) <= 2000 for ligne in lignes)
    assert _sha256(chemin) == SHA256_ECHANTILLON


def test_sources_documentent_allocine(root: Path) -> None:
    texte = (root / "data" / "SOURCES.md").read_text(encoding="utf-8")
    for attendu in [
        "tblard/allocine",
        "MIT",
        "2026-11-06",
        "7 580 549",
        "0E313C31E2DB65EAE40072F525EB0BC3567817BAAD70A85F798836B1E5BE5A88",
        "allocine_test_500.csv",
    ]:
        assert attendu in texte


def test_cache_des_donnees_est_ignore(root: Path) -> None:
    assert "data/cache/" in (root / ".gitignore").read_text(encoding="utf-8")


def test_echantillon_equilibre_est_deterministe() -> None:
    lignes = [{"review": str(index), "label": index % 2} for index in range(20)]
    premier = echantillon_equilibre(lignes, 10)
    second = echantillon_equilibre(lignes, 10)
    assert premier == second
    assert len(premier) == 10
    assert Counter(int(str(ligne["label"])) for ligne in premier) == {0: 5, 1: 5}
