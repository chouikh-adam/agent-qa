"""Tests unitaires du runner sans session Playwright reelle."""
from __future__ import annotations

import io
import json
import urllib.error
from pathlib import Path
from typing import Any

import pytest

from agent import checks, runner, selecteurs
from agent.selecteurs import SelecteurResolu
from agent.targets import Authentification, ChampAuthentification, Cible

AUTHENTIFICATION = Authentification(
    url="/login",
    identifiant=ChampAuthentification("QA_USER", ("id=user",)),
    mot_de_passe=ChampAuthentification("QA_PASSWORD", ("id=password",)),
    valider=("id=submit",),
)


class FakeElement:
    def __init__(self, texte: str, echec: bool = False) -> None:
        self.texte = texte
        self.echec = echec

    def inner_text(self, timeout: int) -> str:
        if self.echec:
            raise ValueError("texte non numerique")
        return self.texte


class FakeLocator:
    def __init__(
        self,
        nombre: int = 1,
        elements: list[FakeElement] | None = None,
        texte: str = "2",
    ) -> None:
        self.nombre = nombre
        self.elements = elements or []
        self.texte = texte
        self.remplissages: list[str] = []
        self.clics = 0
        self.choix: list[str] = []
        self.fichiers: list[str] = []

    @property
    def first(self) -> FakeLocator:
        return self

    def wait_for(self, state: str, timeout: int) -> None:
        return None

    def fill(self, valeur: str, timeout: int) -> None:
        self.remplissages.append(valeur)

    def click(self, timeout: int) -> None:
        self.clics += 1

    def select_option(self, valeur: str, timeout: int) -> None:
        self.choix.append(valeur)

    def set_input_files(self, chemin: str, timeout: int) -> None:
        self.fichiers.append(chemin)

    def count(self) -> int:
        return self.nombre

    def all(self) -> list[FakeElement]:
        return self.elements

    def inner_text(self, timeout: int) -> str:
        return self.texte


class FakePage:
    def __init__(self, erreur_texte: Exception | None = None) -> None:
        self.erreur_texte = erreur_texte
        self.textes: list[tuple[str, bool]] = []
        self.urls_attendues: list[str] = []
        self.chargements: list[str] = []

    def get_by_text(self, texte: str, exact: bool = False) -> FakeLocator:
        self.textes.append((texte, exact))
        if self.erreur_texte is not None:
            raise self.erreur_texte
        return FakeLocator()

    def wait_for_url(self, motif: Any, timeout: int) -> None:
        self.urls_attendues.append(str(getattr(motif, "pattern", motif)))

    def wait_for_load_state(self, etat: str, timeout: int) -> None:
        self.chargements.append(etat)


class FakeNavigateur:
    def __init__(
        self,
        *,
        page: FakePage | None = None,
        url: str = "http://demo.test/inventory",
        texte: str = "Avis positif 78%",
        contenu: str = "Avis positif 78%",
        capture_erreur: bool = False,
        contenu_erreur: bool = False,
        url_erreur: bool = False,
        **options: Any,
    ) -> None:
        self.page = page or FakePage()
        self.options = options
        self.url_valeur = url
        self.texte_valeur = texte
        self.contenu_valeur = contenu
        self.capture_erreur = capture_erreur
        self.contenu_erreur = contenu_erreur
        self.url_erreur = url_erreur
        self.ouvertures: list[tuple[str, int]] = []
        self.captures: list[Path] = []
        self.sessions: list[Path] = []

    def __enter__(self) -> FakeNavigateur:
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        return None

    def ouvrir(self, url: str, timeout: int) -> None:
        self.ouvertures.append((url, timeout))

    def url(self) -> str:
        if self.url_erreur:
            raise RuntimeError("navigateur ferme")
        return self.url_valeur

    def texte(self) -> str:
        return self.texte_valeur

    def contenu(self) -> str:
        if self.contenu_erreur:
            raise RuntimeError("contenu indisponible")
        return self.contenu_valeur

    def capture(self, chemin: Path) -> None:
        if self.capture_erreur:
            raise RuntimeError("capture impossible")
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_bytes(b"png")
        self.captures.append(chemin)

    def sauvegarder_session(self, chemin: Path) -> None:
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_text("{}", encoding="utf-8")
        self.sessions.append(chemin)


class FakeResponse:
    def __init__(self, corps: str, statut: int = 200) -> None:
        self.corps = corps.encode("utf-8")
        self.status = statut

    def __enter__(self) -> FakeResponse:
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        return None

    def read(self) -> bytes:
        return self.corps


