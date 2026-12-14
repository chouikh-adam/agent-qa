"""Tests du client HTTP de l'interface Streamlit."""
from __future__ import annotations

import io
import json
import urllib.error

import pytest

from ui import client


class _Reponse:
    def __init__(self, corps: bytes, status: int = 200) -> None:
        self.corps = corps
        self.status = status

    def __enter__(self) -> "_Reponse":
        return self

    def __exit__(self, *args: object) -> None:
        return

    def read(self) -> bytes:
        return self.corps


def _installer(monkeypatch: pytest.MonkeyPatch, reponse: _Reponse) -> list[object]:
    appels: list[object] = []

    def faux_urlopen(requete: object, timeout: float = 0) -> _Reponse:
        appels.append(requete)
        return reponse

    monkeypatch.setattr(client.urllib.request, "urlopen", faux_urlopen)
    return appels


def test_sante_lit_le_corps_json(monkeypatch: pytest.MonkeyPatch) -> None:
    appels = _installer(
        monkeypatch,
        _Reponse(b'{"status":"ok","version":"0.1.0","cibles":["sentiment-app"]}'),
    )
    resultat = client.sante("http://api.test/")
    assert resultat["status"] == "ok"
    requete = appels[0]
    assert requete.full_url == "http://api.test/health"  # type: ignore[attr-defined]
    assert requete.get_method() == "GET"  # type: ignore[attr-defined]


def test_lancer_run_envoie_le_payload(monkeypatch: pytest.MonkeyPatch) -> None:
    appels = _installer(
        monkeypatch,
        _Reponse(b'{"id":"run-0001","statut":"en_attente"}', status=202),
    )
    resultat = client.lancer_run(
        "http://api.test", "sentiment-app", ["S1", "S2"]
    )
    assert resultat["id"] == "run-0001"
    requete = appels[0]
    assert requete.full_url == "http://api.test/runs"  # type: ignore[attr-defined]
    assert requete.get_method() == "POST"  # type: ignore[attr-defined]
    assert json.loads(requete.data) == {  # type: ignore[attr-defined]
        "cible": "sentiment-app",
        "scenarios": ["S1", "S2"],
    }


def test_lire_run_encode_l_identifiant(monkeypatch: pytest.MonkeyPatch) -> None:
    appels = _installer(monkeypatch, _Reponse(b'{"id":"run/1"}'))
    resultat = client.lire_run("http://api.test", "run/1")
    assert resultat["id"] == "run/1"
    assert appels[0].full_url == "http://api.test/runs/run%2F1"  # type: ignore[attr-defined]


def test_http_error_est_traduite(monkeypatch: pytest.MonkeyPatch) -> None:
    def faux_urlopen(requete: object, timeout: float = 0) -> _Reponse:
        raise urllib.error.HTTPError(
            "http://api.test/runs",
            422,
            "Unprocessable",
            None,
            io.BytesIO(b'{"detail":"Cible non autorisee"}'),
        )

    monkeypatch.setattr(client.urllib.request, "urlopen", faux_urlopen)
    with pytest.raises(client.ErreurClient, match="HTTP 422 : Cible non autorisee"):
        client.lancer_run("http://api.test", "inconnue")


def test_api_injoignable_est_traduite(monkeypatch: pytest.MonkeyPatch) -> None:
    def faux_urlopen(requete: object, timeout: float = 0) -> _Reponse:
        raise urllib.error.URLError("connexion refusee")

    monkeypatch.setattr(client.urllib.request, "urlopen", faux_urlopen)
    with pytest.raises(client.ErreurClient, match="API injoignable"):
        client.sante("http://api.test")


def test_json_invalide_est_signale(monkeypatch: pytest.MonkeyPatch) -> None:
    _installer(monkeypatch, _Reponse(b"pas du json"))
    with pytest.raises(client.ErreurClient, match="Reponse JSON invalide"):
        client.sante("http://api.test")


