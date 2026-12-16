"""Ecriture des rapports JSON, Markdown, HTML et PDF et calcul des metriques."""
from __future__ import annotations

import html
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from statistics import median
from typing import Any

from agent import config
from agent.runner import ResultatScenario
from agent.targets import Cible


def maintenant_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _cible_vers_dict(cible: Cible | None) -> dict[str, Any] | None:
    if cible is None:
        return None
    return {
        "nom": cible.nom,
        "base_url": cible.base_url,
        "api_url": cible.api_url,
        "ui_url": cible.ui_url,
        "scenarios_dir": str(cible.scenarios_dir),
    }


def resume_resultats(resultats: list[ResultatScenario]) -> dict[str, int]:
    conformes = sum(1 for resultat in resultats if resultat.conforme)
    return {
        "total": len(resultats),
        "conformes": conformes,
        "anomalies": len(resultats) - conformes,
        "avertissements": sum(
            1 for resultat in resultats if resultat.avertissements
        ),
    }


def _nom_cible(rapport: dict[str, Any]) -> str:
    cible = rapport.get("cible")
    if isinstance(cible, dict) and cible.get("nom"):
        return str(cible["nom"])
    return "cible inconnue"


def _verdict(rapport: dict[str, Any]) -> str:
    resume = rapport.get("resume") or {}
    return "conforme" if resume.get("anomalies", 0) == 0 else "anomalies"


def _duree_totale_ms(rapport: dict[str, Any]) -> int:
    total = 0
    for resultat in rapport.get("resultats", []):
        if not isinstance(resultat, dict):
            continue
        duree = resultat.get("duree_ms", 0)
        if isinstance(duree, (int, float)):
            total += int(duree)
    return total


def _lien_relatif(chemin_cible: str | Path, rapport_chemin: Path) -> str:
    try:
        relatif = os.path.relpath(Path(chemin_cible), rapport_chemin.parent)
    except ValueError:
        relatif = str(chemin_cible)
    return Path(relatif).as_posix()


def _anomalies_par_categorie(
    rapport: dict[str, Any],
) -> dict[str, list[tuple[str, str]]]:
    groupes: dict[str, list[tuple[str, str]]] = {}
    for resultat in rapport.get("resultats", []):
        if not isinstance(resultat, dict):
            continue
        identifiant = str(resultat.get("id", "?"))
        for anomalie in resultat.get("anomalies", []):
            if not isinstance(anomalie, dict):
                continue
            categorie = str(anomalie.get("type", "inconnu"))
            groupes.setdefault(categorie, []).append(
                (identifiant, str(anomalie.get("message", "")))
            )
    return groupes


def _avertissements(rapport: dict[str, Any]) -> list[tuple[str, str, str]]:
    lignes: list[tuple[str, str, str]] = []
    for resultat in rapport.get("resultats", []):
        if not isinstance(resultat, dict):
            continue
        identifiant = str(resultat.get("id", "?"))
        for avertissement in resultat.get("avertissements", []):
            if not isinstance(avertissement, dict):
                continue
            lignes.append(
                (
                    identifiant,
                    str(avertissement.get("type", "?")),
                    str(avertissement.get("message", "")),
                )
            )
    return lignes


def _md(texte: Any) -> str:
    return str(texte).replace("|", "\\|").replace("\n", " ")


def _capture_md(capture: Any, rapport_chemin: Path) -> str:
    if not capture:
        return "-"
    lien = _lien_relatif(str(capture), rapport_chemin)
    return f"[capture]({lien})"


