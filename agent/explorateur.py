"""Exploration en largeur d'un site, avec controles universels et rapports."""
from __future__ import annotations

import html
import json
import os
import re
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable, Literal

from playwright.sync_api import Page, sync_playwright

from agent import checks, config
from agent.targets import CibleInvalide, charger_toutes_cibles

AGENT_UTILISATEUR = "agent-qa/1.1.1 (+https://github.com/chouikh-adam/agent-qa)"
DOMAINES_AUTORISES = (
    "the-internet.herokuapp.com",
    "uitestingplayground.com",
    "saucedemo.com",
    "localhost",
    "127.0.0.1",
)
MAX_LIENS_DECOUVERTS = 200
MAX_ERREURS_DETAIL = 20


class ErreurExploration(RuntimeError):
    """Erreur d'exploration lisible par l'utilisateur."""


class ProprieteNonVerifiee(ErreurExploration):
    """Le domaine n'a fourni ni fichier well-known ni balise meta valides."""

    def __init__(self, domaine: str) -> None:
        super().__init__(
            f"propriete non verifiee pour {domaine!r} : ajoutez "
            f"https://{domaine}/.well-known/agent-qa.txt avec le jeton affiche "
            f"par 'agent-qa jeton {domaine}', ou une balise "
            f'<meta name="agent-qa-verification" content="..."> sur la page '
            "d'accueil."
        )
        self.domaine = domaine


@dataclass(frozen=True)
class AttenduPersonnalise:
    type: Literal["titre_contient", "texte_contient", "url_contient"]
    valeur: str


@dataclass(frozen=True)
class OptionsExploration:
    """Limites et temporisations d'une exploration."""

    profondeur: int = 2
    max_pages: int = 20
    timeout_ms: int = 30000
    delai_s: float = 1.0
    max_liens_par_page: int = 5
    delai_liens_s: float = 0.25
    captures_dir: Path | None = None
    headless: bool = True
    attendus: tuple[AttenduPersonnalise, ...] = ()

    def __post_init__(self) -> None:
        if self.profondeur < 0:
            raise ValueError("profondeur negative")
        if self.max_pages < 1:
            raise ValueError("max_pages doit etre positif")
        if self.timeout_ms < 1:
            raise ValueError("timeout_ms doit etre positif")
        if self.delai_s < 0 or self.delai_liens_s < 0:
            raise ValueError("delai negatif")


@dataclass(frozen=True)
class PreuvePropriete:
    """Methode de verification retenue, sans jamais conserver le jeton."""

    domaine: str
    methode: str


@dataclass
class PageExploree:
    """Une page chargee, ses constats et sa capture."""

    url: str
    profondeur: int
    statut: int
    titre: str
    duree_ms: int
    capture: str | None = None
    liens: list[str] = field(default_factory=list)
    formulaires: list[dict[str, Any]] = field(default_factory=list)
    redirections: list[dict[str, str]] = field(default_factory=list)
    images_sans_alt: list[str] = field(default_factory=list)
    images_cassees: list[str] = field(default_factory=list)
    anomalies: list[checks.Anomalie] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)

    def vers_dict(self) -> dict[str, Any]:
        return {
            "url": self.url,
            "profondeur": self.profondeur,
            "statut": self.statut,
            "titre": self.titre,
            "duree_ms": self.duree_ms,
            "capture": self.capture,
            "liens": self.liens,
            "formulaires": self.formulaires,
            "redirections": self.redirections,
            "images_sans_alt": self.images_sans_alt,
            "images_cassees": self.images_cassees,
            "anomalies": [
                {
                    "type": anomalie.type,
                    "message": anomalie.message,
                    "details": anomalie.details,
                }
                for anomalie in self.anomalies
            ],
            "details": self.details,
        }


@dataclass
class ResultatExploration:
    """Resultat complet d'une exploration."""

    url_depart: str
    domaine: str
    preuve: PreuvePropriete
    options: OptionsExploration
    demarre_le: str
    duree_ms: int = 0
    pages: list[PageExploree] = field(default_factory=list)
    pages_refusees_robots: list[str] = field(default_factory=list)
    pages_non_explorees: list[str] = field(default_factory=list)
    ressources_non_explorees: list[dict[str, str]] = field(default_factory=list)
    erreurs_navigation: list[dict[str, str]] = field(default_factory=list)
    interruption: str | None = None

    def categories(self) -> dict[str, int]:
        comptes: dict[str, int] = {}
        for page in self.pages:
            for anomalie in page.anomalies:
                comptes[anomalie.type] = comptes.get(anomalie.type, 0) + 1
        return dict(sorted(comptes.items()))

    def vers_dict(self) -> dict[str, Any]:
        captures = [page.capture for page in self.pages if page.capture]
        return {
            "url_depart": self.url_depart,
            "domaine": self.domaine,
            "genere_le": self.demarre_le,
            "duree_ms": self.duree_ms,
            "statut": "interrompue" if self.interruption else "terminee",
            "interruption": self.interruption,
            "options": {
                "profondeur": self.options.profondeur,
                "max_pages": self.options.max_pages,
                "timeout_ms": self.options.timeout_ms,
                "delai_s": self.options.delai_s,
                "max_liens_par_page": self.options.max_liens_par_page,
                "attendus": [
                    {"type": attendu.type, "valeur": attendu.valeur}
                    for attendu in self.options.attendus
                ],
            },
            "verification_propriete": {
                "domaine": self.preuve.domaine,
                "methode": self.preuve.methode,
            },
            "resume": {
                "pages_visitees": len(self.pages),
                "pages_refusees_robots": len(self.pages_refusees_robots),
                "pages_non_explorees": len(self.pages_non_explorees),
                "ressources_non_explorees": len(self.ressources_non_explorees),
                "erreurs_navigation": len(self.erreurs_navigation),
                "anomalies": sum(len(page.anomalies) for page in self.pages),
                "duree_ms": self.duree_ms,
            },
            "anomalies_par_categorie": self.categories(),
            "pages": [page.vers_dict() for page in self.pages],
            "pages_refusees_robots": self.pages_refusees_robots,
            "pages_non_explorees": self.pages_non_explorees,
            "ressources_non_explorees": self.ressources_non_explorees,
            "erreurs_navigation": self.erreurs_navigation,
            "captures": captures,
        }


