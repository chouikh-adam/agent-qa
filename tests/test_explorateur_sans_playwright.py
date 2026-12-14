"""Tests unitaires de l'explorateur avec des faux navigateurs."""
from __future__ import annotations

import json
import urllib.error
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from agent import checks, explorateur


class FauxPage:
    def __init__(self, statut: int = 200, url_finale: str | None = None) -> None:
        self.statut = statut
        self.url = url_finale or "https://exemple.test/"
        self.gestions: dict[str, Any] = {}
        self.captures: list[tuple[str, bool]] = []
        self.ferme = False

    def on(self, evenement: str, gestionnaire: Any) -> None:
        self.gestions[evenement] = gestionnaire

    def goto(self, url: str, wait_until: str, timeout: int) -> Any:
        assert wait_until == "domcontentloaded"
        assert timeout > 0
        self.url = self.url or url
        return SimpleNamespace(status=self.statut)

    def wait_for_load_state(self, state: str, timeout: int) -> None:
        assert state == "load"

    def title(self) -> str:
        return "Titre de test"

    def eval_on_selector_all(self, selecteur: str, script: str) -> list[Any]:
        assert script
        if selecteur == "a[href]":
            return ["/a", "/b"]
        if selecteur == "img":
            return [
                {"src": "https://exemple.test/ok.png", "alt": "ok", "largeur": 10},
                {"src": "https://exemple.test/cassee.png", "alt": None, "largeur": 0},
            ]
        if selecteur == "form":
            return [{"action": "/envoyer", "methode": "post", "champs": 2}]
        return []

    def screenshot(self, path: str, full_page: bool) -> None:
        self.captures.append((path, full_page))
        Path(path).write_bytes(b"png")

    def close(self) -> None:
        self.ferme = True


class FausseSession:
    def __init__(self, page: FauxPage) -> None:
        self.page = page
        self.entree = False
        self.sortie = False

    def __enter__(self) -> FausseSession:
        self.entree = True
        return self

    def __exit__(self, *_: object) -> None:
        self.sortie = True

    def nouvelle_page(self) -> Any:
        return SimpleNamespace(fermer=lambda: setattr(self.page, "ferme", True))


def test_options_validees_et_invalides() -> None:
    options = explorateur.OptionsExploration()
    assert options.profondeur == 2
    assert options.max_pages == 20
    with pytest.raises(ValueError, match="profondeur"):
        explorateur.OptionsExploration(profondeur=-1)
    with pytest.raises(ValueError, match="max_pages"):
        explorateur.OptionsExploration(max_pages=0)
    with pytest.raises(ValueError, match="timeout_ms"):
        explorateur.OptionsExploration(timeout_ms=0)
    with pytest.raises(ValueError, match="delai"):
        explorateur.OptionsExploration(delai_s=-0.1)


def test_normalisation_et_liste_blanche() -> None:
    assert explorateur.normaliser_domaine("https://Exemple.Test:8443/x") == "exemple.test"
    assert explorateur.normaliser_domaine("exemple.test") == "exemple.test"
    assert explorateur.est_domaine_autorise("the-internet.herokuapp.com")
    assert explorateur.est_domaine_autorise("www.saucedemo.com")
    assert explorateur.est_domaine_autorise("127.0.0.1")
    assert not explorateur.est_domaine_autorise("exemple.test")
    with pytest.raises(ValueError, match="vide"):
        explorateur.normaliser_domaine("  ")
    with pytest.raises(ValueError, match="invalide"):
        explorateur.normaliser_domaine("exemple.test/chemin")


