"""Evaluation TP2 : scenarios nominaux, pannes injectees, metriques reelles."""
from __future__ import annotations

import json
import math
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from agent import checks, config  # noqa: E402
from agent.report import calculer_metriques, maintenant_iso, verifier_criteres  # noqa: E402
from agent.runner import ResultatScenario, executer_scenario  # noqa: E402
from agent.scenarios import charger_scenarios  # noqa: E402
from tests.fixtures.serveur_fautif import ServeurFautif  # noqa: E402

CAPTURES = {
    "S2": "tp2-t1-avis-positif.png",
    "S3": "tp2-t2-avis-negatif.png",
    "S4": "tp2-t3-abstention.png",
    "S5": "tp2-t4-texte-refuse.png",
    "S6": "tp2-t5-lot-csv.png",
}
CAPTURE_PANNE = "tp2-t6-panne-page-cassee.png"

PLAN_PANNES: tuple[tuple[str, str, str], ...] = (
    ("http_500_health", "S1", "api"),
    ("http_500_positive", "S2", "ui"),
    ("http_500_negative", "S3", "ui"),
    ("http_500_abstention", "S4", "ui"),
    ("http_500_lot", "S6", "ui"),
    ("page_cassee", "S2", "ui"),
    ("selecteur_absent", "S2", "ui"),
    ("mauvais_label_positive", "S2", "ui"),
    ("mauvais_label_negative", "S3", "ui"),
    ("json_invalide_positive", "S2", "ui"),
    ("score_limite_haut", "S2", "ui"),
    ("health_modele_absent", "S1", "api"),
    ("lot_resume_incomplet", "S6", "ui"),
    ("lenteur_api", "S1", "api"),
    ("lenteur_ui", "S2", "ui"),
)


def port_libre() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as prise:
        prise.bind(("127.0.0.1", 0))
        return int(prise.getsockname()[1])


def attendre(url: str, timeout_s: float = 90.0) -> None:
    limite = time.monotonic() + timeout_s
    derniere_erreur: Exception | None = None
    while time.monotonic() < limite:
        try:
            with urllib.request.urlopen(url, timeout=5) as reponse:
                if reponse.status == 200:
                    return
        except (urllib.error.URLError, OSError) as erreur:
            derniere_erreur = erreur
        time.sleep(0.5)
    raise RuntimeError(f"{url} indisponible apres {timeout_s:.0f}s : {derniere_erreur}")


def demarrer(commande: list[str], cwd: Path, env: dict[str, str], journal: Any) -> subprocess.Popen[bytes]:
    drapeaux = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return subprocess.Popen(
        commande,
        cwd=str(cwd),
        env=env,
        stdout=journal,
        stderr=subprocess.STDOUT,
        creationflags=drapeaux,
    )


def arreter(processus: subprocess.Popen[bytes]) -> None:
    if processus.poll() is not None:
        return
    processus.terminate()
    try:
        processus.wait(timeout=10)
    except subprocess.TimeoutExpired:
        processus.kill()
        processus.wait(timeout=5)


def p95(valeurs: list[int]) -> int:
    if not valeurs:
        return 0
    index = max(0, math.ceil(0.95 * len(valeurs)) - 1)
    return sorted(valeurs)[index]


def executer_nominaux(
    scenarios: list[dict[str, Any]],
    api_url: str,
    ui_url: str,
    repetitions: int = 3,
) -> list[list[ResultatScenario]]:
    resultats: list[list[ResultatScenario]] = []
    for numero in range(1, repetitions + 1):
        execution: list[ResultatScenario] = []
        for scenario in scenarios:
            identifiant = str(scenario["id"])
            capture = CAPTURES.get(identifiant)
            chemin = config.DOCS_CAPTURES_DIR / capture if capture else None
            if numero > 1:
                chemin = None
            execution.append(
                executer_scenario(
                    scenario,
                    api_url=api_url,
                    ui_url=ui_url,
                    capture_path=chemin,
                    dossier_cible=config.SENTIMENT_APP_DIR,
                )
            )
        resultats.append(execution)
        print(f"\nExecution nominale {numero}/{repetitions}")
        for resultat in execution:
            etat = "conforme" if resultat.conforme else "ANOMALIE"
            print(
                f"  {resultat.scenario_id:>3} | {etat:>9} | "
                f"{resultat.duree_ms:>6} ms | {checks.resumer(resultat.anomalies)}"
            )
    return resultats


def executer_pannes(
    scenarios: list[dict[str, Any]],
    api_url: str,
    ui_url: str,
) -> list[ResultatScenario]:
    par_id = {str(scenario["id"]): scenario for scenario in scenarios}
    resultats: list[ResultatScenario] = []
    print("\nPannes injectees")
    for panne, identifiant, cible in PLAN_PANNES:
        scenario = par_id[identifiant]
        capture = (
            config.DOCS_CAPTURES_DIR / CAPTURE_PANNE
            if panne == "page_cassee"
            else None
        )
        with ServeurFautif(panne) as serveur:
            resultat = executer_scenario(
                scenario,
                api_url=serveur.url if cible == "api" else api_url,
                ui_url=serveur.url if cible == "ui" else ui_url,
                capture_path=capture,
                dossier_cible=config.SENTIMENT_APP_DIR,
            )
        resultats.append(resultat)
        etat = "detectee" if not resultat.conforme else "NON DETECTEE"
        print(
            f"  {panne:>24} ({identifiant}) | {etat:>12} | "
            f"{checks.resumer(resultat.anomalies)}"
        )
    return resultats


