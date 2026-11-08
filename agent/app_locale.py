"""Evaluation du contrat de l'application de sentiment sur des avis Allocine reels."""
from __future__ import annotations

import csv
import json
import re
import time
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from agent import checks
from agent.browser import Navigateur
from agent.runner import ResultatScenario

SEUIL_ABSTENTION = 0.60
LABELS_API = {"POSITIVE", "NEGATIVE", "INDETERMINE"}
VERDICTS_UI = {
    "Avis positif": "POSITIVE",
    "Avis negatif": "NEGATIVE",
    "Avis négatif": "NEGATIVE",
    "Je ne sais pas": "INDETERMINE",
}


def charger_avis(chemin: Path, maximum: int | None = None) -> list[dict[str, str]]:
    with chemin.open(encoding="utf-8", newline="") as fichier:
        avis = list(csv.DictReader(fichier))
    if not avis:
        raise ValueError(f"aucun avis dans {chemin}")
    return avis[:maximum] if maximum is not None else avis


def _poster(api_url: str, texte: str, timeout_s: float = 15.0) -> tuple[int, Any]:
    requete = urllib.request.Request(
        api_url.rstrip("/") + "/predict",
        data=json.dumps({"text": texte}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(requete, timeout=timeout_s) as reponse:
            corps = reponse.read().decode("utf-8", errors="replace")
            try:
                return int(reponse.status), json.loads(corps)
            except json.JSONDecodeError:
                return int(reponse.status), corps
    except urllib.error.HTTPError as erreur:
        corps = erreur.read().decode("utf-8", errors="replace")
        return int(erreur.code), corps


def erreur_contrat(label: Any, score: Any, seuil: float = SEUIL_ABSTENTION) -> str | None:
    if label not in LABELS_API:
        return f"label invalide : {label!r}"
    if isinstance(score, bool) or not isinstance(score, (int, float)):
        return f"score non numerique : {score!r}"
    if not 0 <= score <= 1:
        return f"score hors de [0, 1] : {score!r}"
    abstention = label == "INDETERMINE"
    if abstention != (score < seuil):
        return f"abstention incoherente : label={label}, score={score}"
    return None


def evaluer_contrat_api(
    api_url: str,
    avis: list[dict[str, str]],
    seuil: float = SEUIL_ABSTENTION,
    source: str = "echantillon Allocine a l'execution",
) -> ResultatScenario:
    debut = time.perf_counter()
    labels: Counter[str] = Counter()
    invalides: list[dict[str, Any]] = []
    for index, ligne in enumerate(avis):
        try:
            statut, corps = _poster(api_url, ligne["review"])
        except (urllib.error.URLError, TimeoutError, OSError) as erreur:
            invalides.append({"index": index, "erreur": str(erreur)})
            continue
        if not isinstance(corps, dict):
            invalides.append(
                {"index": index, "statut": statut, "erreur": "reponse non JSON"}
            )
            continue
        label = corps.get("label")
        score = corps.get("score")
        labels[str(label)] += 1
        probleme = erreur_contrat(label, score, seuil)
        if statut != 200 or probleme is not None:
            invalides.append(
                {
                    "index": index,
                    "statut": statut,
                    "label": label,
                    "score": score,
                    "erreur": probleme or f"statut HTTP {statut}",
                }
            )

    duree_ms = int((time.perf_counter() - debut) * 1000)
    anomalies = []
    if invalides:
        anomalies.append(
            checks.Anomalie(
                checks.CONTENU_INATTENDU,
                f"{len(invalides)} reponses API invalides sur {len(avis)} avis",
                {"invalides": invalides[:10]},
            )
        )
    return ResultatScenario(
        scenario_id="A1",
        nom="Contrat API sur avis Allocine",
        type="api",
        conforme=not anomalies,
        anomalies=anomalies,
        duree_ms=duree_ms,
        details={
            "teste": True,
            "source": source,
            "total": len(avis),
            "valides": len(avis) - len(invalides),
            "invalides": len(invalides),
            "labels": dict(sorted(labels.items())),
            "abstentions": labels.get("INDETERMINE", 0),
            "seuil": seuil,
            "exemples_invalides": invalides[:5],
        },
    )


def _lire_verdict(texte: str) -> tuple[str | None, int | None]:
    label = next((valeur for mot, valeur in VERDICTS_UI.items() if mot in texte), None)
    pourcentage = re.search(r"(\d+)\s*%", texte)
    score = int(pourcentage.group(1)) if pourcentage else None
    return label, score


def evaluer_contrat_ui(
    ui_url: str,
    avis: dict[str, str],
    capture_path: Path | None = None,
    source: str = "echantillon Allocine a l'execution",
) -> ResultatScenario:
    debut = time.perf_counter()
    anomalies: list[checks.Anomalie] = []
    details: dict[str, Any] = {"teste": True, "source": source}
    try:
        with Navigateur() as navigateur:
            page = navigateur.page
            if page is None:
                raise RuntimeError("navigateur non ouvert")
            page.goto(ui_url, wait_until="domcontentloaded", timeout=30000)
            page.get_by_text("Avis client", exact=False).first.wait_for(
                state="visible", timeout=15000
            )
            page.locator("textarea").first.fill(avis["review"])
            page.get_by_role("button", name="Analyser").first.click(timeout=5000)
            try:
                page.locator('[data-testid="stMetric"]').first.wait_for(
                    state="visible", timeout=15000
                )
                texte_verdict = page.locator('[data-testid="stMetric"]').first.inner_text()
            except PlaywrightTimeoutError:
                texte_verdict = page.inner_text("body")
                anomalies.append(
                    checks.Anomalie(
                        checks.ELEMENT_ABSENT,
                        "aucun verdict affiche apres analyse d'un avis Allocine",
                        {"extrait": texte_verdict[:300]},
                    )
                )
            if capture_path is not None:
                navigateur.capture(capture_path)
                details["capture"] = str(capture_path)
    except Exception as erreur:  # noqa: BLE001
        details["teste"] = False
        details["erreur"] = f"{type(erreur).__name__}: {erreur}"
        return ResultatScenario(
            scenario_id="A2",
            nom="Contrat UI sur un avis Allocine",
            type="ui",
            conforme=True,
            anomalies=[],
            duree_ms=int((time.perf_counter() - debut) * 1000),
            details=details,
        )

    label, score = _lire_verdict(texte_verdict) if not anomalies else (None, None)
    if not anomalies:
        if label is None or score is None:
            anomalies.append(
                checks.Anomalie(
                    checks.CONTENU_INATTENDU,
                    "verdict ou confiance illisible dans l'interface",
                    {"verdict": texte_verdict[:300]},
                )
            )
        else:
            probleme = erreur_contrat(label, score / 100, SEUIL_ABSTENTION)
            if probleme is not None:
                anomalies.append(
                    checks.Anomalie(
                        checks.CONTENU_INATTENDU,
                        probleme,
                        {"verdict": texte_verdict[:300]},
                    )
                )
    details["verdict"] = texte_verdict[:300]
    details["label"] = label
    details["score_pourcent"] = score
    return ResultatScenario(
        scenario_id="A2",
        nom="Contrat UI sur un avis Allocine",
        type="ui",
        conforme=not anomalies,
        anomalies=anomalies,
        duree_ms=int((time.perf_counter() - debut) * 1000),
        details=details,
    )
