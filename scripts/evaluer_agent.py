"""Evaluation TP2 sur avis Allocine reels et cibles externes documentees."""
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

from agent import app_locale, checks, cibles, config  # noqa: E402
from agent.report import (  # noqa: E402
    calculer_metriques,
    enregistrer_run,
    maintenant_iso,
    verifier_criteres,
)
from agent.runner import ResultatScenario  # noqa: E402

AVIS_PATH = config.ROOT / "data" / "allocine_test_500.csv"
VERITE_PATH = config.ROOT / "data" / "verite_terrain.json"
NOMBRE_RUNS = 3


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


def demarrer(
    commande: list[str], cwd: Path, env: dict[str, str], journal: Any
) -> subprocess.Popen[bytes]:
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


def executer_une_evaluation(
    numero: int,
    api_url: str,
    ui_url: str,
    avis: list[dict[str, str]],
) -> tuple[dict[str, Any], dict[str, Any], list[ResultatScenario], list[ResultatScenario]]:
    debut = time.perf_counter()
    defauts, controles = cibles.executer_cibles_reelles(VERITE_PATH)
    capture = config.DOCS_CAPTURES_DIR / "tp2-allocs-ui.png" if numero == 1 else None
    controles.extend(
        [
            app_locale.evaluer_contrat_api(api_url, avis),
            app_locale.evaluer_contrat_ui(ui_url, avis[0], capture_path=capture),
        ]
    )
    defauts_testes = [resultat for resultat in defauts if resultat.details.get("teste", True)]
    controles_testes = [
        resultat for resultat in controles if resultat.details.get("teste", True)
    ]
    faux_positifs = sum(1 for resultat in controles_testes if not resultat.conforme)
    durees = [resultat.duree_ms for resultat in controles_testes]
    metriques = calculer_metriques(
        controles_testes,
        defauts_testes,
        total_pannes=len(defauts_testes),
        total_sains=len(controles_testes),
        faux_positifs=faux_positifs,
        p95_ms=p95(durees),
        durees_toutes_executions_ms=durees,
    )
    metriques["genere_le"] = maintenant_iso()
    metriques["total_defauts_documentes"] = len(defauts)
    metriques["defauts_indisponibles"] = len(defauts) - len(defauts_testes)
    metriques["total_controles_documentes"] = len(controles)
    metriques["controles_indisponibles"] = len(controles) - len(controles_testes)
    metriques["duree_evaluation_ms"] = int((time.perf_counter() - debut) * 1000)
    criteres = verifier_criteres(metriques)

    allocs_api = next(resultat for resultat in controles if resultat.scenario_id == "A1")
    allocs_ui = next(resultat for resultat in controles if resultat.scenario_id == "A2")
    rapport: dict[str, Any] = {
        "genere_le": maintenant_iso(),
        "execution": {
            "numero": numero,
            "sur": NOMBRE_RUNS,
            "api_url": api_url,
            "ui_url": ui_url,
            "duree_evaluation_ms": metriques["duree_evaluation_ms"],
        },
        "donnees": {
            "fichier": str(AVIS_PATH.relative_to(config.ROOT)),
            "avis": len(avis),
            "source": "data/SOURCES.md",
        },
        "cibles": {
            "sauce_demo": cibles.SAUCE_URL,
            "the_internet": cibles.INTERNET_URL,
            "verite_terrain": str(VERITE_PATH.relative_to(config.ROOT)),
        },
        "defauts": [resultat.vers_dict() for resultat in defauts],
        "controles": [resultat.vers_dict() for resultat in controles],
        "allocs": {
            "api": allocs_api.details,
            "ui": allocs_ui.details,
        },
        "metriques": metriques,
        "criteres": criteres,
    }
    return rapport, metriques, defauts, controles


def afficher_resultats(
    numero: int,
    metriques: dict[str, Any],
    criteres: dict[str, bool],
    defauts: list[ResultatScenario],
    controles: list[ResultatScenario],
) -> None:
    print(f"\nEvaluation {numero}/{NOMBRE_RUNS}")
    print("  Defauts documentes")
    for resultat in defauts:
        if not resultat.details.get("teste", True):
            etat = "INDISPONIBLE"
        elif not resultat.conforme:
            etat = "DETECTE"
        else:
            etat = "NON DETECTE"
        print(
            f"    {resultat.scenario_id:>3} | {etat:>12} | "
            f"{resultat.duree_ms:>6} ms | {checks.resumer(resultat.anomalies)}"
        )
    print("  Controles sains")
    for resultat in controles:
        if not resultat.details.get("teste", True):
            etat = "INDISPONIBLE"
        else:
            etat = "CONFORME" if resultat.conforme else "FAUX POSITIF"
        print(
            f"    {resultat.scenario_id:>3} | {etat:>12} | "
            f"{resultat.duree_ms:>6} ms | {checks.resumer(resultat.anomalies)}"
        )
    print(
        f"  Metriques : detection {metriques['detections']}/{metriques['total_pannes']} "
        f"({metriques['taux_detection']:.0%}), faux positifs "
        f"{metriques['faux_positifs']}/{metriques['total_scenarios_sains']} "
        f"({metriques['taux_faux_positifs']:.0%}), "
        f"duree controles {metriques['duree_totale_ms']} ms"
    )
    print(f"  Criteres : {'OK' if all(criteres.values()) else 'ECHEC'} {criteres}")


def main() -> int:
    if not AVIS_PATH.is_file():
        raise FileNotFoundError(
            f"echantillon Allocine absent : {AVIS_PATH}; lancer scripts/telecharger_donnees.py"
        )
    avis = app_locale.charger_avis(AVIS_PATH)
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

    criteres_runs: list[dict[str, bool]] = []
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
            print(f"Donnees : {len(avis)} avis Allocine ({AVIS_PATH.name})")
            for numero in range(1, NOMBRE_RUNS + 1):
                rapport, metriques, defauts, controles = executer_une_evaluation(
                    numero, api_url, ui_url, avis
                )
                criteres_runs.append(rapport["criteres"])
                chemin_run = config.REPORTS_DIR / f"evaluation_run_{numero}.json"
                chemin_run.write_text(
                    json.dumps(rapport, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
                (config.REPORTS_DIR / "evaluation.json").write_text(
                    json.dumps(rapport, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
                enregistrer_run(config.REPORTS_DIR / "metrics.json", metriques)
                afficher_resultats(numero, metriques, rapport["criteres"], defauts, controles)
        finally:
            arreter(processus_ui)
            arreter(processus_api)

    historique = json.loads(
        (config.REPORTS_DIR / "metrics.json").read_text(encoding="utf-8")
    )
    print("\nResume des runs")
    print(json.dumps(historique["resume"], ensure_ascii=False, indent=2))
    print("\nCriteres finaux")
    for numero, criteres in enumerate(criteres_runs, start=1):
        print(f"  run {numero} : {'OK' if all(criteres.values()) else 'ECHEC'} {criteres}")
    return 0 if all(all(criteres.values()) for criteres in criteres_runs) else 1


if __name__ == "__main__":
    raise SystemExit(main())