class _ParseurMeta(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.jetons: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() != "meta":
            return
        valeurs = {cle.lower(): valeur for cle, valeur in attrs if cle}
        if (valeurs.get("name") or "").lower() != "agent-qa-verification":
            return
        contenu = valeurs.get("content")
        if contenu:
            self.jetons.append(contenu.strip())


def _maintenant_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _telecharger_texte(url: str, timeout_s: float = 10.0) -> str:
    requete = urllib.request.Request(url, headers={"User-Agent": AGENT_UTILISATEUR})
    with urllib.request.urlopen(requete, timeout=timeout_s) as reponse:
        return reponse.read().decode("utf-8", errors="replace")


def _domaine_sans_port(url: str) -> str:
    morceaux = urllib.parse.urlsplit(url)
    return (morceaux.hostname or "").strip().lower().rstrip(".")


def _origine(url: str) -> str:
    morceaux = urllib.parse.urlsplit(url)
    return morceaux.netloc.lower()


def _est_ressource_tierce(url: str, page_url: str) -> bool:
    origine = _origine(url)
    return bool(origine) and origine != _origine(page_url)


def _url_requete(requete: str) -> str:
    return requete.rsplit(" : ", 1)[0]


def _est_telechargement(erreur: Exception) -> bool:
    return "download is starting" in str(erreur).lower()


def _message_erreur(erreur: Exception) -> str:
    return f"{type(erreur).__name__}: {erreur}"


def normaliser_domaine(domaine: str) -> str:
    """Normalise un domaine nu, avec ou sans port, sans chemin."""
    valeur = domaine.strip().lower()
    if "://" in valeur:
        valeur = _domaine_sans_port(valeur)
    elif any(caractere in valeur for caractere in "/?#"):
        raise ValueError(f"domaine invalide : {domaine!r}")
    elif ":" in valeur:
        valeur = _domaine_sans_port(f"http://{valeur}")
    if not valeur:
        raise ValueError("domaine vide")
    if not re.fullmatch(r"[a-z0-9.-]+", valeur):
        raise ValueError(f"domaine invalide : {domaine!r}")
    return valeur


def _domaines_cibles() -> set[str]:
    domaines: set[str] = set()
    try:
        cibles = charger_toutes_cibles()
    except (CibleInvalide, OSError):
        return domaines
    for cible in cibles.values():
        for url in (cible.base_url, cible.api_url, cible.ui_url):
            domaine = _domaine_sans_port(url)
            if domaine:
                domaines.add(domaine)
    return domaines


def est_domaine_autorise(domaine: str) -> bool:
    """Liste blanche exacte, avec sous-domaines pour les domaines declares."""
    normalise = domaine.strip().lower().rstrip(".")
    autorises = set(DOMAINES_AUTORISES) | _domaines_cibles()
    for autorise in autorises:
        if normalise == autorise or normalise.endswith("." + autorise):
            return True
    return False


def _fichier_jetons() -> Path:
    surcharge = os.environ.get("AGENT_QA_JETONS_FILE")
    if surcharge:
        return Path(surcharge)
    racine = Path(os.environ.get("LOCALAPPDATA", str(Path.home())))
    return racine / "agent-qa" / "jetons.json"


def jeton_pour_domaine(domaine: str) -> str:
    """Retourne un jeton stable, stocke hors du depot par defaut."""
    normalise = normaliser_domaine(domaine)
    chemin = _fichier_jetons()
    try:
        data = json.loads(chemin.read_text(encoding="utf-8")) if chemin.is_file() else {}
    except (OSError, json.JSONDecodeError) as erreur:
        raise ErreurExploration(f"jetons illisibles dans {chemin} : {erreur}") from erreur
    if not isinstance(data, dict):
        raise ErreurExploration(f"jetons invalides dans {chemin} : objet attendu")
    existant = data.get(normalise)
    if isinstance(existant, str) and existant:
        return existant
    jeton = secrets.token_urlsafe(24)
    data[normalise] = jeton
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return jeton


def _meta_jeton(contenu: str) -> str | None:
    parseur = _ParseurMeta()
    try:
        parseur.feed(contenu)
    except Exception:  # noqa: BLE001 - HTML incomplet tolere
        return None
    return parseur.jetons[0] if parseur.jetons else None


def _verifier_propriete(url: str) -> PreuvePropriete:
    domaines = _domaine_sans_port(url)
    if not domaines:
        raise ErreurExploration(f"URL sans domaine : {url!r}")
    if est_domaine_autorise(domaines):
        return PreuvePropriete(domaines, "liste_blanche")
    jeton = jeton_pour_domaine(domaines)
    morceaux = urllib.parse.urlsplit(url)
    well_known = f"https://{morceaux.netloc}/.well-known/agent-qa.txt"
    try:
        if _telecharger_texte(well_known).strip() == jeton:
            return PreuvePropriete(domaines, "fichier_well_known")
    except (OSError, urllib.error.URLError):
        pass
    try:
        if _meta_jeton(_telecharger_texte(url)) == jeton:
            return PreuvePropriete(domaines, "meta_accueil")
    except (OSError, urllib.error.URLError):
        pass
    raise ProprieteNonVerifiee(domaines)


def _normaliser_url(url: str) -> str:
    morceaux = urllib.parse.urlsplit(url.strip())
    if morceaux.scheme.lower() not in {"http", "https"} or not morceaux.netloc:
        raise ErreurExploration(f"URL http/https requise : {url!r}")
    chemin = morceaux.path or "/"
    return urllib.parse.urlunsplit(
        (morceaux.scheme.lower(), morceaux.netloc.lower(), chemin, morceaux.query, "")
    )


def _meme_origine(url: str, depart: str) -> bool:
    morceaux = urllib.parse.urlsplit(url)
    base = urllib.parse.urlsplit(depart)
    return (
        morceaux.scheme.lower() in {"http", "https"}
        and morceaux.netloc.lower() == base.netloc.lower()
    )


def _slug_domaine(url: str) -> str:
    morceaux = urllib.parse.urlsplit(url)
    valeur = f"{morceaux.hostname or 'site'}-{morceaux.port or ''}".strip("-")
    return re.sub(r"[^a-z0-9]+", "-", valeur.lower()).strip("-") or "site"


def _liens_same_origine(liens: list[str], depart: str) -> list[str]:
    resultat: list[str] = []
    vus: set[str] = set()
    for lien in liens:
        if not isinstance(lien, str) or not lien.strip():
            continue
        absolu = urllib.parse.urljoin(depart, lien)
        if not _meme_origine(absolu, depart):
            continue
        try:
            normalise = _normaliser_url(absolu)
        except ErreurExploration:
            continue
        if normalise in vus:
            continue
        vus.add(normalise)
        resultat.append(normalise)
        if len(resultat) >= MAX_LIENS_DECOUVERTS:
            break
    return resultat


class RobotsPolicy:
    """Lecture de robots.txt, avec tolerance des indisponibilites."""

    def __init__(self, depart: str) -> None:
        self.disponible = False
        self.erreur = ""
        self._parser = urllib.robotparser.RobotFileParser()
        robots_url = urllib.parse.urljoin(depart, "/robots.txt")
        try:
            contenu = _telecharger_texte(robots_url)
            self._parser.parse(contenu.splitlines())
            self.disponible = True
        except (OSError, urllib.error.URLError) as erreur:
            self.erreur = str(erreur)

    def autorise(self, url: str) -> bool:
        if not self.disponible:
            return True
        return self._parser.can_fetch(AGENT_UTILISATEUR, url)


class PageExploration:
    """Adaptateur Playwright pour les controles d'une page."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.erreurs_console: list[str] = []
        self.requetes_echouees: list[str] = []
        self.reponses_erreur: list[dict[str, Any]] = []
        self._brancher_evenements()

    def _brancher_evenements(self) -> None:
        self.page.on("console", self._sur_console)
        self.page.on("pageerror", self._sur_pageerror)
        self.page.on("requestfailed", self._sur_requestfailed)
        self.page.on("response", self._sur_response)

    def _sur_console(self, message: Any) -> None:
        if getattr(message, "type", "") == "error":
            texte = str(getattr(message, "text", ""))
            if texte and texte not in self.erreurs_console:
                self.erreurs_console.append(texte)

    def _sur_pageerror(self, erreur: Any) -> None:
        texte = str(erreur)
        if texte and texte not in self.erreurs_console:
            self.erreurs_console.append(texte)

    def _sur_requestfailed(self, requete: Any) -> None:
        texte = f"{getattr(requete, 'url', '?')} : {getattr(requete, 'failure', '?')}"
        if texte not in self.requetes_echouees:
            self.requetes_echouees.append(texte)

    def _sur_response(self, reponse: Any) -> None:
        try:
            statut = int(reponse.status)
        except (AttributeError, TypeError, ValueError):
            return
        if statut >= 400:
            erreur = {"url": str(getattr(reponse, "url", "?")), "statut": statut}
            if erreur not in self.reponses_erreur:
                self.reponses_erreur.append(erreur)

    def charger(self, url: str, timeout_ms: int) -> tuple[int, str]:
        reponse = self.page.goto(
            url, wait_until="domcontentloaded", timeout=timeout_ms
        )
        try:
            self.page.wait_for_load_state("load", timeout=min(timeout_ms, 5000))
        except Exception:  # noqa: BLE001 - certaines pages restent ouvertes
            pass
        statut = int(reponse.status) if reponse is not None else 0
        return statut, self.page.url

    def titre(self) -> str:
        try:
            return str(self.page.title())
        except Exception:  # noqa: BLE001
            return ""

    def texte_visible(self) -> str:
        try:
            return str(self.page.locator("body").inner_text())
        except Exception:  # noqa: BLE001
            return ""

    def liens(self) -> list[str]:
        try:
            valeurs = self.page.eval_on_selector_all(
                "a[href]",
                "elements => elements.map(e => e.href)",
            )
        except Exception:  # noqa: BLE001
            return []
        return [str(valeur) for valeur in valeurs if valeur]

    def images(self) -> list[dict[str, Any]]:
        try:
            valeurs = self.page.eval_on_selector_all(
                "img",
                "elements => elements.map(e => ({"
                "src: e.currentSrc || e.src || '',"
                "alt: e.getAttribute('alt'),"
                "largeur: e.naturalWidth"
                "}))",
            )
        except Exception:  # noqa: BLE001
            return []
        return [valeur for valeur in valeurs if isinstance(valeur, dict)]

    def formulaires(self) -> list[dict[str, Any]]:
        try:
            valeurs = self.page.eval_on_selector_all(
                "form",
                "elements => elements.map(e => ({"
                "action: e.getAttribute('action') || '',"
                "methode: (e.getAttribute('method') || 'get').toLowerCase(),"
                "champs: e.querySelectorAll('input, textarea, select').length"
                "}))",
            )
        except Exception:  # noqa: BLE001
            return []
        return [valeur for valeur in valeurs if isinstance(valeur, dict)]

    def capturer(self, chemin: Path) -> None:
        chemin.parent.mkdir(parents=True, exist_ok=True)
        self.page.screenshot(path=str(chemin), full_page=True)

    def fermer(self) -> None:
        try:
            self.page.close()
        except Exception:  # noqa: BLE001
            pass


class SessionExploration:
    """Session Chromium minimale, une page isolee par URL."""

    def __init__(self, headless: bool = True) -> None:
        self._playwright: Any = None
        self._browser: Any = None
        self._contexte: Any = None
        self.headless = headless

    def __enter__(self) -> SessionExploration:
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch(headless=self.headless)
        self._contexte = self._browser.new_context(
            viewport={"width": 1280, "height": 900}
        )
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self.fermer()

    def nouvelle_page(self) -> PageExploration:
        if self._contexte is None:
            raise RuntimeError("session non ouverte")
        return PageExploration(self._contexte.new_page())

    def fermer(self) -> None:
        if self._contexte is not None:
            self._contexte.close()
            self._contexte = None
        if self._browser is not None:
            self._browser.close()
            self._browser = None
        if self._playwright is not None:
            self._playwright.stop()
            self._playwright = None


def _head(url: str, timeout_s: float = 10.0) -> int:
    requete = urllib.request.Request(
        url, method="HEAD", headers={"User-Agent": AGENT_UTILISATEUR}
    )
    with urllib.request.urlopen(requete, timeout=timeout_s) as reponse:
        return int(reponse.status)


def _verifier_liens_morts(
    liens: list[str], depart: str, options: OptionsExploration
) -> list[dict[str, Any]]:
    candidats = [
        lien
        for lien in _liens_same_origine(liens, depart)
        if _normaliser_url(lien) != _normaliser_url(depart)
    ][: options.max_liens_par_page]
    morts: list[dict[str, Any]] = []
    for index, lien in enumerate(candidats):
        if index:
            time.sleep(options.delai_liens_s)
        try:
            statut = _head(lien, timeout_s=max(1.0, options.timeout_ms / 1000))
        except urllib.error.HTTPError as erreur:
            statut = int(erreur.code)
        except (OSError, urllib.error.URLError):
            statut = 0
        if statut in {405, 501}:
            continue
        if statut == 0 or statut in {404, 410}:
            morts.append({"url": lien, "statut": statut})
    return morts


def _anomalies_images(images: list[dict[str, Any]]) -> tuple[list[str], list[str]]:
    sans_alt: list[str] = []
    cassees: list[str] = []
    for image in images:
        source = str(image.get("src", ""))
        alt = image.get("alt")
        if alt is None:
            sans_alt.append(source or "image sans source")
        try:
            largeur = int(image.get("largeur", 1))
        except (TypeError, ValueError):
            largeur = 1
        if source and largeur == 0:
            cassees.append(source)
    return sans_alt, cassees


def _verifier_attendus_personnalises(
    attendus: tuple[AttenduPersonnalise, ...],
    titre: str,
    texte_visible: str,
    url: str,
) -> tuple[list[checks.Anomalie], list[dict[str, Any]]]:
    valeurs = {
        "titre_contient": titre,
        "texte_contient": texte_visible,
        "url_contient": url,
    }
    anomalies: list[checks.Anomalie] = []
    resultats: list[dict[str, Any]] = []
    for attendu in attendus:
        observation = valeurs[attendu.type]
        conforme = attendu.valeur.casefold() in observation.casefold()
        resultats.append(
            {"type": attendu.type, "valeur": attendu.valeur, "conforme": conforme}
        )
        if not conforme:
            anomalies.append(
                checks.Anomalie(
                    checks.CONTENU_INATTENDU,
                    f"{attendu.type} non satisfait : {attendu.valeur}",
                    {"type": attendu.type, "attendu": attendu.valeur},
                )
            )
    return anomalies, resultats


def _analyser_page(
    page: PageExploration,
    url: str,
    profondeur: int,
    index: int,
    options: OptionsExploration,
) -> PageExploree:
    debut = time.perf_counter()
    statut, url_finale = page.charger(url, options.timeout_ms)
    duree_ms = int((time.perf_counter() - debut) * 1000)
    titre = page.titre()
    texte_visible = (
        page.texte_visible()
        if index == 1
        and any(attendu.type == "texte_contient" for attendu in options.attendus)
        else ""
    )
    liens = page.liens()
    images = page.images()
    sans_alt, cassees = _anomalies_images(images)
    formulaires = page.formulaires()
    redirections: list[dict[str, str]] = []
    if _normaliser_url(url_finale) != _normaliser_url(url):
        redirections.append({"depuis": url, "vers": url_finale})
    anomalies: list[checks.Anomalie] = []
    attendus_personnalises: list[dict[str, Any]] = []
    if index == 1:
        anomalies_attendus, attendus_personnalises = _verifier_attendus_personnalises(
            options.attendus, titre, texte_visible, url_finale
        )
        anomalies.extend(anomalies_attendus)
    if statut == 0:
        anomalies.append(
            checks.Anomalie(
                checks.ERREUR_HTTP,
                "aucune reponse HTTP recue",
                {"url": url},
            )
        )
    elif statut >= 400:
        anomalies.append(
            checks.Anomalie(
                checks.ERREUR_HTTP,
                f"statut HTTP {statut}",
                {"url": url, "statut": statut},
            )
        )
    ressources_tierces: list[str] = []
    for erreur in page.erreurs_console[:MAX_ERREURS_DETAIL]:
        if erreur.startswith("Failed to load resource"):
            continue
        anomalies.append(
            checks.Anomalie(
                checks.PAGE_CASSEE,
                f"erreur console : {erreur}",
                {"url": url},
            )
        )
    for requete in page.requetes_echouees[:MAX_ERREURS_DETAIL]:
        url_requete = _url_requete(requete)
        if _est_ressource_tierce(url_requete, url_finale):
            ressources_tierces.append(url_requete)
            continue
        anomalies.append(
            checks.Anomalie(
                checks.ERREUR_HTTP,
                f"requete en echec : {requete}",
                {"url": url},
            )
        )
    for reponse in page.reponses_erreur[:MAX_ERREURS_DETAIL]:
        url_reponse = str(reponse.get("url", ""))
        if _est_ressource_tierce(url_reponse, url_finale):
            ressources_tierces.append(url_reponse)
            continue
        anomalies.append(
            checks.Anomalie(
                checks.ERREUR_HTTP,
                f"ressource HTTP {reponse.get('statut')} : {reponse.get('url')}",
                {"url": url, **reponse},
            )
        )
    for source in cassees[:MAX_ERREURS_DETAIL]:
        anomalies.append(
            checks.Anomalie(
                checks.ELEMENT_ABSENT,
                f"image cassee : {source}",
                {"page": url, "image": source},
            )
        )
    for source in sans_alt[:MAX_ERREURS_DETAIL]:
        anomalies.append(
            checks.Anomalie(
                checks.CONTENU_INATTENDU,
                f"image sans attribut alt : {source}",
                {"page": url, "image": source},
            )
        )
    if duree_ms > config.UI_LATENCY_THRESHOLD_MS:
        anomalies.append(
            checks.Anomalie(
                checks.LENTEUR,
                f"chargement {duree_ms} ms au-dela du seuil "
                f"{config.UI_LATENCY_THRESHOLD_MS} ms",
                {"url": url, "duree_ms": duree_ms},
            )
        )
    if not titre.strip():
        anomalies.append(
            checks.Anomalie(
                checks.CONTENU_INATTENDU,
                "titre de page absent",
                {"url": url},
            )
        )
    morts = _verifier_liens_morts(liens, url, options)
    for mort in morts:
        anomalies.append(
            checks.Anomalie(
                checks.ERREUR_HTTP,
                f"lien mort : {mort['url']} (statut {mort['statut']})",
                {"page": url, **mort},
            )
        )
    capture: str | None = None
    if options.captures_dir is not None:
        chemin = options.captures_dir / f"page-{index:03d}.png"
        try:
            page.capturer(chemin)
            capture = str(chemin)
        except Exception as erreur:  # noqa: BLE001
            anomalies.append(
                checks.Anomalie(
                    checks.CONTENU_INATTENDU,
                    f"capture impossible : {type(erreur).__name__}: {erreur}",
                    {"url": url},
                )
            )
    return PageExploree(
        url=url,
        profondeur=profondeur,
        statut=statut,
        titre=titre,
        duree_ms=duree_ms,
        capture=capture,
        liens=liens,
        formulaires=formulaires,
        redirections=redirections,
        images_sans_alt=sans_alt,
        images_cassees=cassees,
        anomalies=anomalies,
        details={
            "url_finale": url_finale,
            "attendus_personnalises": attendus_personnalises,
            "erreurs_console": page.erreurs_console,
            "requetes_echouees": page.requetes_echouees,
            "reponses_erreur": page.reponses_erreur,
            "ressources_tierces_echouees": sorted(set(ressources_tierces)),
            "erreurs_console_ressources": [
                erreur
                for erreur in page.erreurs_console
                if erreur.startswith("Failed to load resource")
            ],
            "liens_morts": morts,
            "nombre_liens": len(liens),
            "nombre_images": len(images),
        },
    )


def explorer(
    url: str,
    options: OptionsExploration | None = None,
    *,
    session_factory: Callable[[], Any] | None = None,
    robots_factory: Callable[[str], Any] | None = None,
) -> ResultatExploration:
    """Explore un site en largeur, sans jamais soumettre de formulaire."""
    options = options or OptionsExploration()
    depart = _normaliser_url(url)
    preuve = _verifier_propriete(depart)
    robots = (robots_factory or RobotsPolicy)(depart)
    session_factory = session_factory or (
        lambda: SessionExploration(headless=options.headless)
    )
    resultat = ResultatExploration(
        url_depart=depart,
        domaine=_domaine_sans_port(depart),
        preuve=preuve,
        options=options,
        demarre_le=_maintenant_iso(),
    )
    debut = time.perf_counter()
    vus = {depart}
    file: deque[tuple[str, int]] = deque([(depart, 0)])
    try:
        with session_factory() as session:
            while file:
                courant, profondeur = file.popleft()
                if len(resultat.pages) >= options.max_pages:
                    resultat.pages_non_explorees.append(courant)
                    continue
                if not robots.autorise(courant):
                    resultat.pages_refusees_robots.append(courant)
                    if profondeur == 0 and options.attendus:
                        resultat.interruption = (
                            "page de depart refusee par robots.txt ; "
                            "verifications personnalisees non executees"
                        )
                        break
                    continue
                if resultat.pages:
                    time.sleep(options.delai_s)
                try:
                    page = session.nouvelle_page()
                except Exception as erreur:  # noqa: BLE001 - rapport partiel
                    resultat.interruption = _message_erreur(erreur)
                    break
                try:
                    exploree = _analyser_page(
                        page,
                        courant,
                        profondeur,
                        len(resultat.pages) + 1,
                        options,
                    )
                except Exception as erreur:  # noqa: BLE001 - page suivante
                    if _est_telechargement(erreur):
                        resultat.ressources_non_explorees.append(
                            {
                                "url": courant,
                                "raison": "ressource téléchargeable, non explorée",
                            }
                        )
                    else:
                        resultat.erreurs_navigation.append(
                            {"url": courant, "erreur": _message_erreur(erreur)}
                        )
                    continue
                finally:
                    page.fermer()
                resultat.pages.append(exploree)
                if profondeur >= options.profondeur:
                    continue
                for lien in _liens_same_origine(exploree.liens, depart):
                    if lien in vus:
                        continue
                    vus.add(lien)
                    file.append((lien, profondeur + 1))
            if options.attendus and not resultat.pages and not resultat.interruption:
                resultat.interruption = (
                    "page de depart non chargee ; "
                    "verifications personnalisees non executees"
                )
    except Exception as erreur:  # noqa: BLE001 - le rapport partiel reste ecrit
        resultat.interruption = _message_erreur(erreur)
    resultat.duree_ms = int((time.perf_counter() - debut) * 1000)
    return resultat


def _md(valeur: Any) -> str:
    return str(valeur).replace("|", "\\|").replace("\n", " ")


def _lien_relatif(chemin: str | Path, base: Path) -> str:
    try:
        return os.path.relpath(Path(chemin), base.parent).replace("\\", "/")
    except ValueError:
        return str(chemin)


def ecrire_rapport_exploration(
    resultat: ResultatExploration, dossier: Path
) -> dict[str, Any]:
    """Ecrit le rapport JSON, Markdown, HTML et PDF d'une exploration."""
    dossier = Path(dossier)
    chemin_json = dossier / "exploration.json"
    chemin_md = dossier / "exploration.md"
    chemin_html = dossier / "exploration.html"
    chemin_pdf = dossier / "exploration.pdf"
    rapport = resultat.vers_dict()
    rapport["fichiers"] = {
        "json": str(chemin_json),
        "markdown": str(chemin_md),
        "html": str(chemin_html),
        "pdf": str(chemin_pdf),
    }
    dossier.mkdir(parents=True, exist_ok=True)
    chemin_json.write_text(
        json.dumps(rapport, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    chemin_md.write_text(rendre_markdown_exploration(rapport, chemin_md), encoding="utf-8")
    chemin_html.write_text(rendre_html_exploration(rapport, chemin_html), encoding="utf-8")
    try:
        from agent.report import _rendre_pdf_depuis_html

        _rendre_pdf_depuis_html(chemin_html, chemin_pdf)
    except Exception as erreur:  # noqa: BLE001
        rapport["avertissements_rapport"] = [
            f"PDF non genere : {erreur.__class__.__name__}"
        ]
    return rapport


def rendre_markdown_exploration(rapport: dict[str, Any], chemin: Path) -> str:
    resume = rapport.get("resume") or {}
    lignes = [
        f"# Exploration agent-qa - {_md(rapport.get('domaine', '?'))}",
        "",
        f"- URL de depart : {_md(rapport.get('url_depart', '?'))}",
        f"- Genere le : {_md(rapport.get('genere_le', '?'))}",
        f"- Verification de propriete : "
        f"{_md((rapport.get('verification_propriete') or {}).get('methode', '?'))}",
        f"- Duree totale : {resume.get('duree_ms', 0)} ms",
    ]
    if rapport.get("interruption"):
        lignes.append(
            f"- exploration interrompue : {_md(rapport['interruption'])}"
        )
    lignes.extend(
        [
            "",
            "## Resume",
            "",
            "| Indicateur | Valeur |",
            "|---|---:|",
            f"| Pages visitees | {resume.get('pages_visitees', 0)} |",
            f"| Pages refusees par robots.txt | {resume.get('pages_refusees_robots', 0)} |",
            f"| Pages non explorees | {resume.get('pages_non_explorees', 0)} |",
            f"| Ressources non explorees | {resume.get('ressources_non_explorees', 0)} |",
            f"| Erreurs de navigation | {resume.get('erreurs_navigation', 0)} |",
            f"| Anomalies | {resume.get('anomalies', 0)} |",
            "",
            "## Verifications personnalisees",
            "",
        ]
    )
    verifications = [
        attendu
        for page in rapport.get("pages", [])
        for attendu in (page.get("details") or {}).get(
            "attendus_personnalises", []
        )
    ]
    if verifications:
        lignes.extend(
            [
                "| Resultat | Critere | Valeur |",
                "|---|---|---|",
                *[
                    f"| {'conforme' if item.get('conforme') else 'non conforme'} "
                    f"| {_md(item.get('type', ''))} | {_md(item.get('valeur', ''))} |"
                    for item in verifications
                ],
            ]
        )
    else:
        lignes.append("Aucun critere personnalise.")
    lignes.extend(
        [
            "",
            "## Pages",
            "",
            "| # | URL | Profondeur | Statut | Titre | Duree (ms) | Anomalies | Capture |",
            "|---|---|---:|---:|---|---:|---:|---|",
        ]
    )
    for index, page in enumerate(rapport.get("pages", []), start=1):
        capture = page.get("capture")
        lien_capture = (
            f"[capture]({_lien_relatif(capture, chemin)})" if capture else "-"
        )
        lignes.append(
            f"| {index} | {_md(page.get('url', ''))} | {page.get('profondeur', 0)} | "
            f"{page.get('statut', 0)} | {_md(page.get('titre', ''))} | "
            f"{page.get('duree_ms', 0)} | {len(page.get('anomalies', []))} | "
            f"{lien_capture} |"
        )
    lignes.extend(["", "## Anomalies par categorie", ""])
    categories = rapport.get("anomalies_par_categorie") or {}
    if categories:
        lignes.extend(
            ["| Categorie | Nombre |", "|---|---:|"]
            + [f"| {_md(cle)} | {valeur} |" for cle, valeur in categories.items()]
        )
        lignes.extend(["", "## Detail des anomalies", ""])
        for page in rapport.get("pages", []):
            for anomalie in page.get("anomalies", []):
                lignes.append(
                    f"- **{_md(page.get('url', '?'))}** - "
                    f"{_md(anomalie.get('type', '?'))} : "
                    f"{_md(anomalie.get('message', ''))}"
                )
    else:
        lignes.append("Aucune anomalie.")
    lignes.extend(["", "## Formulaires reperes (aucune soumission)", ""])
    formulaires = [
        (page.get("url", "?"), formulaire)
        for page in rapport.get("pages", [])
        for formulaire in page.get("formulaires", [])
    ]
    if formulaires:
        lignes.extend(
            f"- {_md(url)} : action={_md(form.get('action', ''))}, "
            f"methode={_md(form.get('methode', 'get'))}, "
            f"champs={form.get('champs', 0)}"
            for url, form in formulaires
        )
    else:
        lignes.append("Aucun formulaire repere.")
    lignes.extend(["", "## Redirections", ""])
    redirections = [
        redirection
        for page in rapport.get("pages", [])
        for redirection in page.get("redirections", [])
    ]
    if redirections:
        lignes.extend(
            f"- {_md(item.get('depuis', ''))} -> {_md(item.get('vers', ''))}"
            for item in redirections
        )
    else:
        lignes.append("Aucune redirection.")
    tierces = [
        (page.get("url", "?"), url)
        for page in rapport.get("pages", [])
        for url in (page.get("details") or {}).get(
            "ressources_tierces_echouees", []
        )
    ]
    lignes.extend(
        ["", "## Ressources tierces en echec (hors anomalies)", ""]
    )
    lignes.extend(
        [f"- {_md(page)} : {_md(url)}" for page, url in tierces]
        or ["Aucune."]
    )
    for titre, cle in (
        ("Pages refusees par robots.txt", "pages_refusees_robots"),
        ("Pages non explorees", "pages_non_explorees"),
    ):
        lignes.extend(["", f"## {titre}", ""])
        valeurs = rapport.get(cle, [])
        lignes.extend([f"- {_md(valeur)}" for valeur in valeurs] or ["Aucune."])
    lignes.extend(["", "## Ressources non explorees", ""])
    ressources = [
        f"- {_md(item.get('url', '?'))} : {_md(item.get('raison', ''))}"
        for item in rapport.get("ressources_non_explorees", [])
    ]
    lignes.extend(ressources or ["Aucune."])
    lignes.extend(["", "## Erreurs de navigation", ""])
    erreurs = [
        f"- {_md(item.get('url', '?'))} : {_md(item.get('erreur', ''))}"
        for item in rapport.get("erreurs_navigation", [])
    ]
    lignes.extend(erreurs or ["Aucune."])
    return "\n".join(lignes) + "\n"


def _html_texte(valeur: Any) -> str:
    return html.escape(str(valeur), quote=True)


def rendre_html_exploration(rapport: dict[str, Any], chemin: Path) -> str:
    from agent.explications import STYLE as STYLE_EXPLICATIONS
    from agent.explications import section_exploration

    resume = rapport.get("resume") or {}
    lignes_pages = []
    for page in rapport.get("pages", []):
        capture = page.get("capture")
        lien_capture = (
            f'<a href="{_html_texte(_lien_relatif(capture, chemin))}">capture</a>'
            if capture
            else "-"
        )
        lignes_pages.append(
            "<tr>"
            f"<td>{_html_texte(page.get('url', ''))}</td>"
            f"<td>{_html_texte(page.get('statut', 0))}</td>"
            f"<td>{_html_texte(page.get('titre', ''))}</td>"
            f"<td>{_html_texte(page.get('duree_ms', 0))}</td>"
            f"<td>{len(page.get('anomalies', []))}</td>"
            f"<td>{lien_capture}</td>"
            "</tr>"
        )
    lignes_categories = "".join(
        f"<tr><td>{_html_texte(cle)}</td><td>{valeur}</td></tr>"
        for cle, valeur in (rapport.get("anomalies_par_categorie") or {}).items()
    )
    lignes_attendus = "".join(
        "<tr>"
        f"<td>{'conforme' if item.get('conforme') else 'non conforme'}</td>"
        f"<td>{_html_texte(item.get('type', ''))}</td>"
        f"<td>{_html_texte(item.get('valeur', ''))}</td>"
        "</tr>"
        for page in rapport.get("pages", [])
        for item in (page.get("details") or {}).get(
            "attendus_personnalises", []
        )
    )
    details = "".join(
        f"<h3>{_html_texte(page.get('url', '?'))}</h3><ul>"
        + "".join(
            f"<li>{_html_texte(anomalie.get('type', '?'))} : "
            f"{_html_texte(anomalie.get('message', ''))}</li>"
            for anomalie in page.get("anomalies", [])
        )
        + "</ul>"
        for page in rapport.get("pages", [])
        if page.get("anomalies")
    )
    lignes_formulaires = "".join(
        "<tr>"
        f"<td>{_html_texte(page.get('url', '?'))}</td>"
        f"<td>{_html_texte(formulaire.get('action', ''))}</td>"
        f"<td>{_html_texte(formulaire.get('methode', 'get'))}</td>"
        f"<td>{_html_texte(formulaire.get('champs', 0))}</td>"
        "</tr>"
        for page in rapport.get("pages", [])
        for formulaire in page.get("formulaires", [])
    )
    lignes_redirections = "".join(
        "<tr>"
        f"<td>{_html_texte(redirection.get('depuis', ''))}</td>"
        f"<td>{_html_texte(redirection.get('vers', ''))}</td>"
        "</tr>"
        for page in rapport.get("pages", [])
        for redirection in page.get("redirections", [])
    )
    lignes_tierces = "".join(
        "<tr>"
        f"<td>{_html_texte(page.get('url', '?'))}</td>"
        f"<td>{_html_texte(url)}</td>"
        "</tr>"
        for page in rapport.get("pages", [])
        for url in (page.get("details") or {}).get(
            "ressources_tierces_echouees", []
        )
    )
    refusees = "".join(
        f"<li>{_html_texte(url)}</li>"
        for url in rapport.get("pages_refusees_robots", [])
    ) or "<li>Aucune.</li>"
    non_explorees = "".join(
        f"<li>{_html_texte(url)}</li>"
        for url in rapport.get("pages_non_explorees", [])
    ) or "<li>Aucune.</li>"
    ressources_non_explorees = "".join(
        f"<li>{_html_texte(item.get('url', '?'))} : "
        f"{_html_texte(item.get('raison', ''))}</li>"
        for item in rapport.get("ressources_non_explorees", [])
    ) or "<li>Aucune.</li>"
    erreurs_navigation = "".join(
        f"<li>{_html_texte(item.get('url', '?'))} : "
        f"{_html_texte(item.get('erreur', ''))}</li>"
        for item in rapport.get("erreurs_navigation", [])
    ) or "<li>Aucune.</li>"
    interruption = (
        f"<p><strong>exploration interrompue : "
        f"{_html_texte(rapport['interruption'])}</strong></p>"
        if rapport.get("interruption")
        else ""
    )
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Exploration agent-qa - {_html_texte(rapport.get('domaine', '?'))}</title>
<style>
body {{ font-family: system-ui, sans-serif; margin: 2rem; color: #1f2937; }}
h1, h2, h3 {{ color: #111827; }}
table {{ border-collapse: collapse; width: 100%; margin: 1rem 0; }}
th, td {{ border: 1px solid #d1d5db; padding: .45rem .6rem; text-align: left; }}
th {{ background: #f3f4f6; }}
{STYLE_EXPLICATIONS}
</style>
</head>
<body>
<h1>Exploration agent-qa - {_html_texte(rapport.get('domaine', '?'))}</h1>
<p>URL de depart : {_html_texte(rapport.get('url_depart', '?'))}<br>
Verification de propriete :
{_html_texte((rapport.get('verification_propriete') or {}).get('methode', '?'))}<br>
Duree totale : {resume.get('duree_ms', 0)} ms</p>
{interruption}
{section_exploration(rapport, chemin)}
<h2>Resume</h2>
<ul>
<li>Pages visitees : {resume.get('pages_visitees', 0)}</li>
<li>Pages refusees par robots.txt : {resume.get('pages_refusees_robots', 0)}</li>
<li>Pages non explorees : {resume.get('pages_non_explorees', 0)}</li>
<li>Ressources non explorees : {resume.get('ressources_non_explorees', 0)}</li>
<li>Erreurs de navigation : {resume.get('erreurs_navigation', 0)}</li>
<li>Anomalies : {resume.get('anomalies', 0)}</li>
</ul>
<h2>Verifications personnalisees</h2>
<table><thead><tr><th>Resultat</th><th>Critere</th><th>Valeur</th></tr></thead>
<tbody>{lignes_attendus or '<tr><td colspan="3">Aucun critere personnalise.</td></tr>'}</tbody>
</table>
<h2>Pages</h2>
<table><thead><tr><th>URL</th><th>Statut</th><th>Titre</th><th>Duree (ms)</th>
<th>Anomalies</th><th>Capture</th></tr></thead>
<tbody>{''.join(lignes_pages)}</tbody></table>
<h2>Anomalies par categorie</h2>
<table><thead><tr><th>Categorie</th><th>Nombre</th></tr></thead>
<tbody>{lignes_categories or '<tr><td colspan="2">Aucune anomalie.</td></tr>'}</tbody>
</table>
{details or '<p>Aucune anomalie.</p>'}
<h2>Formulaires reperes (aucune soumission)</h2>
<table><thead><tr><th>Page</th><th>Action</th><th>Methode</th><th>Champs</th></tr></thead>
<tbody>{lignes_formulaires or '<tr><td colspan="4">Aucun formulaire.</td></tr>'}</tbody>
</table>
<h2>Redirections</h2>
<table><thead><tr><th>Depuis</th><th>Vers</th></tr></thead>
<tbody>{lignes_redirections or '<tr><td colspan="2">Aucune redirection.</td></tr>'}</tbody>
</table>
<h2>Ressources tierces en echec (hors anomalies)</h2>
<table><thead><tr><th>Page</th><th>Ressource</th></tr></thead>
<tbody>{lignes_tierces or '<tr><td colspan="2">Aucune.</td></tr>'}</tbody>
</table>
<h2>Pages refusees par robots.txt</h2><ul>{refusees}</ul>
<h2>Pages non explorees</h2><ul>{non_explorees}</ul>
<h2>Ressources non explorees</h2><ul>{ressources_non_explorees}</ul>
<h2>Erreurs de navigation</h2><ul>{erreurs_navigation}</ul>
</body>
</html>
"""
