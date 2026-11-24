"""Tests de limites, de validation et du seuil de lenteur relatif."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from agent import calibration, checks, config, latence, runner, scenarios
from agent.calibration import calibrer, mesurer_api, mesurer_ui
from agent.latence import ReferenceLatence
from tests.fixtures.serveur_fautif import ServeurFautif


def _scenario_api(url: str = "{api_url}/health") -> dict[str, Any]:
    return {
        "id": "limite",
        "nom": "Limite",
        "type": "api",
        "etapes": [{"action": "get", "url": url}],
        "attendus": [{"type": "status", "valeur": 200}],
    }


def test_cible_injoignable_ne_leve_pas_d_exception() -> None:
    resultat = runner.executer_scenario(
        _scenario_api(), api_url="http://127.0.0.1:9"
    )
    assert not resultat.conforme
    assert [anomalie.type for anomalie in resultat.anomalies] == [checks.ERREUR_HTTP]
    assert "injoignable" in resultat.anomalies[0].message


def test_json_mal_forme_est_signale() -> None:
    with ServeurFautif("json_invalide_positive") as serveur:
        scenario = {
            "id": "json",
            "nom": "JSON invalide",
            "type": "api",
            "etapes": [
                {
                    "action": "post",
                    "url": "{api_url}/predict",
                    "json": {"text": "avis"},
                }
            ],
            "attendus": [
                {"type": "status", "valeur": 200},
                {"type": "json_valide"},
            ],
        }
        resultat = runner.executer_scenario(scenario, api_url=serveur.url)
    assert not resultat.conforme
    assert any(
        anomalie.type == checks.CONTENU_INATTENDU
        and "JSON invalide" in anomalie.message
        for anomalie in resultat.anomalies
    )


def test_timeout_ui_est_signale() -> None:
    with ServeurFautif("lenteur_ui") as serveur:
        scenario = {
            "id": "timeout",
            "nom": "Timeout UI",
            "type": "ui",
            "etapes": [
                {"action": "goto", "url": "{ui_url}/", "timeout_ms": 300}
            ],
            "attendus": [{"type": "texte_visible", "texte": "Avis client"}],
        }
        resultat = runner.executer_scenario(scenario, ui_url=serveur.url)
    assert not resultat.conforme
    assert resultat.details.get("erreur")


def test_http_500_est_signale() -> None:
    with ServeurFautif("http_500_health") as serveur:
        resultat = runner.executer_scenario(_scenario_api(), api_url=serveur.url)
    assert not resultat.conforme
    assert any(anomalie.type == checks.ERREUR_HTTP for anomalie in resultat.anomalies)


def test_seuil_absolu_est_le_defaut() -> None:
    assert latence.seuil_latence("api", actif=False) == config.API_LATENCY_THRESHOLD_MS
    assert latence.seuil_latence("ui", actif=False) == config.UI_LATENCY_THRESHOLD_MS


def test_seuil_relatif_utilise_la_reference_et_le_facteur() -> None:
    reference = ReferenceLatence(api_ms=100, ui_ms=1000)
    assert latence.seuil_latence("api", reference, actif=True, facteur=3) == 300
    assert latence.seuil_latence("ui", reference, actif=True, facteur=2.5) == 2500


def test_seuil_relatif_sans_reference_retombe_sur_l_absolu() -> None:
    reference = ReferenceLatence(api_ms=0, ui_ms=0)
    assert (
        latence.seuil_latence("api", reference, actif=True)
        == config.API_LATENCY_THRESHOLD_MS
    )
    assert (
        latence.seuil_latence("ui", reference, actif=True)
        == config.UI_LATENCY_THRESHOLD_MS
    )


def test_calibration_avec_mesures_injectees() -> None:
    appels: list[tuple[str, str, int]] = []

    def mesure_api_injectee(url: str, repetitions: int) -> int:
        appels.append(("api", url, repetitions))
        return 120

    def mesure_ui_injectee(url: str, repetitions: int) -> int:
        appels.append(("ui", url, repetitions))
        return 800

    reference = calibrer(
        "http://api.test",
        "http://ui.test",
        repetitions=4,
        mesure_api=mesure_api_injectee,
        mesure_ui=mesure_ui_injectee,
    )
    assert reference == ReferenceLatence(api_ms=120, ui_ms=800)
    assert appels == [
        ("api", "http://api.test", 4),
        ("ui", "http://ui.test", 4),
    ]


def test_mesure_api_utilise_le_maximum(monkeypatch: pytest.MonkeyPatch) -> None:
    class Reponse:
        status = 200

        def __enter__(self) -> "Reponse":
            return self

        def __exit__(self, *args: object) -> None:
            return

        def read(self) -> bytes:
            return b"{}"

    monkeypatch.setattr(calibration.urllib.request, "urlopen", lambda *a, **k: Reponse())
    valeurs = iter(
        [
            0.0,
            0.001,
            0.0,
            0.005,
            0.0,
            0.002,
        ]
    )
    monkeypatch.setattr(calibration.time, "perf_counter", lambda: next(valeurs))
    assert mesurer_api("http://api.test", repetitions=3) == 5


def test_mesure_api_et_ui_reelles_sur_serveur_local() -> None:
    with ServeurFautif("score_limite_haut") as serveur:
        assert mesurer_api(serveur.url, repetitions=2) >= 0
        assert mesurer_ui(serveur.url, repetitions=1) >= 0


def test_mesure_api_refuse_une_cible_injoignable() -> None:
    with pytest.raises(RuntimeError, match="calibration API impossible"):
        mesurer_api("http://127.0.0.1:9", repetitions=1)


@given(st.one_of(st.none(), st.integers(), st.text(), st.lists(st.text())))
def test_valider_scenario_refuse_les_non_objets(valeur: Any) -> None:
    with pytest.raises(scenarios.ScenarioInvalide):
        scenarios.valider_scenario(valeur)


@settings(deadline=None)  # deadline désactivée : la durée mesurée dépend de la charge machine (échecs de 250 à 268 ms observés contre 200 ms, réussite isolée en 5 s)
@given(st.text(alphabet=" \t\r\n", min_size=0, max_size=20))
def test_valider_scenario_refuse_identifiant_vide(identifiant: str) -> None:
    scenario = _scenario_api()
    scenario["id"] = identifiant
    with pytest.raises(scenarios.ScenarioInvalide, match="id non vide"):
        scenarios.valider_scenario(scenario)


@given(st.text(alphabet=" \t\r\n", min_size=0, max_size=20))
def test_valider_scenario_refuse_nom_vide(nom: str) -> None:
    scenario = _scenario_api()
    scenario["nom"] = nom
    with pytest.raises(scenarios.ScenarioInvalide, match="nom non vide"):
        scenarios.valider_scenario(scenario)


@settings(deadline=None)  # deadline désactivée : la durée mesurée dépend de la charge machine (échecs de 250 à 268 ms observés contre 200 ms, réussite isolée en 5 s)
@given(st.integers(max_value=0))
def test_valider_scenario_refuse_duree_non_positive(duree: int) -> None:
    scenario = _scenario_api()
    scenario["max_duration_ms"] = duree
    with pytest.raises(scenarios.ScenarioInvalide, match="entier positif"):
        scenarios.valider_scenario(scenario)


@given(st.lists(st.text(), max_size=3))
def test_valider_scenario_refuse_etapes_vides(etapes: list[str]) -> None:
    scenario = _scenario_api()
    scenario["etapes"] = etapes
    with pytest.raises(scenarios.ScenarioInvalide):
        scenarios.valider_scenario(scenario)


def test_executer_scenario_applique_le_seuil_relatif(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        runner, "_executer_api", lambda scenario, api_url: ([], {"etapes": 1})
    )
    valeurs = iter([0.0, 0.01])
    monkeypatch.setattr(runner.time, "perf_counter", lambda: next(valeurs))
    reference = ReferenceLatence(api_ms=1, ui_ms=1)
    resultat = runner.executer_scenario(
        _scenario_api(),
        api_url="http://api.test",
        reference_latence=reference,
        actif_relatif=True,
    )
    assert resultat.duree_ms == 10
    assert not resultat.conforme
    assert resultat.anomalies[0].details["maximum_ms"] == 3


def test_chargement_scenario_mal_forme(tmp_path: Path) -> None:
    chemin = tmp_path / "mal-forme.json"
    chemin.write_text("{", encoding="utf-8")
    with pytest.raises(scenarios.ScenarioInvalide, match="JSON invalide"):
        scenarios.charger_scenario(chemin)

