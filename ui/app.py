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
        st.info("Execution en cours. Cliquez sur Rafraichir l'etat pour mettre a jour.")
        if st.button("Rafraichir l'etat"):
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
        st.info("Exploration en cours. Rafraichissez l'etat pour actualiser.")
        if st.button("Rafraichir l'exploration"):
            st.rerun()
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

    captures = [
        Path(str(chemin))
        for chemin in rapport.get("captures", [])
        if str(chemin).strip()
    ]
    captures = [chemin for chemin in captures if chemin.is_file()]
    if captures:
        st.caption("Captures locales")
        for capture in captures:
            st.image(str(capture), caption=capture.name)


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
    captures = st.checkbox("Prendre une capture par page", value=False)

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


def main() -> None:
    st.set_page_config(page_title="Agent QA logiciel", layout="wide")
    st.title("Agent QA logiciel")
    st.caption(
        "Lancement et suivi des scenarios de l'agent QA sur les cibles declarees."
    )

    with st.sidebar:
        st.header("Connexion")
        api_url = st.text_input("URL de l'API", value=API_URL_DEFAUT)
        st.caption("Verifiez que l'API FastAPI est demarree avant de lancer un run.")

    try:
        etat_api = client.sante(api_url)
    except client.ErreurClient as erreur:
        st.error("API injoignable")
        st.code(message_api_injoignable(api_url, erreur))
        st.info(
            "Commande de demarrage : .venv\\Scripts\\python -m uvicorn "
            "api.main:app --host 127.0.0.1 --port 8100"
        )
        return

    _afficher_sante(etat_api, api_url)
    with st.expander("Historique des rapports"):
        _afficher_historique(api_url)
    with st.expander("Metriques agregees"):
        _afficher_metriques(api_url)
    st.divider()
    onglet_scenarios, onglet_exploration = st.tabs(
        ["Scenarios", "Explorer un site"]
    )
    with onglet_scenarios:
        _afficher_scenarios(api_url, etat_api)
    with onglet_exploration:
        _afficher_exploration(api_url)


if __name__ == "__main__":
    main()