def _cible(
    tmp_path: Path,
    *,
    selecteurs_cible: dict[str, tuple[str, ...]] | None = None,
    authentification: Authentification | None = None,
) -> Cible:
    return Cible(
        nom="cible-unitaire",
        description="Cible des tests unitaires",
        base_url="http://demo.test",
        api_url="http://demo.test/api",
        ui_url="http://demo.test/ui",
        ignore_https_errors=False,
        dossier_cible=tmp_path,
        seuils={
            "api_ms": 60000,
            "ui_ms": 60000,
            "navigation_ms": 10000,
            "action_ms": 5000,
            "lot_ms": 60000,
        },
        authentification=authentification,
        selecteurs=selecteurs_cible or {},
        scenarios_dir=tmp_path,
        chemin=tmp_path / "cible.json",
    )


def _scenario_ui(
    etapes: list[dict[str, Any]],
    attendus: list[dict[str, Any]],
    *,
    identifiant: str = "U1",
    max_duration_ms: int = 60000,
) -> dict[str, Any]:
    return {
        "id": identifiant,
        "nom": "Scenario UI unitaire",
        "type": "ui",
        "max_duration_ms": max_duration_ms,
        "etapes": etapes,
        "attendus": attendus,
    }


def _resolu(
    candidat: str = "css=.ok",
    rang: int = 0,
    avertissement: dict[str, str] | None = None,
    locator: FakeLocator | None = None,
) -> SelecteurResolu:
    return SelecteurResolu(
        locator=locator or FakeLocator(),
        candidat=candidat,
        rang=rang,
        avertissement=avertissement,
    )


def _monter_selecteurs(
    monkeypatch: pytest.MonkeyPatch,
    *,
    resoudre: Any | None = None,
    nombre: Any | None = None,
    texte: Any | None = None,
) -> None:
    monkeypatch.setattr(runner.selecteurs, "resoudre", resoudre or (lambda *args, **kwargs: _resolu()))
    monkeypatch.setattr(runner.selecteurs, "remplir", lambda *args, **kwargs: _resolu())
    monkeypatch.setattr(runner.selecteurs, "cliquer", lambda *args, **kwargs: _resolu())
    monkeypatch.setattr(runner.selecteurs, "choisir", lambda *args, **kwargs: _resolu())
    monkeypatch.setattr(runner.selecteurs, "televerser", lambda *args, **kwargs: _resolu())
    monkeypatch.setattr(runner.selecteurs, "nombre", nombre or (lambda *args, **kwargs: _resolu()))
    monkeypatch.setattr(
        runner.selecteurs,
        "texte",
        texte or (lambda *args, **kwargs: ("Valider", _resolu())),
    )