def rendre_markdown(rapport: dict[str, Any], chemin: Path) -> str:
    """Produit une synthese lisible du rapport, sans dependance externe."""
    resume = rapport.get("resume") or {}
    lignes = [
        f"# Rapport agent-qa - {_nom_cible(rapport)}",
        "",
        f"- Genere le : {rapport.get('genere_le', '?')}",
        f"- Verdict : **{_verdict(rapport)}**",
        f"- Duree totale : {_duree_totale_ms(rapport)} ms",
        "",
        "## Resume",
        "",
        "| Indicateur | Valeur |",
        "|---|---:|",
        f"| Scenarios | {resume.get('total', 0)} |",
        f"| Conformes | {resume.get('conformes', 0)} |",
        f"| Anomalies | {resume.get('anomalies', 0)} |",
        f"| Avertissements | {resume.get('avertissements', 0)} |",
        "",
        "## Scenarios",
        "",
        "| ID | Nom | Type | Verdict | Duree (ms) | Anomalies | Avertissements | Capture |",
        "|---|---|---|---|---:|---:|---:|---|",
    ]
    for resultat in rapport.get("resultats", []):
        if not isinstance(resultat, dict):
            continue
        verdict = "conforme" if resultat.get("conforme") else "anomalie"
        lignes.append(
            "| {id} | {nom} | {type} | {verdict} | {duree} | {anomalies} | "
            "{avertissements} | {capture} |".format(
                id=_md(resultat.get("id", "")),
                nom=_md(resultat.get("nom", "")),
                type=_md(resultat.get("type", "")),
                verdict=verdict,
                duree=resultat.get("duree_ms", 0),
                anomalies=len(resultat.get("anomalies", [])),
                avertissements=len(resultat.get("avertissements", [])),
                capture=_capture_md(resultat.get("capture"), chemin),
            )
        )

    groupes = _anomalies_par_categorie(rapport)
    lignes.extend(["", "## Anomalies par categorie", ""])
    if groupes:
        lignes.extend(
            [
                "| Categorie | Nombre |",
                "|---|---:|",
                *[
                    f"| {_md(categorie)} | {len(items)} |"
                    for categorie, items in sorted(groupes.items())
                ],
                "",
                "## Detail des anomalies",
                "",
            ]
        )
        for categorie, items in sorted(groupes.items()):
            lignes.append(f"### {_md(categorie)} ({len(items)})")
            lignes.append("")
            lignes.extend(
                f"- **{_md(identifiant)}** : {_md(message)}"
                for identifiant, message in items
            )
            lignes.append("")
    else:
        lignes.append("Aucune anomalie.")

    avertissements = _avertissements(rapport)
    lignes.extend(["", "## Avertissements de repli", ""])
    if avertissements:
        lignes.extend(
            f"- **{_md(identifiant)}** - {_md(type_avertissement)} : "
            f"{_md(message)}"
            for identifiant, type_avertissement, message in avertissements
        )
    else:
        lignes.append("Aucun avertissement.")

    fichiers = rapport.get("fichiers")
    if isinstance(fichiers, dict) and fichiers:
        lignes.extend(["", "## Fichiers", ""])
        lignes.extend(
            f"- {_md(nom)} : [{_lien_relatif(str(fichier), chemin)}]"
            f"({_lien_relatif(str(fichier), chemin)})"
            for nom, fichier in sorted(fichiers.items())
        )
    return "\n".join(lignes) + "\n"


def _html_texte(valeur: Any) -> str:
    return html.escape(str(valeur), quote=True)


def _html_capture(capture: Any, rapport_chemin: Path) -> str:
    if not capture:
        return "-"
    lien = _lien_relatif(str(capture), rapport_chemin)
    return (
        f'<a href="{_html_texte(lien)}">'
        f"{_html_texte(Path(str(capture)).name)}</a>"
    )


