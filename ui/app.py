"""Interface Streamlit de l'agent QA."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

import streamlit as st

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from ui import client  # noqa: E402

API_URL_DEFAUT = os.environ.get("AGENT_QA_API_URL", "http://127.0.0.1:8100")
STATUTS = {
    "en_attente": "En attente",
    "en_cours": "En cours",
    "termine": "Termine",
    "echoue": "Echoue",
}


def fichier_rapport(fichiers: Any, format_: str) -> Path | None:
    """Chemin local d'un format de rapport s'il existe sur le disque."""
    if not isinstance(fichiers, dict):
        return None
    chemin = fichiers.get(format_)
    if not chemin:
        return None
    candidat = Path(str(chemin))
    return candidat if candidat.is_file() else None


def _boutons_rapport(fichiers: Any, cle: str) -> None:
    """Affiche le PDF du rapport et propose de le telecharger."""
    pdf = fichier_rapport(fichiers, "pdf")
    html = fichier_rapport(fichiers, "html")
    if pdf is None and html is None:
        return
    st.subheader("Rapport")
    colonnes = st.columns(2)
    if pdf is not None:
        colonnes[0].download_button(
            "Telecharger le rapport PDF",
            data=pdf.read_bytes(),
            file_name=pdf.name,
            mime="application/pdf",
            key=f"pdf-{cle}",
        )
    if html is not None:
        colonnes[1].download_button(
            "Telecharger le rapport HTML",
            data=html.read_bytes(),
            file_name=html.name,
            mime="text/html",
            key=f"html-{cle}",
        )
    if pdf is not None:
        with st.expander("Voir le rapport PDF", expanded=True):
            try:
                st.pdf(str(pdf), height=700)
            except Exception:  # noqa: BLE001 - visionneuse optionnelle
                st.info("Apercu indisponible : utilisez le bouton de telechargement.")


def statut_lisible(statut: str) -> str:
    return STATUTS.get(statut, statut)


def lignes_resultats(rapport: dict[str, Any]) -> list[dict[str, Any]]:
    lignes: list[dict[str, Any]] = []
    for resultat in rapport.get("resultats", []):
        if not isinstance(resultat, dict):
            continue
        lignes.append(
            {
                "Scenario": resultat.get("id", ""),
                "Nom": resultat.get("nom", ""),
                "Type": resultat.get("type", ""),
                "Verdict": "conforme" if resultat.get("conforme") else "anomalie",
                "Duree (ms)": resultat.get("duree_ms", 0),
                "Anomalies": len(resultat.get("anomalies", [])),
                "Avertissements": len(resultat.get("avertissements", [])),
            }
        )
    return lignes


def resume_rapport(rapport: dict[str, Any]) -> dict[str, int]:
    resultats = [item for item in rapport.get("resultats", []) if isinstance(item, dict)]
    conformes = sum(1 for item in resultats if item.get("conforme"))
    return {
        "total": len(resultats),
        "conformes": conformes,
        "anomalies": len(resultats) - conformes,
    }


def lignes_historique(rapports: list[dict[str, Any]]) -> list[dict[str, Any]]:
    lignes: list[dict[str, Any]] = []
    for item in rapports:
        if not isinstance(item, dict):
            continue
        resume = item.get("resume")
        if not isinstance(resume, dict):
            resume = {}
        lignes.append(
            {
                "Rapport": item.get("id", ""),
                "Cible": item.get("cible", ""),
                "Genere le": item.get("genere_le", ""),
                "Verdict": item.get("verdict", ""),
                "Scenarios": resume.get("total", 0),
                "Conformes": resume.get("conformes", 0),
                "Anomalies": resume.get("anomalies", 0),
                "Avertissements": resume.get("avertissements", 0),
            }
        )
    return lignes


def lignes_metriques(metriques: dict[str, Any]) -> list[dict[str, Any]]:
    lignes: list[dict[str, Any]] = []
    runs = metriques.get("runs", [])
    if not isinstance(runs, list):
        return lignes
    for run in runs:
        if not isinstance(run, dict):
            continue
        lignes.append(
            {
                "Run": run.get("numero", ""),
                "Detections": run.get("detections", 0),
                "Pannes": run.get("total_pannes", 0),
                "Faux positifs": run.get("faux_positifs", 0),
                "Controles sains": run.get("total_scenarios_sains", 0),
                "Duree totale (ms)": run.get("duree_totale_ms", 0),
                "P95 (ms)": run.get("p95_ms", 0),
            }
        )
    return lignes


def resume_exploration(rapport: dict[str, Any]) -> dict[str, int]:
    resume = rapport.get("resume")
    if not isinstance(resume, dict):
        resume = {}
    return {
        "pages": int(resume.get("pages_visitees", 0) or 0),
        "refusees": int(resume.get("pages_refusees_robots", 0) or 0),
        "non_explorees": int(resume.get("pages_non_explorees", 0) or 0),
        "anomalies": int(resume.get("anomalies", 0) or 0),
    }


def lignes_pages_exploration(rapport: dict[str, Any]) -> list[dict[str, Any]]:
    lignes: list[dict[str, Any]] = []
    for page in rapport.get("pages", []):
        if not isinstance(page, dict):
            continue
        lignes.append(
            {
                "URL": page.get("url", ""),
                "Profondeur": page.get("profondeur", 0),
                "Statut": page.get("statut", 0),
                "Titre": page.get("titre", ""),
                "Duree (ms)": page.get("duree_ms", 0),
                "Anomalies": len(page.get("anomalies", [])),
                "Capture": Path(str(page.get("capture", ""))).name
                if page.get("capture")
                else "",
            }
        )
    return lignes


def parser_attendus_exploration(texte: str) -> list[dict[str, str]]:
    types = {
        "titre contient": "titre_contient",
        "texte contient": "texte_contient",
        "url contient": "url_contient",
    }
    attendus: list[dict[str, str]] = []
    for numero, ligne in enumerate(texte.splitlines(), start=1):
        ligne = ligne.strip()
        if not ligne:
            continue
        prefixe, separateur, valeur = ligne.partition(":")
        type_attendu = types.get(prefixe.strip().casefold())
        valeur = valeur.strip()
        if not separateur or type_attendu is None or not valeur:
            raise ValueError(
                f"Ligne {numero} invalide. Formats acceptes : "
                "'titre contient: ...', 'texte contient: ...', "
                "'url contient: ...'."
            )
        attendus.append({"type": type_attendu, "valeur": valeur})
    if len(attendus) > 10:
        raise ValueError("10 verifications maximum.")
    return attendus


def _afficher_historique(api_url: str) -> None:
    try:
        liste = client.rapports(api_url)
    except client.ErreurClient as erreur:
        st.warning(str(erreur))
        return
    if not liste:
        st.info("Aucun rapport enregistre pour le moment.")
        return
    st.dataframe(lignes_historique(liste), width="stretch", hide_index=True)
    identifiants = [
        str(item.get("id"))
        for item in liste
        if isinstance(item, dict) and item.get("id")
    ]
    if not identifiants:
        return
    choix = st.selectbox("Consulter un rapport", identifiants)
    try:
        rapport = client.rapport(api_url, choix)
    except client.ErreurClient as erreur:
        st.error(str(erreur))
        return
    resume = resume_rapport(rapport)
    colonnes = st.columns(3)
    colonnes[0].metric("Scenarios", resume["total"])
    colonnes[1].metric("Conformes", resume["conformes"])
    colonnes[2].metric("Anomalies", resume["anomalies"])
    lignes = lignes_resultats(rapport)
    if lignes:
        st.dataframe(lignes, width="stretch", hide_index=True)
    fichiers = rapport.get("fichiers")
    if isinstance(fichiers, dict):
        st.caption(
            "Fichiers : "
            + ", ".join(Path(str(chemin)).name for chemin in fichiers.values())
        )


def _afficher_metriques(api_url: str) -> None:
    try:
        metriques = client.metriques(api_url)
    except client.ErreurClient as erreur:
        st.warning(str(erreur))
        return
    if not metriques:
        st.info("Aucune metrique agregee disponible.")
        return
    resume = metriques.get("resume")
    runs = lignes_metriques(metriques)
    if isinstance(resume, dict):
        colonnes = st.columns(4)
        colonnes[0].metric("Runs", resume.get("nombre_runs", 0))
        colonnes[1].metric(
            "Detection mediane", resume.get("taux_detection_mediane", 0)
        )
        colonnes[2].metric(
            "Faux positifs mediane", resume.get("taux_faux_positifs_mediane", 0)
        )
        colonnes[3].metric(
            "Duree mediane (ms)", resume.get("duree_totale_ms_mediane", 0)
        )
    if runs:
        st.dataframe(runs, width="stretch", hide_index=True)
    else:
        st.info("Aucun run agrege dans les metriques.")


def message_api_injoignable(api_url: str, erreur: Exception) -> str:
    return (
        f"L'API de l'agent n'est pas joignable sur {api_url}. "
        f"Demarrez-la avec : python -m uvicorn api.main:app --port 8100. "
        f"Detail : {erreur}"
    )


def _afficher_sante(etat: dict[str, Any], api_url: str) -> None:
    cibles = etat.get("cibles", [])
    st.success(f"API connectee sur {api_url} - version {etat.get('version', '?')}")
    st.caption(f"Cibles autorisees : {', '.join(cibles) if cibles else 'aucune'}")
    st.caption(f"Horodatage : {etat.get('horodatage', '?')}")


def _afficher_run(api_url: str, identifiant: str) -> None:
    try:
        etat = client.lire_run(api_url, identifiant)
    except client.ErreurClient as erreur:
        st.error(str(erreur))
        return

    statut = str(etat.get("statut", ""))
    st.subheader(f"Run {identifiant}")
    colonnes = st.columns(4)
    colonnes[0].metric("Statut", statut_lisible(statut))
    colonnes[1].metric("Cible", str(etat.get("cible", "?")))
    colonnes[2].metric("Scenarios", len(etat.get("scenarios", [])))
    colonnes[3].metric("Cree le", str(etat.get("cree_le", "?")))

    if statut in {"en_attente", "en_cours"}:
        _attendre(statut, f"expert_run_debut_{identifiant}")
        return
    elif statut == "echoue":
        st.error(f"Le run a echoue : {etat.get('erreur')}")
    elif statut == "termine":
        rapport = etat.get("rapport") or {}
        resume = resume_rapport(rapport)
        st.success("Run termine.")
        colonnes_resume = st.columns(3)
        colonnes_resume[0].metric("Scenarios", resume["total"])
        colonnes_resume[1].metric("Conformes", resume["conformes"])
        colonnes_resume[2].metric("Anomalies", resume["anomalies"])
        lignes = lignes_resultats(rapport)
        if lignes:
            st.dataframe(lignes, width="stretch", hide_index=True)
        for resultat in rapport.get("resultats", []):
            anomalies = resultat.get("anomalies", []) if isinstance(resultat, dict) else []
            if not anomalies:
                continue
            with st.expander(f"Anomalies {resultat.get('id', '?')}"):
                for anomalie in anomalies:
                    st.write(f"- {anomalie.get('type', '?')} : {anomalie.get('message', '')}")
            avertissements = (
                resultat.get("avertissements", []) if isinstance(resultat, dict) else []
            )
            if avertissements:
                with st.expander(f"Avertissements {resultat.get('id', '?')}"):
                    for avertissement in avertissements:
                        st.write(
                            f"- {avertissement.get('type', '?')} : "
                            f"{avertissement.get('message', '')}"
                        )

        _boutons_rapport(rapport.get("fichiers"), f"run-{identifiant}")

    if st.button("Nouveau run"):
        st.session_state.pop("run_id", None)


def _afficher_resultat_exploration(etat: dict[str, Any]) -> None:
    statut = str(etat.get("statut", ""))
    st.subheader(f"Exploration {etat.get('id', '?')}")
    colonnes = st.columns(4)
    colonnes[0].metric("Statut", statut_lisible(statut))
    colonnes[1].metric("URL", str(etat.get("url", "?")))
    colonnes[2].metric("Profondeur", etat.get("profondeur", 0))
    colonnes[3].metric("Pages max", etat.get("max_pages", 0))

    if statut in {"en_attente", "en_cours"}:
        _attendre(statut, f"expert_explo_debut_{etat.get('id', '')}")
        return
    if statut == "echoue":
        st.error(f"L'exploration a echoue : {etat.get('erreur')}")
        return

    rapport = etat.get("rapport") or {}
    resume = resume_exploration(rapport)
    st.success("Exploration terminee.")
    colonnes_resume = st.columns(4)
    colonnes_resume[0].metric("Pages visitees", resume["pages"])
    colonnes_resume[1].metric("Refusees robots", resume["refusees"])
    colonnes_resume[2].metric("Non explorees", resume["non_explorees"])
    colonnes_resume[3].metric("Anomalies", resume["anomalies"])

    lignes = lignes_pages_exploration(rapport)
    if lignes:
        st.dataframe(lignes, width="stretch", hide_index=True)

    categories = rapport.get("anomalies_par_categorie") or {}
    if isinstance(categories, dict) and categories:
        st.caption("Anomalies par categorie")
        st.dataframe(
            [{"Categorie": cle, "Nombre": valeur} for cle, valeur in categories.items()],
            width="stretch",
            hide_index=True,
        )

    for page in rapport.get("pages", []):
        if not isinstance(page, dict):
            continue
        details = page.get("details", {})
        attendus = (
            details.get("attendus_personnalises", [])
            if isinstance(details, dict)
            else []
        )
        if attendus:
            with st.expander(f"Vérifications personnalisées {page.get('url', '?')}"):
                for attendu in attendus:
                    resultat = "Conforme" if attendu.get("conforme") else "Non conforme"
                    st.write(
                        f"- {resultat} — {attendu.get('type', '?')} : "
                        f"{attendu.get('valeur', '')}"
                    )
        if page.get("anomalies"):
            with st.expander(f"Anomalies {page.get('url', '?')}"):
                for anomalie in page.get("anomalies", []):
                    st.write(
                        f"- {anomalie.get('type', '?')} : "
                        f"{anomalie.get('message', '')}"
                    )

    fichiers = rapport.get("fichiers")
    if isinstance(fichiers, dict):
        st.caption(
            "Rapports : "
            + ", ".join(str(chemin) for chemin in fichiers.values())
        )

    _boutons_rapport(fichiers, f"explo-{etat.get('id', 'courante')}")

    _galerie_captures(rapport)


def _chemin_capture(valeur: Any) -> Path | None:
    texte = str(valeur or "").strip()
    if not texte:
        return None
    chemin = Path(texte)
    if not chemin.is_absolute() and not chemin.is_file():
        chemin = RACINE / chemin
    return chemin if chemin.is_file() else None


def _galerie_captures(rapport: dict[str, Any]) -> None:
    elements: list[tuple[Path, str, int]] = []
    for page in rapport.get("pages", []):
        if not isinstance(page, dict):
            continue
        chemin = _chemin_capture(page.get("capture"))
        if chemin is not None:
            nb = len(page.get("anomalies") or [])
            elements.append((chemin, str(page.get("url", chemin.name)), nb))
    if not elements:
        for valeur in rapport.get("captures", []):
            chemin = _chemin_capture(valeur)
            if chemin is not None:
                elements.append((chemin, chemin.name, 0))
    st.subheader("Captures d'ecran des pages")
    if not elements:
        st.info(
            "Aucune capture : cochez « Prendre une capture par page » "
            "avant de lancer l'exploration."
        )
        return
    colonnes = st.columns(3)
    for index, (chemin, url, nb) in enumerate(elements):
        etiquette = f"🔴 {nb} anomalie(s)" if nb else "🟢 aucune anomalie"
        with colonnes[index % 3]:
            st.image(str(chemin), caption=f"{url} — {etiquette}", width="stretch")


def _afficher_exploration(api_url: str) -> None:
    st.subheader("Explorer un site")
    st.caption(
        "Saisissez un site public que vous possedez ou que vous etes autorise "
        "a tester. L'exploration reste en lecture seule : aucun formulaire "
        "n'est soumis et les liens externes ne sont pas suivis."
    )
    url = st.text_input(
        "URL publique de votre site",
        value="",
        placeholder="https://www.exemple.fr/",
        key="exploration_url",
    )
    st.markdown("**Décrivez les vérifications** (une par ligne) :")
    description_attendus = st.text_area(
        "Conditions attendues",
        value="",
        placeholder="titre contient: Mon site\ntexte contient: Bienvenue",
        help=(
            "Formats pris en charge : « titre contient: ... », "
            "« texte contient: ... » ou « url contient: ... ». "
            "Ces vérifications s'appliquent à la page de départ."
        ),
        key="exploration_attendus",
        label_visibility="collapsed",
    )
    autorisation = st.checkbox(
        "Je suis propriétaire du site ou j'ai l'autorisation de le tester.",
        key="exploration_autorisation",
    )
    colonnes = st.columns(3)
    profondeur = colonnes[0].number_input(
        "Profondeur", min_value=0, max_value=3, value=0, step=1
    )
    max_pages = colonnes[1].number_input(
        "Pages maximum", min_value=1, max_value=50, value=1, step=1
    )
    timeout_ms = colonnes[2].number_input(
        "Timeout (ms)",
        min_value=1000,
        max_value=120000,
        value=30000,
        step=1000,
    )
    captures = st.checkbox("Prendre une capture par page", value=True)

    if st.button("Obtenir le jeton de vérification"):
        if not url.strip():
            st.warning("Saisissez d'abord l'URL de votre site.")
        else:
            try:
                jeton = client.preparer_verification(api_url, url)
            except client.ErreurClient as erreur:
                st.error(str(erreur))
            else:
                st.session_state["verification_site"] = jeton

    jeton_site = st.session_state.get("verification_site")
    if isinstance(jeton_site, dict):
        st.info(
            f"Pour autoriser le domaine **{jeton_site.get('domaine', '')}**, "
            "publiez le jeton dans le fichier indiqué ci-dessous. "
            "Vous devez pouvoir modifier ce site."
        )
        st.code(
            f"Fichier : {jeton_site.get('fichier', '')}\n"
            f"Contenu exact : {jeton_site.get('jeton', '')}",
            language="text",
        )
        st.caption(
            "Alternative : ajoutez une balise "
            '<meta name="agent-qa-verification" content="JETON">'
            " dans la page d'accueil."
        )

    if st.button("Tester mon site", type="primary"):
        if not autorisation:
            st.warning("Confirmez que vous etes autorise a tester ce site.")
        elif not url.strip():
            st.warning("Saisissez l'URL de votre site.")
        else:
            try:
                attendus = parser_attendus_exploration(description_attendus)
                if not attendus:
                    raise ValueError("Decrivez au moins une verification.")
            except ValueError as erreur:
                st.error(str(erreur))
            else:
                try:
                    etat = client.lancer_exploration(
                        api_url,
                        url,
                        profondeur=int(profondeur),
                        max_pages=int(max_pages),
                        timeout_ms=int(timeout_ms),
                        captures=captures,
                        attendus=attendus,
                    )
                except client.ErreurClient as erreur:
                    st.error(str(erreur))
                else:
                    st.session_state["exploration_id"] = etat.get("id")
                    st.success(f"Test cree : {etat.get('id')}")

    identifiant = st.session_state.get("exploration_id")
    if not identifiant:
        st.info("Aucune exploration lancee dans cette session.")
        return
    try:
        etat = client.lire_exploration(api_url, str(identifiant))
    except client.ErreurClient as erreur:
        st.error(str(erreur))
        return
    st.divider()
    _afficher_resultat_exploration(etat)


def _afficher_scenarios(api_url: str, etat_api: dict[str, Any]) -> None:
    noms_cibles = etat_api.get("cibles", [])
    if not noms_cibles:
        st.warning("Aucune cible autorisee par l'API.")
        return

    try:
        descriptions = {
            str(item.get("nom")): item for item in client.cibles(api_url)
        }
    except client.ErreurClient as erreur:
        st.error(str(erreur))
        return

    cible = st.selectbox(
        "Cible",
        noms_cibles,
        format_func=lambda nom: (
            f"{nom} - {descriptions[nom].get('description', '')}"
            if nom in descriptions
            else nom
        ),
    )
    infos = descriptions.get(str(cible), {})
    scenarios_cible = {
        str(scenario.get("id")): str(scenario.get("nom", ""))
        for scenario in infos.get("scenarios", [])
        if isinstance(scenario, dict)
    }
    if infos.get("authentification_requise"):
        st.info(
            "Cette cible exige une authentification par variables "
            "d'environnement cote serveur."
        )
    if not scenarios_cible:
        st.warning("Cette cible n'expose aucun scenario valide.")
        return

    choix = st.multiselect(
        "Scenarios",
        list(scenarios_cible),
        default=list(scenarios_cible),
        format_func=lambda identifiant: (
            f"{identifiant} - {scenarios_cible[identifiant]}"
        ),
    )

    if st.button("Lancer l'agent", type="primary"):
        if not choix:
            st.warning("Selectionnez au moins un scenario.")
        else:
            try:
                etat = client.lancer_run(api_url, cible, choix)
            except client.ErreurClient as erreur:
                st.error(str(erreur))
            else:
                st.session_state["run_id"] = etat.get("id")
                st.success(f"Run cree : {etat.get('id')}")

    identifiant = st.session_state.get("run_id")
    if identifiant:
        st.divider()
        _afficher_run(api_url, str(identifiant))
    else:
        st.info("Aucun run lance dans cette session.")


SITES_RAPIDES = {
    "The Internet": "https://the-internet.herokuapp.com/",
    "UI Testing Playground": "http://uitestingplayground.com/",
    "Sauce Demo": "https://www.saucedemo.com/",
}
NOMS_CIBLES = {
    "the-internet": ("🧪", "The Internet", "Site d'entrainement public pour les testeurs."),
    "sauce-demo": ("🛒", "Sauce Demo", "Boutique en ligne de demonstration (connexion requise)."),
    "sentiment-app": ("💬", "Sentiment App", "Application locale d'analyse d'avis clients."),
}
ETAPES = [
    ("🌐", "Ouverture du navigateur", "Le robot demarre Chrome, comme un vrai utilisateur."),
    ("🧭", "Visite des pages", "Il ouvre la page de depart puis suit les liens du site."),
    ("🔎", "Verification", "Il controle erreurs, images cassees, liens morts, lenteur et textes attendus."),
    ("📸", "Captures", "Il prend une photo de chaque page comme preuve."),
    ("📄", "Ecriture du rapport", "Il redige le rapport PDF avec les explications."),
]


def _attendre(statut: str, debut_cle: str) -> None:
    """Affiche une progression animee puis relance la page automatiquement."""
    import time

    if debut_cle not in st.session_state:
        st.session_state[debut_cle] = time.time()
    ecoule = time.time() - float(st.session_state[debut_cle])
    etape = min(int(ecoule // 6), len(ETAPES) - 1)
    icone, titre, detail = ETAPES[etape]
    st.markdown(
        f'<div class="encours"><div class="radar"></div><div><b>Le robot travaille… {icone} {titre}</b>'
        f"<br>{detail} · {int(ecoule)} s</div></div>",
        unsafe_allow_html=True,
    )
    lignes = "".join(
        f'<li class="{"fait" if i < etape else "actif" if i == etape else ""}">'
        f'{"✔" if i < etape else e[0]} {e[1]}</li>'
        for i, e in enumerate(ETAPES)
    )
    st.markdown(f'<ul class="etapes-robot">{lignes}</ul>', unsafe_allow_html=True)
    st.progress(min(0.95, ecoule / 40))
    time.sleep(2)
    st.rerun()


def _verdict(probleme: int, total: int, unite: str) -> None:
    if probleme == 0:
        st.markdown(
            f'<div class="verdict ok"><span>✅</span><div><b>Tout fonctionne</b>'
            f"<br>{total} {unite} verifie(e)s, aucun probleme trouve.</div></div>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f'<div class="verdict ko"><span>⚠️</span><div><b>{probleme} probleme(s) trouve(s)</b>'
            f"<br>sur {total} {unite} verifie(e)s. Voici les explications ci-dessous.</div></div>",
            unsafe_allow_html=True,
        )


def _carte_probleme(anomalie: dict[str, Any]) -> None:
    from agent.explications import GRAVITES, expliquer

    e = expliquer(anomalie)
    couleur = GRAVITES[e["gravite"]]
    st.markdown(
        f'<div class="pb" style="border-left-color:{couleur}"><div class="pbt">{e["titre"]}'
        f'<span class="gr" style="background:{couleur}">{e["gravite"]}</span></div>'
        f'<p>🔎 <b>Ce qui se passe :</b> {e["constat"]}</p>'
        f'<p>😕 <b>Pourquoi c\'est genant :</b> {e["impact"]}</p>'
        f'<p>🛠️ <b>Que faire :</b> {e["action"]}</p></div>',
        unsafe_allow_html=True,
    )


def _simple_analyse(api_url: str) -> None:
    st.markdown(
        '<div class="etapes"><div><b>1</b>Collez l\'adresse</div>'
        "<div><b>2</b>Cliquez sur Analyser</div><div><b>3</b>Lisez le resultat</div></div>",
        unsafe_allow_html=True,
    )
    colonnes = st.columns(len(SITES_RAPIDES))
    for colonne, (nom, adresse) in zip(colonnes, SITES_RAPIDES.items(), strict=True):
        if colonne.button(f"Essayer {nom}", key=f"rapide-{nom}", width="stretch"):
            st.session_state["simple_url"] = adresse
    url = st.text_input(
        "Adresse du site a analyser",
        key="simple_url",
        placeholder="https://mon-site.com/",
    )
    with st.expander("Options (facultatif)"):
        taille = st.select_slider(
            "Taille de l'analyse",
            options=["Rapide (5 pages)", "Normale (15 pages)", "Complete (30 pages)"],
            value="Normale (15 pages)",
        )
        titre = st.text_input("Le titre de la page d'accueil doit contenir…", key="simple_titre")
        texte = st.text_input("La page d'accueil doit afficher le texte…", key="simple_texte")
    st.caption("🔒 Lecture seule : le robot ne remplit et n'envoie aucun formulaire.")
    if st.button("🚀  Analyser le site", type="primary", width="stretch", key="simple_go"):
        if not url.strip():
            st.warning("Collez d'abord l'adresse d'un site, ou cliquez sur un exemple.")
        else:
            nb_pages = {"Rapide": 5, "Normale": 15, "Complete": 30}[taille.split()[0]]
            attendus: list[dict[str, str]] = []
            if titre.strip():
                attendus.append({"type": "titre_contient", "valeur": titre.strip()})
            if texte.strip():
                attendus.append({"type": "texte_contient", "valeur": texte.strip()})
            try:
                etat = client.lancer_exploration(
                    api_url, url.strip(), profondeur=2, max_pages=nb_pages,
                    timeout_ms=30000, captures=True, attendus=attendus,
                )
            except client.ErreurClient as erreur:
                st.error(
                    f"Impossible de lancer l'analyse : {erreur}. Ce site n'est peut-etre pas "
                    "autorise : utilisez un exemple ou le Mode expert pour verifier votre domaine."
                )
            else:
                st.session_state["simple_explo"] = etat.get("id")
                st.session_state.pop("simple_explo_debut", None)
                st.rerun()

    identifiant = st.session_state.get("simple_explo")
    if not identifiant:
        return
    try:
        etat = client.lire_exploration(api_url, str(identifiant))
    except client.ErreurClient as erreur:
        st.error(str(erreur))
        return
    statut = str(etat.get("statut", ""))
    if statut in {"en_attente", "en_cours"}:
        _attendre(statut, "simple_explo_debut")
        return
    if statut == "echoue":
        st.error(f"L'analyse n'a pas pu aboutir : {etat.get('erreur')}")
        return
    rapport = etat.get("rapport") or {}
    pages = [p for p in rapport.get("pages", []) if isinstance(p, dict)]
    avec = [p for p in pages if p.get("anomalies")]
    st.divider()
    if not pages:
        erreurs = rapport.get("erreurs_navigation") or []
        detail = str(erreurs[0].get("erreur", "")).splitlines()[0] if erreurs else ""
        st.markdown(
            '<div class="verdict ko"><span>🚫</span><div><b>Le site ne repond pas</b>'
            "<br>Le robot n'a pu ouvrir aucune page. Verifiez l'adresse ou que le site est en ligne."
            "</div></div>",
            unsafe_allow_html=True,
        )
        if detail:
            st.caption(f"Detail technique : {detail}")
        return
    _verdict(len(avec), len(pages), "page")
    c = st.columns(4)
    c[0].metric("Pages visitees", len(pages))
    c[1].metric("Pages avec probleme", len(avec))
    c[2].metric("Pages saines", len(pages) - len(avec))
    c[3].metric("Duree", f"{int((rapport.get('resume') or {}).get('duree_ms', 0)) / 1000:.0f} s")
    _boutons_rapport(rapport.get("fichiers"), f"simple-{identifiant}")
    for page in avec:
        st.markdown(f"### 📄 {page.get('titre') or 'Page'}")
        st.caption(str(page.get("url", "")))
        gauche, droite = st.columns([2, 3])
        capture = _chemin_capture(page.get("capture"))
        with gauche:
            if capture is not None:
                st.image(str(capture), width="stretch")
            else:
                st.caption("Pas de capture.")
        with droite:
            for anomalie in page.get("anomalies", []):
                if isinstance(anomalie, dict):
                    _carte_probleme(anomalie)
    saines = [p for p in pages if not p.get("anomalies")]
    if saines:
        st.markdown("### ✅ Pages sans probleme")
        for page in saines:
            st.markdown(f"- **{page.get('titre') or 'Page'}** — {page.get('url', '')}")
    with st.expander("📸 Toutes les captures"):
        _galerie_captures(rapport)


def _simple_tests(api_url: str, etat_api: dict[str, Any]) -> None:
    try:
        infos = {str(i.get("nom")): i for i in client.cibles(api_url)}
    except client.ErreurClient as erreur:
        st.error(str(erreur))
        return
    st.markdown(
        "Des **tests deja ecrits** : chaque test est un parcours d'utilisateur "
        "(ouvrir une page, cliquer, verifier un texte). Vous n'avez rien a ecrire : "
        "choisissez une application, cochez les tests, lancez."
    )
    noms = [n for n in etat_api.get("cibles", []) if n in infos]
    if not noms:
        st.warning("Aucune application disponible.")
        return
    cible = st.radio(
        "Application a tester",
        noms,
        horizontal=True,
        format_func=lambda n: f"{NOMS_CIBLES.get(n, ('🌐', n, ''))[0]} {NOMS_CIBLES.get(n, ('', n, ''))[1]}",
        key="simple_cible",
    )
    st.caption(NOMS_CIBLES.get(str(cible), ("", "", infos[str(cible)].get("description", "")))[2])
    if infos[str(cible)].get("authentification_requise"):
        st.info("🔑 Cette application demande une connexion, configuree cote serveur.")
    scenarios = [x for x in infos[str(cible)].get("scenarios", []) if isinstance(x, dict)]
    choix = []
    for sc in scenarios:
        if st.checkbox(f"✔ {sc.get('nom', sc.get('id'))}", value=True, key=f"sc-{cible}-{sc.get('id')}"):
            choix.append(str(sc.get("id")))
    if st.button("▶️  Lancer les tests", type="primary", width="stretch", key="simple_run_go"):
        if not choix:
            st.warning("Cochez au moins un test.")
        else:
            try:
                etat = client.lancer_run(api_url, str(cible), choix)
            except client.ErreurClient as erreur:
                st.error(str(erreur))
            else:
                st.session_state["simple_run"] = etat.get("id")
                st.session_state.pop("simple_run_debut", None)
                st.rerun()
    identifiant = st.session_state.get("simple_run")
    if not identifiant:
        return
    try:
        etat = client.lire_run(api_url, str(identifiant))
    except client.ErreurClient as erreur:
        st.error(str(erreur))
        return
    statut = str(etat.get("statut", ""))
    if statut in {"en_attente", "en_cours"}:
        _attendre(statut, "simple_run_debut")
        return
    if statut == "echoue":
        st.error(f"Les tests n'ont pas pu s'executer : {etat.get('erreur')}")
        return
    rapport = etat.get("rapport") or {}
    resultats = [r for r in rapport.get("resultats", []) if isinstance(r, dict)]
    ko = [r for r in resultats if not r.get("conforme")]
    st.divider()
    _verdict(len(ko), len(resultats), "test")
    for r in resultats:
        ok = bool(r.get("conforme"))
        icone = "✅" if ok else "❌"
        etat_txt = "Reussi : resultat conforme a l'attendu" if ok else "Echec : resultat different de l'attendu"
        st.markdown(
            f'<div class="ligne-test {"ok" if ok else "ko"}">{icone} <b>{r.get("nom", r.get("id"))}</b>'
            f'<span>{etat_txt} · {int(r.get("duree_ms", 0)) / 1000:.1f} s</span></div>',
            unsafe_allow_html=True,
        )
        for anomalie in r.get("anomalies", []) or []:
            if isinstance(anomalie, dict):
                _carte_probleme(anomalie)
    _boutons_rapport(rapport.get("fichiers"), f"simple-run-{identifiant}")


STYLE_MODERNE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.stApp {
  background: radial-gradient(1200px 600px at 10% -10%, rgba(34,211,238,.18), transparent 60%),
              radial-gradient(900px 500px at 100% 0%, rgba(168,85,247,.18), transparent 60%),
              #070B14;
}
[data-testid="stSidebar"] { background: rgba(17,24,39,.85); border-right: 1px solid rgba(34,211,238,.15); }
.hero { padding: 34px 38px; border-radius: 22px; margin-bottom: 18px;
  background: linear-gradient(135deg, rgba(34,211,238,.14), rgba(168,85,247,.14));
  border: 1px solid rgba(34,211,238,.25); box-shadow: 0 0 40px rgba(34,211,238,.10);
  position: relative; overflow: hidden; }
.hero:after { content:""; position:absolute; left:0; right:0; height:2px; top:0;
  background: linear-gradient(90deg, transparent, #22D3EE, transparent);
  animation: scan 3.5s linear infinite; opacity:.45; }
@keyframes scan { 0%{top:0} 100%{top:100%} }
.hero h1 { font-size: 46px; font-weight: 800; margin: 0;
  background: linear-gradient(90deg,#22D3EE,#A855F7); -webkit-background-clip:text; color: transparent; }
.hero p { color:#CBD5E1; font-size:18px; margin:8px 0 18px; }
.pill { display:inline-block; padding:6px 14px; margin-right:8px; border-radius:999px;
  background: rgba(255,255,255,.06); border:1px solid rgba(255,255,255,.12); font-size:14px; color:#E5E7EB; }
.pill b { color:#22D3EE; }
.dot { display:inline-block; width:9px; height:9px; border-radius:50%; background:#22C55E;
  box-shadow:0 0 10px #22C55E; margin-right:6px; animation: pulse 1.6s infinite; }
@keyframes pulse { 50% { opacity:.35 } }
[data-testid="stMetric"] { background: rgba(17,24,39,.75); border:1px solid rgba(34,211,238,.18);
  border-radius:16px; padding:16px 18px; transition: transform .2s, box-shadow .2s; }
[data-testid="stMetric"]:hover { transform: translateY(-3px); box-shadow:0 8px 28px rgba(34,211,238,.18); }
[data-testid="stMetricValue"] { font-size: 38px; font-weight: 800; color:#22D3EE; }
.stTabs [data-baseweb="tab-list"] { gap: 8px; }
.stTabs [data-baseweb="tab"] { background: rgba(17,24,39,.7); border-radius: 12px 12px 0 0; padding: 10px 22px; font-weight:600; }
.stTabs [aria-selected="true"] { background: linear-gradient(135deg, rgba(34,211,238,.25), rgba(168,85,247,.25)); }
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
  border-radius: 12px; font-weight: 700; border: 0; color: #070B14;
  background: linear-gradient(90deg,#22D3EE,#A855F7); transition: transform .15s, box-shadow .15s; }
.stButton > button:hover, .stDownloadButton > button:hover, .stFormSubmitButton > button:hover {
  transform: translateY(-2px); box-shadow: 0 6px 24px rgba(168,85,247,.35); color:#070B14; }
[data-testid="stDataFrame"], [data-testid="stExpander"] { border-radius: 14px; border:1px solid rgba(255,255,255,.08); }
.etapes { display:flex; gap:12px; margin: 6px 0 18px; }
.etapes div { flex:1; background: rgba(17,24,39,.75); border:1px solid rgba(34,211,238,.2);
  border-radius: 14px; padding: 14px; font-size: 16px; }
.etapes b { display:inline-block; width:30px; height:30px; line-height:30px; text-align:center; margin-right:10px;
  border-radius:50%; background: linear-gradient(135deg,#22D3EE,#A855F7); color:#070B14; }
.verdict { display:flex; gap:18px; align-items:center; padding: 22px 26px; border-radius: 18px; margin: 10px 0 18px; font-size: 18px; }
.verdict span { font-size: 46px; }
.verdict b { font-size: 26px; }
.verdict.ok { background: rgba(34,197,94,.12); border:1px solid rgba(34,197,94,.45); }
.verdict.ko { background: rgba(245,158,11,.12); border:1px solid rgba(245,158,11,.45); }
.pb { background: rgba(17,24,39,.8); border:1px solid rgba(255,255,255,.08); border-left: 6px solid #999;
  border-radius: 12px; padding: 12px 16px; margin-bottom: 10px; }
.pb .pbt { font-size: 18px; font-weight: 800; margin-bottom: 6px; }
.pb p { margin: 3px 0; font-size: 15px; color: #CBD5E1; }
.gr { color:#fff; font-size: 11px; padding: 2px 9px; border-radius: 999px; margin-left: 8px; vertical-align: middle; }
.encours { display:flex; gap:16px; align-items:center; padding: 18px; border-radius: 16px;
  background: rgba(34,211,238,.08); border: 1px solid rgba(34,211,238,.3); margin: 10px 0; font-size: 17px; }
.radar { width: 42px; height: 42px; border-radius: 50%; border: 3px solid rgba(34,211,238,.25);
  border-top-color: #22D3EE; animation: tourne 1s linear infinite; }
@keyframes tourne { to { transform: rotate(360deg); } }
.ligne-test { padding: 12px 16px; border-radius: 12px; margin: 6px 0; font-size: 16px;
  background: rgba(17,24,39,.8); border: 1px solid rgba(255,255,255,.08); }
.ligne-test.ok { border-left: 6px solid #22C55E; } .ligne-test.ko { border-left: 6px solid #EF4444; }
.ligne-test span { float: right; color: #94A3B8; font-size: 14px; }
.etapes-robot { list-style:none; padding:0; display:flex; gap:8px; flex-wrap:wrap; }
.etapes-robot li { padding:6px 12px; border-radius:999px; background:rgba(255,255,255,.05);
  border:1px solid rgba(255,255,255,.1); color:#64748B; font-size:14px; }
.etapes-robot li.fait { color:#22C55E; border-color:rgba(34,197,94,.4); }
.etapes-robot li.actif { color:#22D3EE; border-color:#22D3EE; box-shadow:0 0 12px rgba(34,211,238,.35); }
#MainMenu, footer { visibility: hidden; }
</style>
"""