def main() -> int:
    scenarios = charger_scenarios(config.SCENARIOS_DIR)
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    config.DOCS_CAPTURES_DIR.mkdir(parents=True, exist_ok=True)
    journal_dir = config.REPORTS_DIR / "logs"
    journal_dir.mkdir(parents=True, exist_ok=True)

    api_port = port_libre()
    ui_port = port_libre()
    api_url = f"http://127.0.0.1:{api_port}"
    ui_url = f"http://127.0.0.1:{ui_port}"
    python = config.SENTIMENT_APP_DIR / ".venv" / "Scripts" / "python.exe"
    if not python.is_file():
        raise FileNotFoundError(f"Python de sentiment-app introuvable : {python}")

    env = os.environ.copy()
    env["API_URL"] = api_url
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"

    commande_api = [
        str(python),
        "-m",
        "uvicorn",
        "api.main:app",
        "--host",
        "127.0.0.1",
        "--port",
        str(api_port),
        "--log-level",
        "warning",
    ]
    commande_ui = [
        str(python),
        "-m",
        "streamlit",
        "run",
        "ui/app.py",
        "--server.address",
        "127.0.0.1",
        "--server.port",
        str(ui_port),
        "--server.headless",
        "true",
        "--browser.gatherUsageStats",
        "false",
    ]

    with (
        (journal_dir / "api.log").open("w", encoding="utf-8") as log_api,
        (journal_dir / "ui.log").open("w", encoding="utf-8") as log_ui,
    ):
        processus_api = demarrer(commande_api, config.SENTIMENT_APP_DIR, env, log_api)
        processus_ui = demarrer(commande_ui, config.SENTIMENT_APP_DIR, env, log_ui)
        try:
            attendre(api_url + "/health")
            attendre(ui_url + "/_stcore/health")
            print(f"API : {api_url}")
            print(f"UI  : {ui_url}")
            resultats_reps = executer_nominaux(scenarios, api_url, ui_url)
            resultats_fautifs = executer_pannes(scenarios, api_url, ui_url)
        finally:
            arreter(processus_ui)
            arreter(processus_api)

    premiere = resultats_reps[0]
    resultats_sains = [resultat for execution in resultats_reps for resultat in execution]
    faux_positifs = sum(1 for resultat in resultats_sains if not resultat.conforme)
    durees = [resultat.duree_ms for resultat in resultats_sains]
    metriques = calculer_metriques(
        premiere,
        resultats_fautifs,
        total_pannes=len(PLAN_PANNES),
        total_sains=len(resultats_sains),
        faux_positifs=faux_positifs,
        p95_ms=p95(durees),
        durees_toutes_executions_ms=durees,
    )
    criteres = verifier_criteres(metriques)

    rapport: dict[str, Any] = {
        "genere_le": maintenant_iso(),
        "application": {
            "dossier": str(config.SENTIMENT_APP_DIR),
            "api_url": api_url,
            "ui_url": ui_url,
        },
        "executions_nominales": [
            [resultat.vers_dict() for resultat in execution]
            for execution in resultats_reps
        ],
        "pannes": [resultat.vers_dict() for resultat in resultats_fautifs],
        "metriques": metriques,
        "criteres": criteres,
    }
    chemin_evaluation = config.REPORTS_DIR / "evaluation.json"
    chemin_evaluation.write_text(
        json.dumps(rapport, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    chemin_metrics = config.REPORTS_DIR / "metrics.json"
    chemin_metrics.write_text(
        json.dumps(metriques, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print("\nMetriques")
    print(f"  detection          : {metriques['detections']}/{metriques['total_pannes']}"
          f" ({metriques['taux_detection']:.0%})")
    print(f"  faux positifs      : {metriques['faux_positifs']}/{metriques['total_scenarios_sains']}"
          f" ({metriques['taux_faux_positifs']:.0%})")
    print(f"  duree totale       : {metriques['duree_totale_ms']} ms")
    print(f"  duree moyenne 1re  : {metriques['duree_moyenne_ms']} ms")
    print(
        "  duree moyenne 18   : "
        f"{metriques['duree_moyenne_toutes_executions_ms']} ms"
    )
    print(f"  p95                : {metriques['p95_ms']} ms")
    print("\nCriteres")
    for nom, reussi in criteres.items():
        print(f"  {nom:>12} : {'OK' if reussi else 'ECHEC'}")
    print(f"\nRapports : {chemin_evaluation} et {chemin_metrics}")
    return 0 if all(criteres.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
