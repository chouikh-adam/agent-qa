"""API FastAPI de l'agent QA : sante, lancement et suivi des executions."""
from __future__ import annotations

from collections.abc import Callable, Mapping
from pathlib import Path
from threading import Lock
from typing import Any

from fastapi import BackgroundTasks, FastAPI, HTTPException, status

from agent import __version__, config, explorateur, report, runner
from agent.scenarios import ScenarioInvalide, charger_scenarios
from agent.targets import Cible, CibleInvalide, charger_toutes_cibles
from api.schemas import (
    DemandeExploration,
    DemandeRun,
    DemandeVerification,
    Erreur,
    EtatExploration,
    EtatRun,
    Sante,
)

Executeur = Callable[[dict[str, Any], Cible], runner.ResultatScenario]
Explorateur = Callable[
    [str, explorateur.OptionsExploration], explorateur.ResultatExploration
]


def _rapport_resume(chemin: Path) -> dict[str, Any] | None:
    try:
        rapport = report.charger_rapport(chemin)
    except (OSError, ValueError):
        return None
    cible = rapport.get("cible")
    nom_cible = cible.get("nom") if isinstance(cible, dict) else None
    resume = rapport.get("resume")
    fichiers = rapport.get("fichiers")
    return {
        "id": chemin.stem,
        "cible": nom_cible,
        "genere_le": rapport.get("genere_le"),
        "verdict": rapport.get("verdict"),
        "resume": resume if isinstance(resume, dict) else {},
        "fichiers": fichiers if isinstance(fichiers, dict) else {},
    }


def cibles_par_defaut() -> dict[str, Cible]:
    """Toutes les cibles declarees dans cibles/ forment la liste blanche."""
    return charger_toutes_cibles()


def _executeur_defaut(
    scenario: dict[str, Any], cible: Cible
) -> runner.ResultatScenario:
    return runner.executer_scenario(scenario, cible=cible)


def _explorateur_defaut(
    url: str, options: explorateur.OptionsExploration
) -> explorateur.ResultatExploration:
    return explorateur.explorer(url, options)


def _horodatage() -> str:
    return report.maintenant_iso()


def _description_cible(cible: Cible) -> dict[str, Any]:
    try:
        scenarios = [
            {"id": scenario["id"], "nom": scenario["nom"], "type": scenario["type"]}
            for scenario in charger_scenarios(cible.scenarios_dir)
        ]
    except ScenarioInvalide:
        scenarios = []
    return {
        "nom": cible.nom,
        "description": cible.description,
        "base_url": cible.base_url,
        "authentification_requise": cible.authentification is not None,
        "scenarios": scenarios,
    }