def _entete_moderne(etat: dict[str, Any] | None) -> None:
    st.markdown(STYLE_MODERNE, unsafe_allow_html=True)
    version = etat.get("version", "?") if etat else "?"
    connecte = (
        '<span class="pill"><span class="dot"></span>API connectee</span>'
        if etat
        else '<span class="pill">API hors ligne</span>'
    )
    st.markdown(
        f"""<div class="hero"><h1>Agent QA logiciel</h1>
<p>Un robot qui ouvre votre site, le parcourt et detecte les problemes a votre place.</p>
{connecte}<span class="pill">Version <b>{version}</b></span>
<span class="pill"><b>5</b> types de defauts</span>
<span class="pill">Rapport <b>PDF</b> avec captures</span></div>""",
        unsafe_allow_html=True,
    )


def main() -> None:
    st.set_page_config(page_title="Agent QA logiciel", page_icon="🤖", layout="wide")

    with st.sidebar:
        st.header("Connexion")
        api_url = st.text_input("URL de l'API", value=API_URL_DEFAUT)
        st.caption("Verifiez que l'API FastAPI est demarree avant de lancer un run.")

    try:
        etat_api = client.sante(api_url)
    except client.ErreurClient as erreur:
        _entete_moderne(None)
        st.error("API injoignable")
        st.code(message_api_injoignable(api_url, erreur))
        st.info(
            "Commande de demarrage : .venv\\Scripts\\python -m uvicorn "
            "api.main:app --host 127.0.0.1 --port 8100"
        )
        return

    _entete_moderne(etat_api)
    onglet_analyse, onglet_tests, onglet_expert = st.tabs(
        ["🚀  Analyser un site", "✅  Tests prets", "⚙️  Mode expert"]
    )
    with onglet_analyse:
        _simple_analyse(api_url)
    with onglet_tests:
        _simple_tests(api_url, etat_api)
    with onglet_expert:
        _afficher_sante(etat_api, api_url)
        with st.expander("Historique des rapports"):
            _afficher_historique(api_url)
        with st.expander("Metriques agregees"):
            _afficher_metriques(api_url)
        onglet_scenarios, onglet_exploration = st.tabs(
            ["🧪  Scenarios", "🌐  Explorer un site"]
        )
        with onglet_scenarios:
            _afficher_scenarios(api_url, etat_api)
        with onglet_exploration:
            _afficher_exploration(api_url)


if __name__ == "__main__":
    main()