def rendre_html(rapport: dict[str, Any], chemin: Path) -> str:
    """Produit un rapport HTML autonome, avec styles integres."""
    from agent.explications import STYLE as STYLE_EXPLICATIONS
    from agent.explications import section_run

    resume = rapport.get("resume") or {}
    verdict = _verdict(rapport)
    classes_verdict = "ok" if verdict == "conforme" else "ko"
    lignes_scenarios: list[str] = []
    for resultat in rapport.get("resultats", []):
        if not isinstance(resultat, dict):
            continue
        est_conforme = bool(resultat.get("conforme"))
        lignes_scenarios.append(
            "<tr>"
            f"<td>{_html_texte(resultat.get('id', ''))}</td>"
            f"<td>{_html_texte(resultat.get('nom', ''))}</td>"
            f"<td>{_html_texte(resultat.get('type', ''))}</td>"
            f'<td class="{"ok" if est_conforme else "ko"}">'
            f"{'conforme' if est_conforme else 'anomalie'}</td>"
            f"<td>{_html_texte(resultat.get('duree_ms', 0))}</td>"
            f"<td>{len(resultat.get('anomalies', []))}</td>"
            f"<td>{len(resultat.get('avertissements', []))}</td>"
            f"<td>{_html_capture(resultat.get('capture'), chemin)}</td>"
            "</tr>"
        )
    groupes = _anomalies_par_categorie(rapport)
    lignes_categories = "".join(
        f"<tr><td>{_html_texte(categorie)}</td><td>{len(items)}</td></tr>"
        for categorie, items in sorted(groupes.items())
    )
    details_anomalies = "".join(
        f"<h3>{_html_texte(categorie)} ({len(items)})</h3><ul>"
        + "".join(
            f"<li><strong>{_html_texte(identifiant)}</strong> : "
            f"{_html_texte(message)}</li>"
            for identifiant, message in items
        )
        + "</ul>"
        for categorie, items in sorted(groupes.items())
    )
    avertissements = _avertissements(rapport)
    details_avertissements = (
        "<ul>"
        + "".join(
            f"<li><strong>{_html_texte(identifiant)}</strong> - "
            f"{_html_texte(type_avertissement)} : {_html_texte(message)}</li>"
            for identifiant, type_avertissement, message in avertissements
        )
        + "</ul>"
        if avertissements
        else "<p>Aucun avertissement.</p>"
    )
    fichiers = rapport.get("fichiers")
    details_fichiers = ""
    if isinstance(fichiers, dict) and fichiers:
        details_fichiers = (
            "<h2>Fichiers</h2><ul>"
            + "".join(
                f'<li>{_html_texte(nom)} : '
                f'<a href="{_html_texte(_lien_relatif(str(fichier), chemin))}">'
                f"{_html_texte(_lien_relatif(str(fichier), chemin))}</a></li>"
                for nom, fichier in sorted(fichiers.items())
            )
            + "</ul>"
        )
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Rapport agent-qa - {_html_texte(_nom_cible(rapport))}</title>
<style>
body {{ font-family: system-ui, sans-serif; margin: 2rem; color: #1f2937; }}
h1, h2 {{ color: #111827; }}
table {{ border-collapse: collapse; width: 100%; margin: 1rem 0; }}
th, td {{ border: 1px solid #d1d5db; padding: .45rem .6rem; text-align: left; }}
th {{ background: #f3f4f6; }}
.ok {{ color: #166534; font-weight: 600; }}
.ko {{ color: #991b1b; font-weight: 600; }}
.resume {{ display: grid; grid-template-columns: repeat(4, minmax(8rem, 1fr)); gap: .8rem; }}
.carte {{ border: 1px solid #d1d5db; border-radius: .4rem; padding: .8rem; }}
.carte strong {{ display: block; font-size: 1.5rem; }}
{STYLE_EXPLICATIONS}
@page {{ size: A4; margin: 12mm; }}
@media print {{
  body {{ margin: 0; }}
  .resume {{ grid-template-columns: repeat(4, minmax(0, 1fr)); }}
  table, tr, td, th {{ break-inside: avoid; }}
}}
</style>
</head>
<body>
<h1>Rapport agent-qa - {_html_texte(_nom_cible(rapport))}</h1>
<p>Genere le {_html_texte(rapport.get('genere_le', '?'))} - verdict
<strong class="{classes_verdict}">{_html_texte(verdict)}</strong> - duree totale
{_duree_totale_ms(rapport)} ms</p>
<div class="resume">
<div class="carte">Scenarios<strong>{resume.get('total', 0)}</strong></div>
<div class="carte">Conformes<strong>{resume.get('conformes', 0)}</strong></div>
<div class="carte">Anomalies<strong>{resume.get('anomalies', 0)}</strong></div>
<div class="carte">Avertissements<strong>{resume.get('avertissements', 0)}</strong></div>
</div>
{section_run(rapport)}
<h2>Scenarios</h2>
<table>
<thead><tr><th>ID</th><th>Nom</th><th>Type</th><th>Verdict</th><th>Duree (ms)</th>
<th>Anomalies</th><th>Avertissements</th><th>Capture</th></tr></thead>
<tbody>{''.join(lignes_scenarios)}</tbody>
</table>
<h2>Anomalies par categorie</h2>
<table><thead><tr><th>Categorie</th><th>Nombre</th></tr></thead>
<tbody>{lignes_categories or '<tr><td colspan="2">Aucune anomalie.</td></tr>'}</tbody>
</table>
{details_anomalies or '<p>Aucune anomalie.</p>'}
<h2>Avertissements de repli</h2>
{details_avertissements}
{details_fichiers}
</body>
</html>
"""


def _rendre_pdf_depuis_html(chemin_html: Path, chemin_pdf: Path) -> None:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        navigateur = playwright.chromium.launch(headless=True)
        try:
            page = navigateur.new_page()
            page.goto(chemin_html.resolve().as_uri(), wait_until="load", timeout=30000)
            page.pdf(
                path=str(chemin_pdf),
                format="A4",
                print_background=True,
                margin={
                    "top": "12mm",
                    "bottom": "12mm",
                    "left": "12mm",
                    "right": "12mm",
                },
            )
        finally:
            navigateur.close()


def ecrire_rapport(
    resultats: list[ResultatScenario],
    chemin: Path,
    cible: Cible | None = None,
    metadonnees: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Ecrit le rapport en JSON, Markdown, HTML et PDF, puis renvoie son contenu."""
    chemin_markdown = chemin.with_suffix(".md")
    chemin_html = chemin.with_suffix(".html")
    chemin_pdf = chemin.with_suffix(".pdf")
    rapport: dict[str, Any] = {
        "genere_le": maintenant_iso(),
        "cible": _cible_vers_dict(cible),
        "verdict": "",
        "resume": resume_resultats(resultats),
        "resultats": [resultat.vers_dict() for resultat in resultats],
        "fichiers": {
            "json": str(chemin),
            "markdown": str(chemin_markdown),
            "html": str(chemin_html),
            "pdf": str(chemin_pdf),
        },
    }
    rapport["verdict"] = _verdict(rapport)
    if metadonnees:
        rapport["metadonnees"] = metadonnees
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(
        json.dumps(rapport, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    chemin_markdown.write_text(
        rendre_markdown(rapport, chemin_markdown), encoding="utf-8"
    )
    chemin_html.write_text(rendre_html(rapport, chemin_html), encoding="utf-8")
    try:
        _rendre_pdf_depuis_html(chemin_html, chemin_pdf)
    except Exception as erreur:  # noqa: BLE001 - le rapport reste exploitable
        rapport["avertissements_rapport"] = [
            f"PDF non genere : {erreur.__class__.__name__}"
        ]
    return rapport


def charger_rapport(chemin: Path) -> dict[str, Any]:
    return json.loads(chemin.read_text(encoding="utf-8"))


def calculer_metriques(
    resultats_sains: list[ResultatScenario],
    resultats_fautifs: list[ResultatScenario],
    total_pannes: int,
    total_sains: int | None = None,
    faux_positifs: int | None = None,
    p95_ms: int | None = None,
    durees_toutes_executions_ms: list[int] | None = None,
) -> dict[str, Any]:
    """Calcule detection, faux positifs et durees.

    `resultats_sains` sert de reference de duree (une execution des controles sains) ;
    `total_sains` et `faux_positifs` peuvent couvrir les repetitions supplementaires.
    `durees_toutes_executions_ms` couvre toutes les executions pour la moyenne globale.
    """
    detections = sum(1 for resultat in resultats_fautifs if not resultat.conforme)
    if faux_positifs is None:
        faux_positifs = sum(1 for resultat in resultats_sains if not resultat.conforme)
    if total_sains is None:
        total_sains = len(resultats_sains)
    duree_totale_ms = sum(resultat.duree_ms for resultat in resultats_sains)
    durees_toutes = (
        durees_toutes_executions_ms
        if durees_toutes_executions_ms is not None
        else [resultat.duree_ms for resultat in resultats_sains]
    )
    return {
        "detections": detections,
        "total_pannes": total_pannes,
        "taux_detection": detections / total_pannes if total_pannes else 0.0,
        "faux_positifs": faux_positifs,
        "total_scenarios_sains": total_sains,
        "taux_faux_positifs": faux_positifs / total_sains if total_sains else 0.0,
        "duree_totale_ms": duree_totale_ms,
        "duree_moyenne_ms": duree_totale_ms // len(resultats_sains)
        if resultats_sains
        else 0,
        "duree_moyenne_toutes_executions_ms": sum(durees_toutes) // len(durees_toutes)
        if durees_toutes
        else 0,
        "p95_ms": p95_ms if p95_ms is not None else 0,
        "seuils": {
            "detection": config.SEUIL_DETECTION,
            "faux_positifs": config.SEUIL_FAUX_POSITIFS,
            "duree_totale_ms": config.SEUIL_DUREE_TOTALE_MS,
            "p95_ms": 25000,
        },
    }


def verifier_criteres(metriques: dict[str, Any]) -> dict[str, bool]:
    return {
        "detection": metriques["taux_detection"] >= config.SEUIL_DETECTION,
        "faux_positifs": metriques["taux_faux_positifs"]
        <= config.SEUIL_FAUX_POSITIFS,
        "duree_totale": metriques["duree_totale_ms"]
        <= config.SEUIL_DUREE_TOTALE_MS,
        "p95": metriques["p95_ms"] <= 25000,
    }


def lire_metrics(chemin: Path) -> dict[str, Any]:
    """Lit le fichier de metriques, ou renvoie un objet vide s'il n'existe pas."""
    if not chemin.exists():
        return {}
    try:
        data = json.loads(chemin.read_text(encoding="utf-8"))
    except json.JSONDecodeError as erreur:
        raise ValueError(f"metriques illisibles dans {chemin} : {erreur}") from erreur
    if not isinstance(data, dict):
        raise ValueError(f"metriques invalides dans {chemin} : objet JSON attendu")
    return data


def _valeur(run: dict[str, Any], cle: str) -> float:
    valeur = run.get(cle, 0)
    return float(valeur) if isinstance(valeur, (int, float)) else 0.0


def construire_resume(runs: list[dict[str, Any]]) -> dict[str, Any]:
    """Agrege les runs avec min, mediane et max, sans ecraser l'historique."""
    if not runs:
        return {
            "nombre_runs": 0,
            "detection_min": 0,
            "detection_mediane": 0,
            "detection_max": 0,
            "taux_detection_min": 0.0,
            "taux_detection_mediane": 0.0,
            "taux_detection_max": 0.0,
            "faux_positifs_min": 0,
            "faux_positifs_mediane": 0,
            "faux_positifs_max": 0,
            "taux_faux_positifs_min": 0.0,
            "taux_faux_positifs_mediane": 0.0,
            "taux_faux_positifs_max": 0.0,
            "duree_totale_ms_min": 0,
            "duree_totale_ms_mediane": 0,
            "duree_totale_ms_max": 0,
        }

    detections = [int(_valeur(run, "detections")) for run in runs]
    taux_detection = [_valeur(run, "taux_detection") for run in runs]
    faux_positifs = [int(_valeur(run, "faux_positifs")) for run in runs]
    taux_faux_positifs = [_valeur(run, "taux_faux_positifs") for run in runs]
    durees = [int(_valeur(run, "duree_totale_ms")) for run in runs]
    return {
        "nombre_runs": len(runs),
        "detection_min": min(detections),
        "detection_mediane": int(median(detections)),
        "detection_max": max(detections),
        "taux_detection_min": min(taux_detection),
        "taux_detection_mediane": median(taux_detection),
        "taux_detection_max": max(taux_detection),
        "faux_positifs_min": min(faux_positifs),
        "faux_positifs_mediane": int(median(faux_positifs)),
        "faux_positifs_max": max(faux_positifs),
        "taux_faux_positifs_min": min(taux_faux_positifs),
        "taux_faux_positifs_mediane": median(taux_faux_positifs),
        "taux_faux_positifs_max": max(taux_faux_positifs),
        "duree_totale_ms_min": min(durees),
        "duree_totale_ms_mediane": int(median(durees)),
        "duree_totale_ms_max": max(durees),
    }


def enregistrer_run(chemin: Path, metriques: dict[str, Any]) -> dict[str, Any]:
    """Ajoute un run aux metriques officielles et met a jour le resume."""
    data = lire_metrics(chemin)
    runs = data.get("runs", [])
    if not isinstance(runs, list):
        raise ValueError(f"champ runs invalide dans {chemin} : liste attendue")
    run = {cle: valeur for cle, valeur in metriques.items() if cle != "seuils"}
    run["numero"] = len(runs) + 1
    runs.append(run)
    resultat: dict[str, Any] = {
        "runs": runs,
        "resume": construire_resume(runs),
        "seuils": metriques.get("seuils", data.get("seuils", {})),
    }
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(
        json.dumps(resultat, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return resultat
