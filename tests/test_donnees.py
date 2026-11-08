"""Tests du telechargement, du cache et de l'echantillonnage Allocine."""
from __future__ import annotations

from collections import Counter
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from agent import donnees


def test_sources_documentent_allocine(root: Path) -> None:
    texte = (root / "data" / "SOURCES.md").read_text(encoding="utf-8")
    for attendu in [
        "tblard/allocine",
        "MIT",
        "2026-11-06",
        "7 580 549",
        "0E313C31E2DB65EAE40072F525EB0BC3567817BAAD70A85F798836B1E5BE5A88",
        "l'exécution",
        "graine `42`",
        "Playwright",
        "Chromium",
        "code HTTP",
    ]:
        assert attendu in texte


def test_aucun_csv_fige_pour_les_metriques(root: Path) -> None:
    assert not (root / "data" / "allocine_test_500.csv").exists()


def test_cache_des_donnees_est_ignore(root: Path) -> None:
    assert "data/cache/" in (root / ".gitignore").read_text(encoding="utf-8")


def test_echantillon_equilibre_est_deterministe() -> None:
    lignes = [{"review": str(index), "label": str(index % 2)} for index in range(20)]
    premier = donnees.echantillon_equilibre(lignes, 10, graine=42)
    second = donnees.echantillon_equilibre(lignes, 10, graine=42)
    assert premier == second
    assert len(premier) == 10
    assert Counter(ligne["label"] for ligne in premier) == {"0": 5, "1": 5}


def test_echantillon_change_avec_la_graine() -> None:
    lignes = [{"review": str(index), "label": str(index % 2)} for index in range(100)]
    premier = donnees.echantillon_equilibre(lignes, 20, graine=1)
    second = donnees.echantillon_equilibre(lignes, 20, graine=2)
    assert premier != second


def test_echantillon_refuse_une_taille_invalide() -> None:
    lignes = [{"review": "avis", "label": "1"}]
    with pytest.raises(ValueError, match="positive"):
        donnees.echantillon_equilibre(lignes, 0)
    with pytest.raises(ValueError, match="superieur"):
        donnees.echantillon_equilibre(lignes, 2)


def test_lire_lignes_valide_le_schema(tmp_path: Path) -> None:
    chemin = tmp_path / "avis.parquet"
    table = pa.table(
        {
            "review": [f"avis {index}" for index in range(20_000)],
            "label": [index % 2 for index in range(20_000)],
        }
    )
    pq.write_table(table, chemin)
    lignes = donnees.lire_lignes(chemin)
    assert len(lignes) == 20_000
    assert lignes[0] == {"review": "avis 0", "label": "0"}
    assert lignes[1] == {"review": "avis 1", "label": "1"}


def test_lire_lignes_refuse_un_nombre_inattendu(tmp_path: Path) -> None:
    chemin = tmp_path / "avis.parquet"
    pq.write_table(pa.table({"review": ["avis"], "label": [1]}), chemin)
    with pytest.raises(donnees.DonneesIndisponibles, match="nombre de lignes"):
        donnees.lire_lignes(chemin)


def test_telecharger_refuse_un_checksum_incorrect(tmp_path: Path) -> None:
    cache = tmp_path / "allocine.parquet"
    cache.write_bytes(b"contenu invalide")
    with pytest.raises(donnees.DonneesIndisponibles, match="checksum"):
        donnees.telecharger(
            destination=cache,
            meta_path=tmp_path / "meta.json",
        )


def test_charger_jeu_propage_les_metadonnees(monkeypatch, tmp_path: Path) -> None:
    cache = tmp_path / "allocine.parquet"
    meta = {
        "url": donnees.URL_ALLOCINE,
        "statut_http": 200,
        "sha256": donnees.SHA256_ALLOCINE,
        "taille_octets": donnees.TAILLE_ALLOCINE,
        "telecharge_le": "2026-11-08T10:00:00+00:00",
    }
    lignes = [{"review": str(index), "label": str(index % 2)} for index in range(20)]
    monkeypatch.setattr(
        donnees, "telecharger", lambda **_: (cache, meta, True)
    )
    monkeypatch.setattr(donnees, "lire_lignes", lambda _: lignes)
    jeu = donnees.charger_jeu(taille=10, graine=7)
    assert jeu.statut_http == 200
    assert jeu.url == donnees.URL_ALLOCINE
    assert jeu.sha256 == donnees.SHA256_ALLOCINE
    assert jeu.graine == 7
    assert jeu.depuis_cache is True
    assert len(jeu.lignes) == 10
