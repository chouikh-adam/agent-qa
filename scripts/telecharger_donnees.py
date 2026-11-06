"""Télécharge le jeu de test Allociné et fabrique un échantillon versionnable."""

from __future__ import annotations

import argparse
import csv
import hashlib
import random
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
URL_TEST = (
    "https://huggingface.co/datasets/tblard/allocine/resolve/main/"
    "allocine/test-00000-of-00001.parquet"
)
SHA256_ATTENDU = "0E313C31E2DB65EAE40072F525EB0BC3567817BAAD70A85F798836B1E5BE5A88"
TAILLE_ATTENDUE = 7_580_549
GRAINE = 20261106
CHEMIN_CACHE = RACINE / "data" / "cache" / "allocine_test.parquet"


def sha256(chemin: Path) -> str:
    digest = hashlib.sha256()
    with chemin.open("rb") as fichier:
        for bloc in iter(lambda: fichier.read(1024 * 1024), b""):
            digest.update(bloc)
    return digest.hexdigest().upper()


def telecharger(destination: Path, force: bool = False) -> Path:
    if destination.exists() and not force:
        if sha256(destination) == SHA256_ATTENDU:
            print(f"cache valide : {destination} ({destination.stat().st_size} octets)")
            return destination
        raise SystemExit(
            f"checksum incorrect pour {destination}; relancer avec --force"
        )

    destination.parent.mkdir(parents=True, exist_ok=True)
    temporaire = destination.with_suffix(".part")
    digest = hashlib.sha256()
    taille = 0
    with urllib.request.urlopen(URL_TEST, timeout=120) as reponse:
        with temporaire.open("wb") as fichier:
            for bloc in iter(lambda: reponse.read(1024 * 1024), b""):
                fichier.write(bloc)
                digest.update(bloc)
                taille += len(bloc)
    if taille != TAILLE_ATTENDUE or digest.hexdigest().upper() != SHA256_ATTENDU:
        temporaire.unlink(missing_ok=True)
        raise SystemExit(
            f"téléchargement invalide : {taille} octets, SHA256 {digest.hexdigest().upper()}"
        )
    temporaire.replace(destination)
    print(f"téléchargé : {destination} ({taille} octets)")
    return destination


def echantillon_equilibre(lignes: list[dict[str, object]], taille: int) -> list[dict[str, object]]:
    par_label: dict[int, list[int]] = defaultdict(list)
    for index, ligne in enumerate(lignes):
        par_label[int(str(ligne["label"]))].append(index)

    hasard = random.Random(GRAINE)
    choisis: list[int] = []
    for label in sorted(par_label):
        indices = par_label[label][:]
        hasard.shuffle(indices)
        choisis.extend(indices[: taille // len(par_label)])

    restants = [index for index in range(len(lignes)) if index not in set(choisis)]
    hasard.shuffle(restants)
    choisis.extend(restants[: taille - len(choisis)])
    choisis.sort()
    return [lignes[index] for index in choisis]


def ecrire_echantillon(source: Path, destination: Path, taille: int) -> Path:
    try:
        import pyarrow.parquet as pq
    except ImportError as exc:
        raise SystemExit("pyarrow est requis : pip install -r requirements.txt") from exc

    table = pq.read_table(source, columns=["review", "label"])
    lignes = table.to_pylist()
    if len(lignes) != 20_000:
        raise SystemExit(f"nombre de lignes inattendu : {len(lignes)}")
    if any(len(str(ligne["review"])) > 2000 for ligne in lignes):
        raise SystemExit("au moins un avis dépasse la limite API de 2000 caractères")

    echantillon = echantillon_equilibre(lignes, taille)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8", newline="") as fichier:
        writer = csv.DictWriter(fichier, fieldnames=["review", "label"])
        writer.writeheader()
        writer.writerows(echantillon)
    print(
        f"échantillon : {destination} ({len(echantillon)} lignes, "
        f"{destination.stat().st_size} octets, SHA256 {sha256(destination)})"
    )
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="retélécharger le parquet")
    parser.add_argument("--taille", type=int, default=500, help="taille de l'échantillon")
    args = parser.parse_args()
    if not 1 <= args.taille <= 500:
        parser.error("--taille doit être comprise entre 1 et 500")

    source = telecharger(CHEMIN_CACHE, force=args.force)
    destination = RACINE / "data" / f"allocine_test_{args.taille}.csv"
    ecrire_echantillon(source, destination, args.taille)
    return 0


if __name__ == "__main__":
    sys.exit(main())
