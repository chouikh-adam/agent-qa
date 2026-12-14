"""Interface en ligne de commande de l'agent QA."""
from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Sequence
from dataclasses import replace
from pathlib import Path

import uvicorn

from agent import __version__, config, explorateur, generateur, report, runner
from agent.latence import ReferenceLatence
from agent.scenarios import ScenarioInvalide, charger_scenarios
from agent.targets import Cible, CibleInvalide, charger_cible, lister_cibles


def _version(_: argparse.Namespace) -> int:
    print(f"agent-qa {__version__}")
    return 0


def _liste_cibles() -> int:
    noms = lister_cibles()
    if not noms:
        print(f"Aucune cible dans {config.CIBLES_DIR}", file=sys.stderr)
        return 2
    for nom in noms:
        try:
            cible = charger_cible(nom)
            description = f" - {cible.description}" if cible.description else ""
            print(f"{cible.nom}{description}")
        except CibleInvalide as erreur:
            print(f"{nom} - INVALIDE : {erreur}", file=sys.stderr)
    return 0


def _cible_execution(args: argparse.Namespace) -> Cible:
    nom = args.cible or "sentiment-app"
    cible = charger_cible(nom)
    if args.dossier_scenarios is not None:
        cible = replace(cible, scenarios_dir=args.dossier_scenarios)
    if args.api_url is not None:
        cible = replace(cible, api_url=args.api_url)
    if args.ui_url is not None:
        cible = replace(cible, ui_url=args.ui_url)
    if args.dossier_cible is not None:
        cible = replace(cible, dossier_cible=args.dossier_cible)
    return cible


def _generer(args: argparse.Namespace) -> int:
    try:
        chemins = generateur.generer(
            args.spec, args.sortie, force=args.force
        )
    except (generateur.SpecInvalide, OSError) as erreur:
        print(f"Erreur de generation : {erreur}", file=sys.stderr)
        return 2
    for chemin in chemins:
        print(f"Genere : {chemin}")
    print(f"Scenarios generes : {len(chemins)}")
    return 0


def _explorer(args: argparse.Namespace) -> int:
    dossier = args.sortie or Path.cwd() / "reports" / "explo"
    captures = args.captures_dir or dossier / "captures"
    options = explorateur.OptionsExploration(
        profondeur=args.profondeur,
        max_pages=args.max_pages,
        timeout_ms=args.timeout_ms,
        delai_s=args.delai,
        max_liens_par_page=args.max_liens_par_page,
        captures_dir=captures,
        headless=not args.affiche,
    )
    try:
        resultat = explorateur.explorer(args.url, options)
        rapport = explorateur.ecrire_rapport_exploration(resultat, dossier)
    except (explorateur.ErreurExploration, OSError, ValueError) as erreur:
        print(f"Erreur d'exploration : {erreur}", file=sys.stderr)
        return 2
    except Exception as erreur:  # noqa: BLE001 - message CLI sans trace brute
        print(
            f"Erreur d'exploration : {type(erreur).__name__}: {erreur}",
            file=sys.stderr,
        )
        return 2

    resume = rapport["resume"]
    print(
        f"Exploration : {resume['pages_visitees']} page(s), "
        f"{resume['anomalies']} anomalie(s), {resume['duree_ms']} ms"
    )
    print(f"Rapport : {dossier / 'exploration.json'}")
    print(f"Captures : {captures}")
    if resultat.interruption:
        print(
            f"Exploration interrompue : {resultat.interruption}",
            file=sys.stderr,
        )
        return 1
    return 0


def _jeton(args: argparse.Namespace) -> int:
    try:
        print(explorateur.jeton_pour_domaine(args.domaine))
    except (explorateur.ErreurExploration, OSError, ValueError) as erreur:
        print(f"Erreur de jeton : {erreur}", file=sys.stderr)
        return 2
    return 0