def creer_app(
    cibles: Mapping[str, Cible] | None = None,
    executeur: Executeur | None = None,
    reports_dir: Path | None = None,
    moteur_exploration: Explorateur | None = None,
    explorations_dir: Path | None = None,
) -> FastAPI:
    """Construit l'application avec des dependances injectables."""
    liste_cibles = dict(cibles) if cibles is not None else cibles_par_defaut()
    executer = executeur or _executeur_defaut
    explorer = moteur_exploration or _explorateur_defaut
    dossier_rapports = reports_dir or config.REPORTS_DIR
    dossier_explorations = explorations_dir or dossier_rapports / "explo"
    runs: dict[str, EtatRun] = {}
    explorations: dict[str, EtatExploration] = {}
    verrou = Lock()

    application = FastAPI(
        title="Agent QA logiciel",
        version=__version__,
        description="API de lancement et de suivi des scenarios de l'agent QA.",
    )

    def _maj(identifiant: str, **champs: Any) -> None:
        with verrou:
            etat = runs[identifiant]
            runs[identifiant] = etat.model_copy(update=champs)

    def _executer(
        identifiant: str,
        cible: Cible,
        scenarios: list[dict[str, Any]],
    ) -> None:
        _maj(identifiant, statut="en_cours", demarre_le=_horodatage())
        try:
            resultats = [executer(scenario, cible) for scenario in scenarios]
            chemin = dossier_rapports / "runs" / f"{identifiant}.json"
            rapport = report.ecrire_rapport(resultats, chemin, cible=cible)
            _maj(
                identifiant,
                statut="termine",
                termine_le=_horodatage(),
                rapport=rapport,
            )
        except Exception as erreur:  # noqa: BLE001 - l'etat doit rester consultable
            _maj(
                identifiant,
                statut="echoue",
                termine_le=_horodatage(),
                erreur=f"{type(erreur).__name__}: {erreur}",
            )

    def _maj_exploration(identifiant: str, **champs: Any) -> None:
        with verrou:
            etat = explorations[identifiant]
            explorations[identifiant] = etat.model_copy(update=champs)

    def _executer_exploration(
        identifiant: str, demande: DemandeExploration
    ) -> None:
        _maj_exploration(identifiant, statut="en_cours", demarre_le=_horodatage())
        dossier = dossier_explorations / identifiant
        options = explorateur.OptionsExploration(
            profondeur=demande.profondeur,
            max_pages=demande.max_pages,
            timeout_ms=demande.timeout_ms,
            captures_dir=dossier / "captures" if demande.captures else None,
            attendus=tuple(
                explorateur.AttenduPersonnalise(
                    type=attendu.type,
                    valeur=attendu.valeur,
                )
                for attendu in demande.attendus
            ),
        )
        try:
            resultat = explorer(demande.url, options)
            rapport = explorateur.ecrire_rapport_exploration(resultat, dossier)
            if resultat.interruption:
                _maj_exploration(
                    identifiant,
                    statut="echoue",
                    termine_le=_horodatage(),
                    erreur=resultat.interruption,
                    rapport=rapport,
                )
            else:
                _maj_exploration(
                    identifiant,
                    statut="termine",
                    termine_le=_horodatage(),
                    rapport=rapport,
                )
        except Exception as erreur:  # noqa: BLE001 - l'etat doit rester consultable
            _maj_exploration(
                identifiant,
                statut="echoue",
                termine_le=_horodatage(),
                erreur=f"{type(erreur).__name__}: {erreur}",
            )

    @application.get("/health", response_model=Sante)
    def sante() -> Sante:
        return Sante(
            version=__version__,
            cibles=sorted(liste_cibles),
            horodatage=_horodatage(),
        )

    @application.get("/cibles")
    def lister_cibles_api() -> list[dict[str, Any]]:
        return [
            _description_cible(liste_cibles[nom]) for nom in sorted(liste_cibles)
        ]

    @application.get("/rapports")
    def lister_rapports() -> list[dict[str, Any]]:
        dossier = dossier_rapports / "runs"
        if not dossier.is_dir():
            return []
        rapports = [
            resume
            for chemin in dossier.glob("*.json")
            if (resume := _rapport_resume(chemin)) is not None
        ]
        return sorted(
            rapports,
            key=lambda item: str(item.get("genere_le") or ""),
            reverse=True,
        )

    @application.get("/rapports/{identifiant}")
    def lire_rapport(identifiant: str) -> dict[str, Any]:
        if not identifiant.replace("-", "").replace("_", "").isalnum():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rapport inconnu : {identifiant}",
            )
        chemin = dossier_rapports / "runs" / f"{identifiant}.json"
        if not chemin.is_file():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rapport inconnu : {identifiant}",
            )
        try:
            return report.charger_rapport(chemin)
        except (OSError, ValueError) as erreur:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Rapport illisible : {erreur}",
            ) from erreur

    @application.get("/metrics")
    def lire_metriques() -> dict[str, Any]:
        try:
            return report.lire_metrics(dossier_rapports / "metrics.json")
        except ValueError as erreur:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Metriques illisibles : {erreur}",
            ) from erreur

    @application.post(
        "/runs",
        response_model=EtatRun,
        status_code=status.HTTP_202_ACCEPTED,
        responses={422: {"model": Erreur}},
    )
    def lancer_run(
        demande: DemandeRun, taches: BackgroundTasks
    ) -> EtatRun:
        cible = liste_cibles.get(demande.cible)
        if cible is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=(
                    f"Cible non autorisee : {demande.cible!r}. "
                    f"Cibles autorisees : {sorted(liste_cibles)}"
                ),
            )
        try:
            disponibles = charger_scenarios(cible.scenarios_dir)
        except (ScenarioInvalide, OSError) as erreur:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Scenarios de la cible invalides : {erreur}",
            ) from erreur
        par_id = {str(scenario["id"]): scenario for scenario in disponibles}
        demandes = demande.scenarios or sorted(par_id)
        inconnus = sorted(set(demandes) - set(par_id))
        if inconnus:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Scenarios inconnus pour {cible.nom!r} : {inconnus}",
            )
        scenarios = [par_id[identifiant] for identifiant in demandes]
        identifiant = f"run-{len(runs) + 1:04d}"
        etat = EtatRun(
            id=identifiant,
            cible=cible.nom,
            statut="en_attente",
            scenarios=demandes,
            cree_le=_horodatage(),
        )
        with verrou:
            runs[identifiant] = etat
        taches.add_task(_executer, identifiant, cible, scenarios)
        return etat

    @application.get(
        "/runs/{identifiant}",
        response_model=EtatRun,
        responses={404: {"model": Erreur}},
    )
    def lire_run(identifiant: str) -> EtatRun:
        with verrou:
            etat = runs.get(identifiant)
        if etat is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Run inconnu : {identifiant}",
            )
        return etat

    @application.post(
        "/verification",
        responses={422: {"model": Erreur}},
    )
    def preparer_verification(demande: DemandeVerification) -> dict[str, str]:
        try:
            domaine = explorateur.normaliser_domaine(demande.url)
            jeton = explorateur.jeton_pour_domaine(domaine)
        except (explorateur.ErreurExploration, OSError, ValueError) as erreur:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Verification impossible : {erreur}",
            ) from erreur
        return {
            "domaine": domaine,
            "fichier": f"https://{domaine}/.well-known/agent-qa.txt",
            "jeton": jeton,
        }

    @application.post(
        "/explorations",
        response_model=EtatExploration,
        status_code=status.HTTP_202_ACCEPTED,
        responses={422: {"model": Erreur}},
    )
    def lancer_exploration(
        demande: DemandeExploration, taches: BackgroundTasks
    ) -> EtatExploration:
        identifiant = f"explo-{len(explorations) + 1:04d}"
        etat = EtatExploration(
            id=identifiant,
            url=demande.url,
            statut="en_attente",
            profondeur=demande.profondeur,
            max_pages=demande.max_pages,
            cree_le=_horodatage(),
        )
        with verrou:
            explorations[identifiant] = etat
        taches.add_task(_executer_exploration, identifiant, demande)
        return etat

    @application.get(
        "/explorations/{identifiant}",
        response_model=EtatExploration,
        responses={404: {"model": Erreur}},
    )
    def lire_exploration(identifiant: str) -> EtatExploration:
        with verrou:
            etat = explorations.get(identifiant)
        if etat is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Exploration inconnue : {identifiant}",
            )
        return etat

    return application


try:
    app = creer_app()
except CibleInvalide:
    app = creer_app({})
