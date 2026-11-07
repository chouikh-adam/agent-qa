"""Interface en ligne de commande de l'agent QA."""
from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

import uvicorn

from agent import __version__, config, report, runner
from agent.latence import ReferenceLatence
from agent.scenarios import ScenarioInvalide, charger_scenarios


def _version(_: argparse.Namespace) -> int:
    print(f"agent-qa {__version__}")
    return 0


def _run(args: argparse.Namespace) -> int:
    dossier = args.dossier_scenarios or config.SCENARIOS_DIR
    try:
        disponibles = charger_scenarios(dossier)
    except (ScenarioInvalide, OSError) as erreur:
        print(f"Erreur de chargement des scenarios : {erreur}", file=sys.stderr)
        return 2

    par_id = {str(scenario["id"]): scenario for scenario in disponibles}
    demandes = list(args.scenarios or sorted(par_id))
    inconnus = sorted(set(demandes) - set(par_id))
    if inconnus:
        print(
            f"Scenarios inconnus : {', '.join(inconnus)}. "
            f"Disponibles : {', '.join(sorted(par_id))}",
            file=sys.stderr,
        )
        return 2

    reference = (
        ReferenceLatence(args.reference_api_ms, args.reference_ui_ms)
        if args.relatif
        else None
    )
    captures = args.captures_dir
    resultats: list[runner.ResultatScenario] = []
    for identifiant in demandes:
        scenario = par_id[identifiant]
        capture = captures / f"{identifiant}.png" if captures else None
        resultats.append(
            runner.executer_scenario(
                scenario,
                api_url=args.api_url,
                ui_url=args.ui_url,
                capture_path=capture,
                dossier_cible=args.dossier_cible,
                reference_latence=reference,
                actif_relatif=args.relatif,
            )
        )

    sortie = args.sortie or (Path.cwd() / "reports" / "cli" / "rapport.json")
    report.ecrire_rapport(resultats, sortie)

    for resultat in resultats:
        verdict = "conforme" if resultat.conforme else "anomalie"
        print(
            f"{resultat.scenario_id} {verdict} {resultat.duree_ms} ms "
            f"({len(resultat.anomalies)} anomalie(s))"
        )
    conformes = sum(1 for resultat in resultats if resultat.conforme)
    print(f"Resultat : {conformes}/{len(resultats)} conformes")
    print(f"Rapport : {sortie}")
    return 0 if conformes == len(resultats) else 1


def _serve(args: argparse.Namespace) -> int:
    uvicorn.run("api.main:app", host=args.host, port=args.port, reload=args.reload)
    return 0


def construire_parseur() -> argparse.ArgumentParser:
    """Construit le parseur de la commande `agent-qa`."""
    parseur = argparse.ArgumentParser(
        prog="agent-qa",
        description="Agent QA logiciel : execution de scenarios et API de suivi.",
    )
    parseur.add_argument(
        "--version",
        action="version",
        version=f"agent-qa {__version__}",
    )
    sous_commandes = parseur.add_subparsers(dest="commande", required=True)

    version = sous_commandes.add_parser("version", help="Affiche la version installee.")
    version.set_defaults(action=_version)

    execution = sous_commandes.add_parser(
        "run",
        help="Execute des scenarios et ecrit un rapport JSON.",
    )
    execution.add_argument(
        "--scenario",
        action="append",
        dest="scenarios",
        metavar="ID",
        help="Scenario a executer ; option repetable, tous par defaut.",
    )
    execution.add_argument(
        "--dossier-scenarios",
        type=Path,
        default=None,
        help="Dossier des fichiers JSON de scenarios.",
    )
    execution.add_argument("--api-url", default=config.DEFAULT_API_URL)
    execution.add_argument("--ui-url", default=config.DEFAULT_UI_URL)
    execution.add_argument(
        "--dossier-cible",
        type=Path,
        default=config.SENTIMENT_APP_DIR,
        help="Dossier de l'application cible, pour les fichiers CSV.",
    )
    execution.add_argument(
        "--sortie",
        type=Path,
        default=None,
        help="Chemin du rapport JSON produit.",
    )
    execution.add_argument(
        "--captures-dir",
        type=Path,
        default=None,
        help="Dossier des captures d'ecran des scenarios UI.",
    )
    execution.add_argument(
        "--relatif",
        action="store_true",
        help="Active le seuil de lenteur relatif aux references fournies.",
    )
    execution.add_argument("--reference-api-ms", type=int, default=0)
    execution.add_argument("--reference-ui-ms", type=int, default=0)
    execution.set_defaults(action=_run)

    serveur = sous_commandes.add_parser(
        "serve",
        help="Demarre l'API FastAPI de l'agent.",
    )
    serveur.add_argument("--host", default="127.0.0.1")
    serveur.add_argument("--port", type=int, default=8100)
    serveur.add_argument("--reload", action="store_true")
    serveur.set_defaults(action=_serve)
    return parseur


def main(argv: Sequence[str] | None = None) -> int:
    """Point d'entree de la commande `agent-qa`."""
    parseur = construire_parseur()
    args = parseur.parse_args(argv)
    action: Callable[[argparse.Namespace], int] = args.action
    return action(args)


if __name__ == "__main__":
    raise SystemExit(main())