def test_jeton_stable_hors_depot(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    chemin = tmp_path / "jetons.json"
    monkeypatch.setenv("AGENT_QA_JETONS_FILE", str(chemin))
    premier = explorateur.jeton_pour_domaine("https://exemple.test:8443/x")
    second = explorateur.jeton_pour_domaine("exemple.test")
    assert premier == second
    assert len(premier) >= 20
    data = json.loads(chemin.read_text(encoding="utf-8"))
    assert data == {"exemple.test": premier}


def test_parseur_meta_trouve_le_jeton() -> None:
    contenu = (
        '<meta name="other" content="x">'
        '<META NAME="agent-qa-verification" CONTENT=" jeton-123 ">'
    )
    assert explorateur._meta_jeton(contenu) == "jeton-123"
    assert explorateur._meta_jeton("<html></html>") is None


def test_verification_propriete_liste_blanche_et_fichier(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    preuve = explorateur._verifier_propriete("https://the-internet.herokuapp.com/")
    assert preuve.methode == "liste_blanche"

    monkeypatch.setenv("AGENT_QA_JETONS_FILE", str(tmp_path / "jetons.json"))
    jeton = explorateur.jeton_pour_domaine("exemple.test")

    def faux_telechargement(url: str, timeout_s: float = 10.0) -> str:
        if url.endswith("/.well-known/agent-qa.txt"):
            return jeton + "\n"
        raise AssertionError(f"URL inattendue : {url}")

    monkeypatch.setattr(explorateur, "_telecharger_texte", faux_telechargement)
    preuve = explorateur._verifier_propriete("https://exemple.test/")
    assert preuve.methode == "fichier_well_known"

    def sans_well_known(url: str, timeout_s: float = 10.0) -> str:
        if url.endswith("/.well-known/agent-qa.txt"):
            raise urllib.error.HTTPError(url, 404, "absent", {}, None)
        return f'<meta name="agent-qa-verification" content="{jeton}">'

    monkeypatch.setattr(explorateur, "_telecharger_texte", sans_well_known)
    preuve = explorateur._verifier_propriete("https://exemple.test/")
    assert preuve.methode == "meta_accueil"

    monkeypatch.setattr(explorateur, "_telecharger_texte", lambda *a, **k: "faux")
    with pytest.raises(explorateur.ProprieteNonVerifiee, match="well-known"):
        explorateur._verifier_propriete("https://exemple.test/")


def test_liens_meme_origine_et_deduplication() -> None:
    liens = [
        "/a",
        "/a",
        "https://exemple.test/b",
        "https://autre.test/c",
        "mailto:test@exemple.test",
        "",
    ]
    assert explorateur._liens_same_origine(liens, "https://exemple.test/") == [
        "https://exemple.test/a",
        "https://exemple.test/b",
    ]
    assert explorateur._liens_same_origine([], "https://exemple.test/") == []


def test_anomalies_images() -> None:
    sans_alt, cassees = explorateur._anomalies_images(
        [
            {"src": "ok.png", "alt": "ok", "largeur": 10},
            {"src": "sans-alt.png", "alt": None, "largeur": 10},
            {"src": "cassee.png", "alt": "x", "largeur": 0},
            {"src": "", "alt": "", "largeur": 0},
        ]
    )
    assert sans_alt == ["sans-alt.png"]
    assert cassees == ["cassee.png"]


def test_verification_attendus_personnalises() -> None:
    attendus = (
        explorateur.AttenduPersonnalise("titre_contient", "accueil"),
        explorateur.AttenduPersonnalise("texte_contient", "Bienvenue"),
        explorateur.AttenduPersonnalise("url_contient", "/home"),
        explorateur.AttenduPersonnalise("texte_contient", "Au revoir"),
    )
    anomalies, resultats = explorateur._verifier_attendus_personnalises(
        attendus,
        "Accueil",
        "Bienvenue sur le site",
        "https://exemple.test/home",
    )
    assert [item["conforme"] for item in resultats] == [True, True, True, False]
    assert len(anomalies) == 1
    assert anomalies[0].details == {
        "type": "texte_contient",
        "attendu": "Au revoir",
    }


def test_robots_policy_autorise_et_refuse(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        explorateur,
        "_telecharger_texte",
        lambda *a, **k: "User-agent: *\nDisallow: /prive\nAllow: /\n",
    )
    robots = explorateur.RobotsPolicy("https://exemple.test/")
    assert robots.disponible is True
    assert robots.autorise("https://exemple.test/") is True
    assert robots.autorise("https://exemple.test/prive") is False

    def indisponible(*_: object, **__: object) -> str:
        raise OSError("robots absent")

    monkeypatch.setattr(explorateur, "_telecharger_texte", indisponible)
    robots = explorateur.RobotsPolicy("https://exemple.test/")
    assert robots.disponible is False
    assert robots.erreur
    assert robots.autorise("https://exemple.test/prive") is True


def test_verification_liens_morts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def faux_head(url: str, timeout_s: float = 10.0) -> int:
        assert timeout_s >= 1
        return 404 if url.endswith("/mort") else 200

    monkeypatch.setattr(explorateur, "_head", faux_head)
    morts = explorateur._verifier_liens_morts(
        ["/ok", "/mort", "https://autre.test/x"],
        "https://exemple.test/",
        explorateur.OptionsExploration(max_liens_par_page=5, delai_liens_s=0),
    )
    assert morts == [{"url": "https://exemple.test/mort", "statut": 404}]


def test_page_exploration_collecte_evenements() -> None:
    page = FauxPage()
    exploration = explorateur.PageExploration(page)
    assert set(page.gestions) == {"console", "pageerror", "requestfailed", "response"}

    page.gestions["console"](SimpleNamespace(type="error", text="erreur console"))
    page.gestions["console"](SimpleNamespace(type="log", text="ignore"))
    page.gestions["pageerror"](RuntimeError("panne js"))
    page.gestions["requestfailed"](
        SimpleNamespace(url="https://exemple.test/api", failure="net::ERR")
    )
    page.gestions["response"](SimpleNamespace(status=500, url="https://exemple.test/500"))
    page.gestions["response"](SimpleNamespace(status=200, url="https://exemple.test/ok"))

    assert exploration.erreurs_console == ["erreur console", "panne js"]
    assert "https://exemple.test/api" in exploration.requetes_echouees[0]
    assert exploration.reponses_erreur == [
        {"url": "https://exemple.test/500", "statut": 500}
    ]
    statut, url = exploration.charger("https://exemple.test/", 1000)
    assert statut == 200
    assert url == "https://exemple.test/"
    assert exploration.titre() == "Titre de test"
    assert exploration.liens() == ["/a", "/b"]
    assert len(exploration.images()) == 2
    assert exploration.formulaires()[0]["action"] == "/envoyer"

    capture = Path("capture.png")
    exploration.capturer(capture)
    assert capture.is_file()
    capture.unlink()
    exploration.fermer()
    assert page.ferme is True


def test_analyse_page_classe_les_anomalies(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    page = FauxPage(statut=500, url_finale="https://exemple.test/final")
    exploration = explorateur.PageExploration(page)
    page.gestions["console"](SimpleNamespace(type="error", text="erreur console"))
    page.gestions["console"](
        SimpleNamespace(type="error", text="Failed to load resource: net::ERR")
    )
    page.gestions["requestfailed"](
        SimpleNamespace(
            url="https://tiers.test/analytics", failure="net::ERR_NAME_NOT_RESOLVED"
        )
    )
    page.gestions["response"](
        SimpleNamespace(status=404, url="https://tiers.test/image.png")
    )
    page.gestions["response"](
        SimpleNamespace(status=404, url="https://exemple.test/absente.png")
    )
    monkeypatch.setattr(
        explorateur,
        "_verifier_liens_morts",
        lambda *a, **k: [{"url": "https://exemple.test/mort", "statut": 404}],
    )
    options = explorateur.OptionsExploration(captures_dir=tmp_path)
    resultat = explorateur._analyser_page(
        exploration, "https://exemple.test/", 0, 1, options
    )
    types = {anomalie.type for anomalie in resultat.anomalies}
    assert checks.ERREUR_HTTP in types
    assert checks.PAGE_CASSEE in types
    assert checks.ELEMENT_ABSENT in types
    assert checks.CONTENU_INATTENDU in types
    assert resultat.redirections == [
        {
            "depuis": "https://exemple.test/",
            "vers": "https://exemple.test/final",
        }
    ]
    assert resultat.capture is not None
    assert Path(resultat.capture).is_file()
    assert resultat.formulaires[0]["methode"] == "post"
    assert resultat.images_sans_alt == ["https://exemple.test/cassee.png"]
    assert resultat.images_cassees == ["https://exemple.test/cassee.png"]
    assert resultat.details["ressources_tierces_echouees"] == [
        "https://tiers.test/analytics",
        "https://tiers.test/image.png",
    ]
    assert resultat.details["erreurs_console_ressources"] == [
        "Failed to load resource: net::ERR"
    ]
    assert not any(
        "tiers.test" in anomalie.message for anomalie in resultat.anomalies
    )


def test_exploration_bfs_respecte_les_limites(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        explorateur,
        "_verifier_propriete",
        lambda url: explorateur.PreuvePropriete("exemple.test", "liste_blanche"),
    )
    graphe = {
        "https://exemple.test/": ["https://exemple.test/a", "https://exemple.test/b"],
        "https://exemple.test/a": ["https://exemple.test/c"],
    }

    def fausse_analyse(
        page: Any,
        url: str,
        profondeur: int,
        index: int,
        options: explorateur.OptionsExploration,
    ) -> explorateur.PageExploree:
        assert index == profondeur + 1
        return explorateur.PageExploree(
            url=url,
            profondeur=profondeur,
            statut=200,
            titre="Titre",
            duree_ms=1,
            liens=graphe.get(url, []),
        )

    monkeypatch.setattr(explorateur, "_analyser_page", fausse_analyse)
    session = FausseSession(FauxPage())
    resultat = explorateur.explorer(
        "https://exemple.test/",
        explorateur.OptionsExploration(
            profondeur=2,
            max_pages=2,
            delai_s=0,
            captures_dir=tmp_path,
        ),
        session_factory=lambda: session,
        robots_factory=lambda depart: SimpleNamespace(autorise=lambda url: True),
    )
    assert [page.url for page in resultat.pages] == [
        "https://exemple.test/",
        "https://exemple.test/a",
    ]
    assert resultat.pages_non_explorees == [
        "https://exemple.test/b",
        "https://exemple.test/c",
    ]
    assert session.entree is True
    assert session.sortie is True
    assert resultat.duree_ms >= 0


def test_exploration_respecte_robots(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        explorateur,
        "_verifier_propriete",
        lambda url: explorateur.PreuvePropriete("exemple.test", "liste_blanche"),
    )

    def fausse_analyse(
        page: Any,
        url: str,
        profondeur: int,
        index: int,
        options: explorateur.OptionsExploration,
    ) -> explorateur.PageExploree:
        return explorateur.PageExploree(
            url=url,
            profondeur=profondeur,
            statut=200,
            titre="Titre",
            duree_ms=1,
            liens=["https://exemple.test/prive"],
        )

    monkeypatch.setattr(explorateur, "_analyser_page", fausse_analyse)
    resultat = explorateur.explorer(
        "https://exemple.test/",
        explorateur.OptionsExploration(profondeur=1, delai_s=0),
        session_factory=lambda: FausseSession(FauxPage()),
        robots_factory=lambda depart: SimpleNamespace(
            autorise=lambda url: not url.endswith("/prive")
        ),
    )
    assert len(resultat.pages) == 1
    assert resultat.pages_refusees_robots == ["https://exemple.test/prive"]


def test_criteres_personnalises_non_executes_si_robots_refuse_la_page(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        explorateur,
        "_verifier_propriete",
        lambda url: explorateur.PreuvePropriete("exemple.test", "liste_blanche"),
    )
    resultat = explorateur.explorer(
        "https://exemple.test/",
        explorateur.OptionsExploration(
            attendus=(
                explorateur.AttenduPersonnalise("titre_contient", "Accueil"),
            )
        ),
        session_factory=lambda: FausseSession(FauxPage()),
        robots_factory=lambda depart: SimpleNamespace(autorise=lambda url: False),
    )
    assert resultat.pages == []
    assert resultat.pages_refusees_robots == ["https://exemple.test/"]
    assert "robots.txt" in str(resultat.interruption)


def test_exploration_continue_apres_erreur_navigation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        explorateur,
        "_verifier_propriete",
        lambda url: explorateur.PreuvePropriete("exemple.test", "liste_blanche"),
    )
    graphe = {
        "https://exemple.test/": [
            "https://exemple.test/panne",
            "https://exemple.test/ok",
        ]
    }

    def fausse_analyse(
        page: Any,
        url: str,
        profondeur: int,
        index: int,
        options: explorateur.OptionsExploration,
    ) -> explorateur.PageExploree:
        if url.endswith("/panne"):
            raise RuntimeError("panne navigation")
        return explorateur.PageExploree(
            url=url,
            profondeur=profondeur,
            statut=200,
            titre="Titre",
            duree_ms=1,
            liens=graphe.get(url, []),
        )

    monkeypatch.setattr(explorateur, "_analyser_page", fausse_analyse)
    resultat = explorateur.explorer(
        "https://exemple.test/",
        explorateur.OptionsExploration(profondeur=1, max_pages=5, delai_s=0),
        session_factory=lambda: FausseSession(FauxPage()),
        robots_factory=lambda depart: SimpleNamespace(autorise=lambda url: True),
    )
    assert [page.url for page in resultat.pages] == [
        "https://exemple.test/",
        "https://exemple.test/ok",
    ]
    assert resultat.erreurs_navigation == [
        {
            "url": "https://exemple.test/panne",
            "erreur": "RuntimeError: panne navigation",
        }
    ]
    assert resultat.interruption is None


def test_rapport_partiel_contient_interruption(tmp_path: Path) -> None:
    resultat = explorateur.ResultatExploration(
        url_depart="https://exemple.test/",
        domaine="exemple.test",
        preuve=explorateur.PreuvePropriete("exemple.test", "liste_blanche"),
        options=explorateur.OptionsExploration(),
        demarre_le="2026-11-08T12:00:00+00:00",
        duree_ms=50,
        interruption="RuntimeError: navigateur indisponible",
        ressources_non_explorees=[
            {
                "url": "https://exemple.test/fichier",
                "raison": "ressource téléchargeable, non explorée",
            }
        ],
        erreurs_navigation=[
            {
                "url": "https://exemple.test/panne",
                "erreur": "RuntimeError: panne navigation",
            }
        ],
    )
    rapport = explorateur.ecrire_rapport_exploration(resultat, tmp_path)
    assert rapport["interruption"] == "RuntimeError: navigateur indisponible"
    assert rapport["ressources_non_explorees"][0]["url"].endswith("/fichier")
    assert rapport["erreurs_navigation"][0]["url"].endswith("/panne")
    markdown = (tmp_path / "exploration.md").read_text(encoding="utf-8")
    assert "exploration interrompue : RuntimeError: navigateur indisponible" in markdown
    assert "ressource téléchargeable, non explorée" in markdown
    html = (tmp_path / "exploration.html").read_text(encoding="utf-8")
    assert "exploration interrompue : RuntimeError: navigateur indisponible" in html
    assert "ressource téléchargeable, non explorée" in html


def test_rapports_exposent_les_verifications_personnalisees() -> None:
    rapport = {
        "resume": {},
        "pages": [
            {
                "url": "https://exemple.test/",
                "details": {
                    "attendus_personnalises": [
                        {
                            "type": "titre_contient",
                            "valeur": "Accueil",
                            "conforme": True,
                        }
                    ]
                },
                "anomalies": [],
                "formulaires": [],
                "redirections": [],
            }
        ],
        "anomalies_par_categorie": {},
    }
    markdown = explorateur.rendre_markdown_exploration(rapport, Path("rapport.md"))
    html = explorateur.rendre_html_exploration(rapport, Path("rapport.html"))
    assert "| conforme | titre_contient | Accueil |" in markdown
    assert "<td>conforme</td><td>titre_contient</td><td>Accueil</td>" in html


def test_rapport_ecrit_les_trois_formats(tmp_path: Path) -> None:
    capture = tmp_path / "captures" / "page-001.png"
    capture.parent.mkdir()
    capture.write_bytes(b"png")
    page = explorateur.PageExploree(
        url="https://exemple.test/",
        profondeur=0,
        statut=200,
        titre="Accueil",
        duree_ms=12,
        capture=str(capture),
        liens=["https://exemple.test/a"],
        formulaires=[{"action": "/envoyer", "methode": "post", "champs": 2}],
        redirections=[{"depuis": "http://exemple.test/", "vers": "https://exemple.test/"}],
        images_sans_alt=["logo.png"],
        details={"ressources_tierces_echouees": ["https://tiers.test/x.js"]},
        anomalies=[
            checks.Anomalie(checks.CONTENU_INATTENDU, "titre absent", {"url": "x"})
        ],
    )
    resultat = explorateur.ResultatExploration(
        url_depart="https://exemple.test/",
        domaine="exemple.test",
        preuve=explorateur.PreuvePropriete("exemple.test", "liste_blanche"),
        options=explorateur.OptionsExploration(),
        demarre_le="2026-11-08T12:00:00+00:00",
        duree_ms=50,
        pages=[page],
        pages_refusees_robots=["https://exemple.test/prive"],
        pages_non_explorees=["https://exemple.test/b"],
    )
    rapport = explorateur.ecrire_rapport_exploration(resultat, tmp_path)
    assert (tmp_path / "exploration.json").is_file()
    assert (tmp_path / "exploration.md").is_file()
    assert (tmp_path / "exploration.html").is_file()
    assert rapport["resume"]["pages_visitees"] == 1
    assert rapport["anomalies_par_categorie"] == {checks.CONTENU_INATTENDU: 1}
    assert rapport["verification_propriete"]["methode"] == "liste_blanche"
    markdown = (tmp_path / "exploration.md").read_text(encoding="utf-8")
    assert "Accueil" in markdown
    assert "aucune soumission" in markdown
    assert "https://exemple.test/prive" in markdown
    assert "https://tiers.test/x.js" in markdown
    html = (tmp_path / "exploration.html").read_text(encoding="utf-8")
    assert "Exploration agent-qa" in html
    assert "https://tiers.test/x.js" in html
    assert "logo.png" not in html
