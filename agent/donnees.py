"""Telechargement, cache et echantillonnage du jeu de donnees Allocine."""
from __future__ import annotations

import hashlib
import json
import random
import urllib.request
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

RACINE = Path(__file__).resolve().parents[1]
URL_ALLOCINE = (
    "https://huggingface.co/datasets/tblard/allocine/resolve/main/"
    "allocine/test-00000-of-00001.parquet"
)
SHA256_ALLOCINE = "0E313C31E2DB65EAE40072F525EB0BC3567817BAAD70A85F798836B1E5BE5A88"
TAILLE_ALLOCINE = 7_580_549
GRAINE_DEFAUT = 42
TAILLE_ECHANTILLON_DEFAUT = 500
CHEMIN_CACHE = RACINE / "data" / "cache" / "allocine_test.parquet"
CHEMIN_META = RACINE / "data" / "cache" / "allocine_test.meta.json"


class DonneesIndisponibles(RuntimeError):
    """Le jeu de donnees ne peut pas etre telecharge ou lu."""


@dataclass(frozen=True)
class JeuDonnees:
    lignes: list[dict[str, str]]
    url: str
    statut_http: int
    sha256: str
    taille_octets: int
    source: Path
    graine: int
    depuis_cache: bool
    telecharge_le: str | None
    meta: dict[str, Any]


def maintenant_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def sha256(chemin: Path) -> str:
    digest = hashlib.sha256()
    with chemin.open("rb") as fichier:
        for bloc in iter(lambda: fichier.read(1024 * 1024), b""):
            digest.update(bloc)
    return digest.hexdigest().upper()


def _lire_meta(chemin: Path) -> dict[str, Any]:
    if not chemin.is_file():
        return {}
    try:
        data = json.loads(chemin.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def _ecrire_meta(chemin: Path, meta: dict[str, Any]) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def telecharger(
    destination: Path | None = None,
    meta_path: Path | None = None,
    force: bool = False,
) -> tuple[Path, dict[str, Any], bool]:
    """Telecharge le parquet officiel dans le cache et renvoie son etat HTTP."""
    destination = destination or CHEMIN_CACHE
    meta_path = meta_path or CHEMIN_META
    meta = _lire_meta(meta_path)
    if destination.is_file() and not force:
        if sha256(destination) == SHA256_ALLOCINE:
            if not meta:
                meta = {
                    "url": URL_ALLOCINE,
                    "statut_http": 0,
                    "telecharge_le": None,
                    "sha256": SHA256_ALLOCINE,
                    "taille_octets": destination.stat().st_size,
                }
                _ecrire_meta(meta_path, meta)
            return destination, meta, True
        raise DonneesIndisponibles(
            f"checksum incorrect pour {destination}; relancer avec --force"
        )

    destination.parent.mkdir(parents=True, exist_ok=True)
    temporaire = destination.with_suffix(".part")
    digest = hashlib.sha256()
    taille = 0
    try:
        with urllib.request.urlopen(URL_ALLOCINE, timeout=120) as reponse:
            statut = int(reponse.status)
            with temporaire.open("wb") as fichier:
                for bloc in iter(lambda: reponse.read(1024 * 1024), b""):
                    fichier.write(bloc)
                    digest.update(bloc)
                    taille += len(bloc)
    except Exception as erreur:  # noqa: BLE001 - message utilisateur explicite
        temporaire.unlink(missing_ok=True)
        raise DonneesIndisponibles(
            f"telechargement Allocine impossible : {erreur}"
        ) from erreur
    if taille != TAILLE_ALLOCINE or digest.hexdigest().upper() != SHA256_ALLOCINE:
        temporaire.unlink(missing_ok=True)
        raise DonneesIndisponibles(
            f"telechargement invalide : {taille} octets, "
            f"SHA256 {digest.hexdigest().upper()}"
        )
    temporaire.replace(destination)
    meta = {
        "url": URL_ALLOCINE,
        "statut_http": statut,
        "telecharge_le": maintenant_iso(),
        "sha256": SHA256_ALLOCINE,
        "taille_octets": taille,
    }
    _ecrire_meta(meta_path, meta)
    return destination, meta, False


def lire_lignes(source: Path) -> list[dict[str, str]]:
    try:
        import pyarrow.parquet as pq
    except ImportError as erreur:
        raise DonneesIndisponibles(
            "pyarrow est requis pour lire le parquet Allocine"
        ) from erreur
    table = pq.read_table(source, columns=["review", "label"])
    lignes = table.to_pylist()
    if len(lignes) != 20_000:
        raise DonneesIndisponibles(f"nombre de lignes inattendu : {len(lignes)}")
    resultat: list[dict[str, str]] = []
    for ligne in lignes:
        review = str(ligne["review"])
        if len(review) > 2000:
            raise DonneesIndisponibles(
                "au moins un avis depasse la limite API de 2000 caracteres"
            )
        resultat.append({"review": review, "label": str(int(ligne["label"]))})
    return resultat


def echantillon_equilibre(
    lignes: list[dict[str, str]],
    taille: int,
    graine: int = GRAINE_DEFAUT,
) -> list[dict[str, str]]:
    if taille <= 0:
        raise ValueError("la taille de l'echantillon doit etre positive")
    if taille > len(lignes):
        raise ValueError(
            f"echantillon {taille} superieur au nombre de lignes {len(lignes)}"
        )
    par_label: dict[str, list[int]] = defaultdict(list)
    for index, ligne in enumerate(lignes):
        par_label[str(ligne["label"])].append(index)

    hasard = random.Random(graine)
    choisis: list[int] = []
    part = taille // len(par_label)
    for label in sorted(par_label):
        indices = par_label[label][:]
        hasard.shuffle(indices)
        choisis.extend(indices[:part])

    deja_choisis = set(choisis)
    restants = [
        index for index in range(len(lignes)) if index not in deja_choisis
    ]
    hasard.shuffle(restants)
    choisis.extend(restants[: taille - len(choisis)])
    choisis.sort()
    return [lignes[index] for index in choisis]


def charger_jeu(
    taille: int = TAILLE_ECHANTILLON_DEFAUT,
    graine: int = GRAINE_DEFAUT,
    force: bool = False,
    cache: Path | None = None,
    meta_path: Path | None = None,
) -> JeuDonnees:
    source, meta, depuis_cache = telecharger(
        destination=cache,
        meta_path=meta_path,
        force=force,
    )
    lignes = echantillon_equilibre(lire_lignes(source), taille, graine)
    taille_octets = meta.get("taille_octets")
    if not isinstance(taille_octets, int):
        taille_octets = source.stat().st_size
    return JeuDonnees(
        lignes=lignes,
        url=str(meta.get("url", URL_ALLOCINE)),
        statut_http=int(meta.get("statut_http", 0)),
        sha256=str(meta.get("sha256", SHA256_ALLOCINE)),
        taille_octets=taille_octets,
        source=source,
        graine=graine,
        depuis_cache=depuis_cache,
        telecharge_le=meta.get("telecharge_le"),
        meta=meta,
    )