def test_objet_json_attendu(monkeypatch: pytest.MonkeyPatch) -> None:
    _installer(monkeypatch, _Reponse(b'["liste"]'))
    with pytest.raises(client.ErreurClient, match="Objet JSON attendu"):
        client.sante("http://api.test")


def test_rapports_lit_la_liste(monkeypatch: pytest.MonkeyPatch) -> None:
    appels = _installer(
        monkeypatch,
        _Reponse(b'[{"id":"run-0001"}, "valeur ignoree"]'),
    )
    resultat = client.rapports("http://api.test/")
    assert resultat == [{"id": "run-0001"}]
    assert appels[0].full_url == "http://api.test/rapports"  # type: ignore[attr-defined]
    assert appels[0].get_method() == "GET"  # type: ignore[attr-defined]


def test_rapport_encode_l_identifiant(monkeypatch: pytest.MonkeyPatch) -> None:
    appels = _installer(monkeypatch, _Reponse(b'{"id":"run/1"}'))
    resultat = client.rapport("http://api.test", "run/1")
    assert resultat["id"] == "run/1"
    assert appels[0].full_url == "http://api.test/rapports/run%2F1"  # type: ignore[attr-defined]


def test_metriques_lit_l_objet(monkeypatch: pytest.MonkeyPatch) -> None:
    appels = _installer(monkeypatch, _Reponse(b'{"runs":[]}'))
    resultat = client.metriques("http://api.test")
    assert resultat == {"runs": []}
    assert appels[0].full_url == "http://api.test/metrics"  # type: ignore[attr-defined]

def test_lancer_exploration_envoie_les_options(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    appels = _installer(
        monkeypatch,
        _Reponse(b'{"id":"explo-0001","statut":"en_attente"}', status=202),
    )
    resultat = client.lancer_exploration(
        "http://api.test",
        "https://exemple.test/",
        profondeur=1,
        max_pages=4,
        timeout_ms=5000,
        captures=False,
    )
    assert resultat["id"] == "explo-0001"
    requete = appels[0]
    assert requete.full_url == "http://api.test/explorations"  # type: ignore[attr-defined]
    assert requete.get_method() == "POST"  # type: ignore[attr-defined]
    assert json.loads(requete.data) == {  # type: ignore[attr-defined]
        "url": "https://exemple.test/",
        "profondeur": 1,
        "max_pages": 4,
        "timeout_ms": 5000,
        "captures": False,
        "attendus": [],
    }


def test_lancer_exploration_transmet_les_attendus(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    appels = _installer(
        monkeypatch,
        _Reponse(b'{"id":"explo-0002","statut":"en_attente"}', status=202),
    )
    attendus = [{"type": "texte_contient", "valeur": "Bienvenue"}]
    client.lancer_exploration(
        "http://api.test",
        "https://exemple.test/",
        attendus=attendus,
    )
    assert json.loads(appels[0].data)["attendus"] == attendus  # type: ignore[attr-defined]


def test_preparer_verification_envoie_l_url(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    appels = _installer(
        monkeypatch,
        _Reponse(b'{"domaine":"exemple.test","jeton":"secret"}'),
    )
    resultat = client.preparer_verification(
        "http://api.test", "https://exemple.test/"
    )
    assert resultat["jeton"] == "secret"
    requete = appels[0]
    assert requete.full_url == "http://api.test/verification"  # type: ignore[attr-defined]
    assert json.loads(requete.data) == {  # type: ignore[attr-defined]
        "url": "https://exemple.test/"
    }


def test_lire_exploration_encode_l_identifiant(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    appels = _installer(monkeypatch, _Reponse(b'{"id":"explo/1"}'))
    resultat = client.lire_exploration("http://api.test", "explo/1")
    assert resultat["id"] == "explo/1"
    assert appels[0].full_url == "http://api.test/explorations/explo%2F1"  # type: ignore[attr-defined]