def test_executer_ui_couvre_actions_attendus_et_capture(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fichier = tmp_path / "avis.txt"
    fichier.write_text("bon", encoding="utf-8")
    navigateur = FakeNavigateur()
    monkeypatch.setattr(runner, "Navigateur", lambda **kwargs: navigateur)
    avertissement = {
        "type": "interface_modifiee",
        "message": "repli utilise",
        "selecteur_utilise": "css=.alerte",
        "selecteur_principal": "css=.absent",
        "rang": "2",
    }

    def resoudre(
        page: Any, candidats: tuple[str, ...], timeout: int, etat: str = "visible"
    ) -> SelecteurResolu:
        if candidats[0] == "css=.absent":
            return _resolu(candidats[1], 1, avertissement)
        return _resolu(candidats[0])

    elements = [FakeElement("1.5"), FakeElement("2.5"), FakeElement("x", echec=True)]
    _monter_selecteurs(
        monkeypatch,
        resoudre=resoudre,
        nombre=lambda *args, **kwargs: _resolu(locator=FakeLocator(2, elements)),
    )
    cible = _cible(
        tmp_path,
        selecteurs_cible={
            "champ": ("css=#champ",),
            "bouton": ("css=#bouton",),
            "alerte": ("css=.absent", "css=.alerte"),
            "prix": ("css=.prix",),
        },
    )
    scenario = _scenario_ui(
        [
            {"action": "goto", "url": "{base_url}/demo"},
            {"action": "goto", "url": "/relatif"},
            {
                "action": "remplir",
                "selecteur": ["css=#a", "css=#b"],
                "valeur": "bon",
            },
            {"action": "cliquer", "selecteur": "@bouton"},
            {"action": "cliquer", "role": "button", "nom": "Valider"},
            {"action": "choisir", "selecteur": "@champ", "valeur": "2"},
            {"action": "attendre_texte", "texte": "Avis positif"},
            {"action": "attendre_selecteur", "selecteur": "@alerte"},
            {"action": "televerser", "selecteur": "@champ", "fichier": str(fichier)},
        ],
        [
            {"type": "texte_visible", "texte": "Avis positif"},
            {"type": "score", "min": 50, "max": 100},
            {"type": "url_contient", "texte": "inventory"},
            {"type": "selecteur_visible", "selecteur": "@bouton"},
            {"type": "nombre_elements", "selecteur": "@bouton", "egal": 2},
            {"type": "nombre_elements", "selecteur": "@bouton", "minimum": 1},
            {
                "type": "texte_selecteur_contient",
                "selecteur": "@bouton",
                "texte": "Valider",
            },
            {
                "type": "somme_egale",
                "selecteur_elements": "@prix",
                "egal": 4.0,
                "tolerance": 0.1,
            },
        ],
    )
    capture = tmp_path / "captures" / "ui.png"

    resultat = runner.executer_scenario(
        scenario, cible=cible, capture_path=capture
    )

    assert resultat.conforme is True
    assert resultat.anomalies == []
    assert resultat.avertissements == [avertissement]
    assert resultat.details["etapes"] == 9
    assert resultat.details["url_finale"] == "http://demo.test/inventory"
    assert resultat.capture == str(capture)
    assert capture.is_file()
    assert navigateur.ouvertures[0] == ("http://demo.test/demo", 10000)
    assert navigateur.ouvertures[1] == ("http://demo.test/relatif", 10000)


def test_authentification_reussie_et_session_relative(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("QA_USER", "alice")
    monkeypatch.setenv("QA_PASSWORD", "secret-de-test")
    navigateur = FakeNavigateur()
    monkeypatch.setattr(runner, "Navigateur", lambda **kwargs: navigateur)
    _monter_selecteurs(monkeypatch)
    auth = Authentification(
        url="/login",
        identifiant=ChampAuthentification("QA_USER", ("id=user",)),
        mot_de_passe=ChampAuthentification("QA_PASSWORD", ("id=password",)),
        valider=("id=submit",),
        succes_url_contient="/inventory",
        succes_selecteurs=("css=.pret",),
        succes_texte="Bienvenue",
        stockage_session="session.json",
    )
    cible = _cible(tmp_path, authentification=auth)
    scenario = _scenario_ui(
        [{"action": "attendre_texte", "texte": "Avis positif"}],
        [{"type": "texte_visible", "texte": "Avis positif"}],
    )

    resultat = runner.executer_scenario(scenario, cible=cible)

    assert resultat.conforme is True
    assert resultat.capture is None
    assert navigateur.sessions == [tmp_path / "session.json"]
    assert navigateur.page.urls_attendues == ["/inventory"]
    assert ("Bienvenue", False) in navigateur.page.textes
    assert (tmp_path / "session.json").is_file()


def test_authentification_sans_condition_de_succes_et_session_absolue(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("QA_USER", "alice")
    monkeypatch.setenv("QA_PASSWORD", "secret-de-test")
    navigateur = FakeNavigateur()
    monkeypatch.setattr(runner, "Navigateur", lambda **kwargs: navigateur)
    _monter_selecteurs(monkeypatch)
    session = tmp_path / "absolue" / "session.json"
    auth = Authentification(
        url="{ui_url}/login",
        identifiant=ChampAuthentification("QA_USER", ("id=user",)),
        mot_de_passe=ChampAuthentification("QA_PASSWORD", ("id=password",)),
        valider=("id=submit",),
        stockage_session=str(session),
    )
    cible = _cible(tmp_path, authentification=auth)
    scenario = _scenario_ui(
        [{"action": "attendre_texte", "texte": "Avis positif"}],
        [{"type": "texte_visible", "texte": "Avis positif"}],
    )

    resultat = runner.executer_scenario(scenario, cible=cible)

    assert resultat.conforme is True
    assert navigateur.page.chargements == ["domcontentloaded"]
    assert navigateur.sessions == [session]
    assert session.is_file()


def test_authentification_indisponible_ne_capture_pas(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("QA_USER", raising=False)
    monkeypatch.delenv("QA_PASSWORD", raising=False)
    navigateur = FakeNavigateur()
    monkeypatch.setattr(runner, "Navigateur", lambda **kwargs: navigateur)
    _monter_selecteurs(monkeypatch)
    auth = Authentification(
        url="/login",
        identifiant=ChampAuthentification("QA_USER", ("id=user",)),
        mot_de_passe=ChampAuthentification("QA_PASSWORD", ("id=password",)),
        valider=("id=submit",),
        stockage_session="session.json",
    )
    cible = _cible(tmp_path, authentification=auth)
    scenario = _scenario_ui(
        [{"action": "attendre_texte", "texte": "Avis positif"}],
        [{"type": "texte_visible", "texte": "Avis positif"}],
    )
    capture = tmp_path / "capture.png"

    resultat = runner.executer_scenario(
        scenario, cible=cible, capture_path=capture
    )

    assert resultat.conforme is False
    assert resultat.anomalies[0].type == checks.AUTHENTIFICATION_REQUISE
    assert resultat.details["non_execute"] is True
    assert "QA_USER" in resultat.details["erreur"]
    assert resultat.capture is None
    assert not capture.exists()


def test_televersement_fichier_absent_arrete_le_scenario(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    navigateur = FakeNavigateur()
    monkeypatch.setattr(runner, "Navigateur", lambda **kwargs: navigateur)
    _monter_selecteurs(monkeypatch)
    cible = _cible(tmp_path, selecteurs_cible={"champ": ("css=#champ",)})
    scenario = _scenario_ui(
        [{"action": "televerser", "selecteur": "@champ", "fichier": "absent.txt"}],
        [{"type": "texte_visible", "texte": "Avis positif"}],
    )

    resultat = runner.executer_scenario(scenario, cible=cible)

    assert resultat.conforme is False
    assert resultat.anomalies[0].type == checks.CONTENU_INATTENDU
    assert resultat.details["erreur"] == "fichier absent"
    assert resultat.details["etapes"] == 0


def test_timeout_ui_classe_la_page_et_signale_les_erreurs_annexes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

    page = FakePage(erreur_texte=PlaywrightTimeoutError("delai depasse"))
    navigateur = FakeNavigateur(
        page=page,
        contenu="Page temporairement indisponible",
        capture_erreur=True,
        url_erreur=True,
    )
    monkeypatch.setattr(runner, "Navigateur", lambda **kwargs: navigateur)
    _monter_selecteurs(monkeypatch)
    cible = _cible(tmp_path)
    scenario = _scenario_ui(
        [{"action": "attendre_texte", "texte": "Avis positif"}],
        [{"type": "texte_visible", "texte": "Avis positif"}],
    )
    capture = tmp_path / "capture.png"

    resultat = runner.executer_scenario(
        scenario, cible=cible, capture_path=capture
    )

    assert resultat.conforme is False
    assert resultat.anomalies[0].type == checks.PAGE_CASSEE
    assert resultat.details["url_finale"] == ""
    assert "RuntimeError" in resultat.details["capture_erreur"]
    assert resultat.capture is None


def test_tous_selecteurs_absents_utilise_le_texte_des_attendus(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    navigateur = FakeNavigateur(contenu="Réponse invalide")
    monkeypatch.setattr(runner, "Navigateur", lambda **kwargs: navigateur)
    _monter_selecteurs(
        monkeypatch,
        resoudre=lambda *args, **kwargs: (_ for _ in ()).throw(
            selecteurs.TousSelecteursAbsents(("css=.absent",))
        ),
    )
    cible = _cible(tmp_path, selecteurs_cible={"alerte": ("css=.absent",)})
    scenario = _scenario_ui(
        [{"action": "attendre_selecteur", "selecteur": "@alerte"}],
        [{"type": "texte_visible", "texte": "Avis positif"}],
    )

    resultat = runner.executer_scenario(scenario, cible=cible)

    assert resultat.conforme is False
    assert resultat.anomalies[0].type == checks.CONTENU_INATTENDU
    assert "Avis positif" in resultat.anomalies[0].message


def test_erreur_generique_avec_contenu_indisponible(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    navigateur = FakeNavigateur(contenu_erreur=True)
    monkeypatch.setattr(runner, "Navigateur", lambda **kwargs: navigateur)
    _monter_selecteurs(monkeypatch)
    monkeypatch.setattr(
        navigateur,
        "ouvrir",
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("navigation")),
    )
    cible = _cible(tmp_path)
    scenario = _scenario_ui(
        [{"action": "goto", "url": "/"}],
        [{"type": "texte_visible", "texte": "Avis positif"}],
    )

    resultat = runner.executer_scenario(scenario, cible=cible)

    assert resultat.conforme is False
    assert resultat.anomalies[0].type == checks.ELEMENT_ABSENT
    assert resultat.details["erreur"].startswith("RuntimeError")


def test_candidats_et_timeout_invalides() -> None:
    cible = Cible(
        nom="cible-directe",
        description="Cible directe",
        base_url="http://demo.test",
        api_url="http://demo.test",
        ui_url="http://demo.test",
        ignore_https_errors=False,
        dossier_cible=None,
        scenarios_dir=Path("."),
    )

    assert runner._candidats(cible, ["css=a", "css=b"]) == ("css=a", "css=b")
    with pytest.raises(ValueError, match="selecteur vide"):
        runner._candidats(cible, "")
    assert runner._timeout({"timeout_ms": 0}, 123) == 123


def test_executer_api_get_post_http_et_erreurs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    requetes: list[Any] = []

    def urlopen(requete: Any, timeout: int) -> FakeResponse:
        requetes.append(requete)
        if len(requetes) == 1:
            return FakeResponse(json.dumps({"status": "OK", "model": "tfidf"}))
        if len(requetes) == 2:
            return FakeResponse(json.dumps({"label": "POSITIVE"}), 201)
        raise urllib.error.HTTPError(
            "http://demo.test/api/panne",
            503,
            "panne",
            None,
            io.BytesIO(b'{"erreur": "indisponible"}'),
        )

    monkeypatch.setattr(runner.urllib.request, "urlopen", urlopen)
    cible = _cible(tmp_path)
    scenario = {
        "id": "A1",
        "nom": "Appels API",
        "type": "api",
        "etapes": [
            {"action": "get", "url": "{api_url}/health"},
            {"action": "get", "url": "/relatif"},
            {"action": "post", "url": "{api_url}/analyse", "json": {"avis": "bon"}},
        ],
        "attendus": [
            {"type": "status", "valeur": 503},
            {"type": "json_valide"},
            {"type": "json_champ", "champ": "erreur", "valeur": "indisponible"},
        ],
        "max_duration_ms": 60000,
    }

    resultat = runner.executer_scenario(scenario, cible=cible)

    assert resultat.conforme is True
    assert resultat.details["etapes"] == 3
    assert resultat.details["statut"] == 503
    assert resultat.details["json"] == {"erreur": "indisponible"}
    assert requetes[1] == "http://demo.test/relatif"
    assert requetes[2].full_url == "http://demo.test/api/analyse"
    assert requetes[2].get_method() == "POST"


def test_executer_api_injoignable_et_json_invalide(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    appels = 0

    def urlopen(requete: Any, timeout: int) -> FakeResponse:
        nonlocal appels
        appels += 1
        if appels == 1:
            return FakeResponse("pas du json")
        raise urllib.error.URLError("serveur injoignable")

    monkeypatch.setattr(runner.urllib.request, "urlopen", urlopen)
    cible = _cible(tmp_path)
    scenario = {
        "id": "A2",
        "nom": "Erreurs API",
        "type": "api",
        "etapes": [{"action": "get", "url": "{api_url}/health"}],
        "attendus": [
            {"type": "json_champ", "champ": "status", "valeur": "OK"},
        ],
        "max_duration_ms": 60000,
    }

    resultat = runner.executer_scenario(scenario, cible=cible)

    assert resultat.conforme is False
    assert resultat.anomalies[0].type == checks.CONTENU_INATTENDU
    assert resultat.details["json"] is None

    resultat = runner.executer_scenario(scenario, cible=cible)

    assert resultat.conforme is False
    assert resultat.anomalies[0].type == checks.ERREUR_HTTP
    assert "injoignable" in resultat.details["erreur"]


def test_executer_scenario_sans_cible_construit_la_cible_heritee(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        runner.urllib.request,
        "urlopen",
        lambda *args, **kwargs: FakeResponse(json.dumps({"status": "OK"})),
    )
    scenario = {
        "id": "A3",
        "nom": "Cible heritee",
        "type": "api",
        "etapes": [{"action": "get", "url": "/health"}],
        "attendus": [{"type": "status", "valeur": 200}],
        "max_duration_ms": 60000,
    }

    resultat = runner.executer_scenario(
        scenario,
        api_url="http://ancienne-api.test",
        ui_url="http://ancienne-ui.test",
        dossier_cible=tmp_path,
    )

    assert resultat.conforme is True
    assert resultat.details["cible"] == "cible-heritee"


def test_authentification_sans_condition_success_url_relative() -> None:
    assert runner._url_auth(
        Cible(
            nom="cible-auth",
            description="Cible auth",
            base_url="http://demo.test",
            api_url="http://api.test",
            ui_url="http://ui.test",
            ignore_https_errors=False,
            dossier_cible=None,
            scenarios_dir=Path("."),
        ),
        AUTHENTIFICATION,
    ) == "http://ui.test/login"