def _run(args: argparse.Namespace) -> int:
    if args.liste_cibles:
        return _liste_cibles()
    try:
        cible = _cible_execution(args)
        disponibles = charger_scenarios(cible.scenarios_dir)
    except (CibleInvalide, ScenarioInvalide, OSError) as erreur:
        print(f"Erreur de chargement de la cible : {erreur}", file=sys.stderr)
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

    manquantes = cible.urls_secrets_manquants()
    if manquantes and any(par_id[identifiant]["type"] == "ui" for identifiant in demandes):
        print(
            f"Authentification impossible pour {cible.nom!r} : variables "
            f"d'environnement absentes {', '.join(manquantes)}",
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
                cible=cible,
                capture_path=capture,
                reference_latence=reference,
                actif_relatif=args.relatif,
            )
        )

    sortie = args.sortie or (
        Path.cwd() / "reports" / "cli" / cible.nom / "rapport.json"
    )
    report.ecrire_rapport(resultats, sortie, cible=cible)

    for resultat in resultats:
        verdict = "conforme" if resultat.conforme else "anomalie"
        print(
            f"{resultat.scenario_id} {verdict} {resultat.duree_ms} ms "
            f"({len(resultat.anomalies)} anomalie(s), "
            f"{len(resultat.avertissements)} avertissement(s))"
        )
    conformes = sum(1 for resultat in resultats if resultat.conforme)
    print(f"Cible : {cible.nom}")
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

    generation = sous_commandes.add_parser(
        "generer",
        help="Genere des scenarios JSON valides depuis une specification Markdown.",
    )
    generation.add_argument(
        "--spec",
        type=Path,
        required=True,
        help="Fichier Markdown de specification, par exemple docs/specs/the-internet.md.",
    )
    generation.add_argument(
        "--sortie",
        type=Path,
        required=True,
        help="Dossier de sortie des scenarios JSON.",
    )
    generation.add_argument(
        "--force",
        action="store_true",
        help="Remplace les scenarios deja presents dans le dossier de sortie.",
    )
    generation.set_defaults(action=_generer)

    execution = sous_commandes.add_parser(
        "run",
        help="Execute des scenarios d'une cible et ecrit un rapport JSON, Markdown, HTML et PDF.",
    )
    execution.add_argument(
        "--cible",
        default=None,
        help="Nom de la cible dans cibles/<nom>.json (defaut : sentiment-app).",
    )
    execution.add_argument(
        "--liste-cibles",
        action="store_true",
        help="Liste les cibles disponibles puis s'arrete.",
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
        help="Surcharge le dossier des fichiers JSON de scenarios.",
    )
    execution.add_argument("--api-url", default=None)
    execution.add_argument("--ui-url", default=None)
    execution.add_argument(
        "--dossier-cible",
        type=Path,
        default=None,
        help="Surcharge le dossier de l'application cible.",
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

    exploration = sous_commandes.add_parser(
        "explorer",
        help="Explore un site autorise et ecrit un rapport JSON, Markdown, HTML et PDF.",
    )
    exploration.add_argument("url", help="URL de depart http ou https.")
    exploration.add_argument(
        "--profondeur",
        type=int,
        default=2,
        help="Profondeur maximale depuis la page de depart (defaut : 2).",
    )
    exploration.add_argument(
        "--max-pages",
        type=int,
        default=20,
        help="Nombre maximal de pages visitees (defaut : 20).",
    )
    exploration.add_argument(
        "--timeout-ms",
        type=int,
        default=30000,
        help="Delai maximal par navigation en millisecondes.",
    )
    exploration.add_argument(
        "--delai",
        type=float,
        default=1.0,
        help="Pause minimale entre deux pages en secondes.",
    )
    exploration.add_argument(
        "--max-liens-par-page",
        type=int,
        default=5,
        help="Nombre maximal de liens verifies par page.",
    )
    exploration.add_argument(
        "--sortie",
        type=Path,
        default=None,
        help="Dossier du rapport (defaut : reports/explo).",
    )
    exploration.add_argument(
        "--captures-dir",
        type=Path,
        default=None,
        help="Dossier des captures (defaut : <sortie>/captures).",
    )
    exploration.add_argument(
        "--affiche",
        action="store_true",
        help="Ouvre Chromium en mode visible.",
    )
    exploration.set_defaults(action=_explorer)

    jeton = sous_commandes.add_parser(
        "jeton",
        help="Affiche ou cree le jeton de verification d'un domaine.",
    )
    jeton.add_argument("domaine", help="Domaine nu, par exemple exemple.test.")
    jeton.set_defaults(action=_jeton)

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
