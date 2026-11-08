"""Telecharge le jeu Allocine dans le cache et affiche un echantillon deterministe."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from agent.donnees import (  # noqa: E402
    GRAINE_DEFAUT,
    TAILLE_ECHANTILLON_DEFAUT,
    DonneesIndisponibles,
    charger_jeu,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="retelecharger le parquet")
    parser.add_argument(
        "--taille",
        type=int,
        default=TAILLE_ECHANTILLON_DEFAUT,
        help="taille de l'echantillon",
    )
    parser.add_argument(
        "--graine",
        type=int,
        default=GRAINE_DEFAUT,
        help="graine du tirage aleatoire",
    )
    parser.add_argument(
        "--csv",
        type=Path,
        help="ecrire aussi un CSV d'exemple (jamais utilise pour les metriques)",
    )
    args = parser.parse_args()
    try:
        jeu = charger_jeu(taille=args.taille, graine=args.graine, force=args.force)
    except (DonneesIndisponibles, ValueError) as erreur:
        print(f"erreur : {erreur}", file=sys.stderr)
        return 1

    print(f"source : {jeu.url}")
    print(f"statut HTTP : {jeu.statut_http}")
    print(f"cache : {jeu.source} ({jeu.taille_octets} octets)")
    print(f"SHA256 : {jeu.sha256}")
    print(f"echantillon : {len(jeu.lignes)} avis, graine {jeu.graine}")
    if args.csv is not None:
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        with args.csv.open("w", encoding="utf-8", newline="") as fichier:
            writer = csv.DictWriter(fichier, fieldnames=["review", "label"])
            writer.writeheader()
            writer.writerows(jeu.lignes)
        print(f"exemple documentaire : {args.csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
