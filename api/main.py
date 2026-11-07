"""API FastAPI de l'agent QA : sante, lancement et suivi des executions."""
from __future__ import annotations

from collections.abc import Callable, Mapping
from pathlib import Path
from threading import Lock
from typing import Any

from fastapi import BackgroundTasks, FastAPI, HTTPException, status

from agent import __version__, config, report, runner
from agent.scenarios import ScenarioInvalide, charger_scenarios
from agent.targets import Cible, CibleInvalide, charger_toutes_cibles
from api.schemas import DemandeRun, Erreur, EtatRun, Sante

Executeur = Callable[[dict[str, Any], Cible], runner.ResultatScenario]


def cibles_par_defaut() -> dict[str, Cible]:
    """Toutes les cibles declarees dans cibles/ forment la liste blanche."""
    return charger_toutes_cibles()


def _executeur_defaut(
    scenario: dict[str, Any], cible: Cible
) -> runner.ResultatScenario:
    return runner.executer_scenario(scenario, cible=cible)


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
) -> FastAPI:
    """Construit l'application avec une liste blanche et un executeur injectables."""
    liste_cibles = dict(cibles) if cibles is not None else cibles_par_defaut()
    executer = executeur or _executeur_defaut
    dossier_rapports = reports_dir or config.REPORTS_DIR
    runs: dict[str, EtatRun] = {}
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

    return application


try:
    app = creer_app()
except CibleInvalide:
    app = creer_app({})
