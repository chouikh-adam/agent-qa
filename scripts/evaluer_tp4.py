"""Evaluation TP4 : trois runs au seuil absolu, puis trois au seuil relatif."""
from __future__ import annotations

import json
import os
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from statistics import median
from typing import Any

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from agent import config, latence, scenarios  # noqa: E402
from agent.calibration import calibrer  # noqa: E402
from agent.latence import ReferenceLatence  # noqa: E402
from agent.runner import ResultatScenario, executer_scenario  # noqa: E402
from scripts.evaluer_agent import (  # noqa: E402
    arreter,
    attendre,
    demarrer,
    p95,
    port_libre,
)

NOMBRE_RUNS = 3
MODES = ("absolu", "relatif")
SCENARIOS_DIR = config.ROOT / "scenarios"


def charger_scenarios() -> list[dict[str, Any]]:
    chemins = sorted(SCENARIOS_DIR.glob("*.json"))
    if not chemins:
        raise FileNotFoundError(f"aucun scenario dans {SCENARIOS_DIR}")
    return [scenarios.charger_scenario(chemin) for chemin in chemins]


def seuil_scenario(
    scenario: dict[str, Any],
    reference: ReferenceLatence,
    actif_relatif: bool,
) -> int:
    seuil = latence.seuil_latence(
        str(scenario["type"]), reference, actif=actif_relatif
    )
    maximum = scenario.get("max_duration_ms")
    if isinstance(maximum, int):
        seuil = min(seuil, maximum)
    return seuil


@contextmanager
def application(mode: str) -> Iterator[tuple[str, str]]:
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
        (journal_dir / f"tp4-{mode}-api.log").open("w", encoding="utf-8") as log_api,
        (journal_dir / f"tp4-{mode}-ui.log").open("w", encoding="utf-8") as log_ui,
    ):
        processus_api = demarrer(commande_api, config.SENTIMENT_APP_DIR, env, log_api)
        processus_ui = demarrer(commande_ui, config.SENTIMENT_APP_DIR, env, log_ui)
        try:
            attendre(api_url + "/health")
            attendre(ui_url + "/_stcore/health")
            yield api_url, ui_url
        finally:
            arreter(processus_ui)
            arreter(processus_api)


def mesurer_ui_scenario(
    ui_url: str,
    repetitions: int,
    scenario_reference: dict[str, Any],
) -> int:
    durees: list[int] = []
    for _ in range(repetitions):
        resultat = executer_scenario(
            scenario_reference,
            ui_url=ui_url,
            dossier_cible=config.SENTIMENT_APP_DIR,
            actif_relatif=False,
        )
        durees.append(resultat.duree_ms)
    return int(median(durees))


def executer_run(
    mode: str,
    numero: int,
    scenarii: list[dict[str, Any]],
    api_url: str,
    ui_url: str,
    reference: ReferenceLatence,
) -> dict[str, Any]:
    actif = mode == "relatif"
    debut = time.perf_counter()
    resultats: list[ResultatScenario] = []
    for scenario in scenarii:
        resultats.append(
            executer_scenario(
                scenario,
                api_url=api_url,
                ui_url=ui_url,
                dossier_cible=config.SENTIMENT_APP_DIR,
                reference_latence=reference if actif else None,
                actif_relatif=actif,
            )
        )
    durees = [resultat.duree_ms for resultat in resultats]
    run: dict[str, Any] = {
        "mode": mode,
        "numero": numero,
        "reference_latence_ms": {
            "api": reference.api_ms,
            "ui": reference.ui_ms,
        },
        "seuils_ms": {
            "api": seuil_scenario({"type": "api"}, reference, actif),
            "ui": seuil_scenario({"type": "ui"}, reference, actif),
        },
        "resultats": [
            {
                **resultat.vers_dict(),
                "seuil_ms": seuil_scenario(scenario, reference, actif),
            }
            for resultat, scenario in zip(resultats, scenarii, strict=True)
        ],
        "conformes": sum(1 for resultat in resultats if resultat.conforme),
        "non_conformes": sum(1 for resultat in resultats if not resultat.conforme),
        "duree_totale_ms": sum(durees),
        "p95_ms": p95(durees),
        "duree_evaluation_ms": int((time.perf_counter() - debut) * 1000),
    }
    return run


def afficher_run(run: dict[str, Any]) -> None:
    print(
        f"\n{mode_titre(run['mode'])} run {run['numero']}/{NOMBRE_RUNS} : "
        f"{run['conformes']} conformes, {run['non_conformes']} non conformes, "
        f"{run['duree_totale_ms']} ms"
    )
    for resultat in run["resultats"]:
        etat = "CONFORME" if resultat["conforme"] else "ANOMALIE"
        print(
            f"  {resultat['id']:>2} | {etat:>8} | {resultat['duree_ms']:>6} ms | "
            f"seuil {resultat['seuil_ms']:>5} ms"
        )
        for anomalie in resultat["anomalies"]:
            print(f"       {anomalie['type']} : {anomalie['message']}")


def mode_titre(mode: str) -> str:
    return "Seuil absolu" if mode == "absolu" else "Seuil relatif"


def main() -> int:
    scenarii = charger_scenarios()
    scenario_reference = next(
        scenario for scenario in scenarii if scenario["id"] == "S2"
    )
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    series: dict[str, list[dict[str, Any]]] = {mode: [] for mode in MODES}
    references: dict[str, dict[str, int]] = {}
    for mode in MODES:
        with application(mode) as (api_url, ui_url):
            print(f"\n{mode_titre(mode)}")
            print(f"API : {api_url}")
            print(f"UI  : {ui_url}")
            print(f"Scenarios : {len(scenarii)}")
            reference = calibrer(
                api_url,
                ui_url,
                repetitions=5,
                mesure_ui=lambda url, repetitions: mesurer_ui_scenario(
                    url, repetitions, scenario_reference
                ),
            )
            references[mode] = {"api": reference.api_ms, "ui": reference.ui_ms}
            print(
                "Calibration : "
                f"API {reference.api_ms} ms, UI {reference.ui_ms} ms, "
                f"facteur {config.RELATIVE_LATENCY_FACTOR}"
            )
            for numero in range(1, NOMBRE_RUNS + 1):
                run = executer_run(
                    mode, numero, scenarii, api_url, ui_url, reference
                )
                series[mode].append(run)
                chemin = config.REPORTS_DIR / f"tp4_{mode}_run_{numero}.json"
                chemin.write_text(
                    json.dumps(run, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
                afficher_run(run)

    rapport: dict[str, Any] = {
        "genere_le": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "facteur": config.RELATIVE_LATENCY_FACTOR,
        "references_latence_ms": references,
        "seuils_absolus_ms": {
            "api": config.API_LATENCY_THRESHOLD_MS,
            "ui": config.UI_LATENCY_THRESHOLD_MS,
        },
        "series": series,
    }
    (config.REPORTS_DIR / "tp4_evaluation.json").write_text(
        json.dumps(rapport, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print("\nResume TP4")
    for mode, runs in series.items():
        conformes = [run["conformes"] for run in runs]
        non_conformes = [run["non_conformes"] for run in runs]
        durees = [run["duree_totale_ms"] for run in runs]
        print(
            f"  {mode:>7} : conformes {conformes}, non conformes {non_conformes}, "
            f"durees {durees} ms"
        )
    return (
        0
        if all(
            run["non_conformes"] == 0 for runs in series.values() for run in runs
        )
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(main())
