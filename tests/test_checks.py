"""Tests des comparaisons attendu / observe."""
from __future__ import annotations

from agent import checks


def test_statut_ok_et_erreur() -> None:
    assert checks.verifier_statut(200, 200) == []
    anomalies = checks.verifier_statut(500, 200)
    assert [anomalie.type for anomalie in anomalies] == [checks.ERREUR_HTTP]


def test_json_valide_et_invalide() -> None:
    data, anomalie = checks.verifier_json('{"label": "POSITIVE"}')
    assert data == {"label": "POSITIVE"}
    assert anomalie is None

    data, anomalie = checks.verifier_json("pas du json")
    assert data is None
    assert anomalie is not None
    assert anomalie.type == checks.CONTENU_INATTENDU


def test_champ_json_valeur_et_contient() -> None:
    data = {"label": "POSITIVE", "score": 0.777, "model": "tfidf-logreg"}
    assert checks.verifier_champ_json(data, "label", "POSITIVE") == []
    assert checks.verifier_champ_json(data, "model", contient="tfidf") == []
    assert checks.verifier_champ_json(data, "label", "NEGATIVE")[0].type == (
        checks.CONTENU_INATTENDU
    )
    assert checks.verifier_champ_json(data, "absent")[0].type == (
        checks.CONTENU_INATTENDU
    )


def test_verifier_champ_json_isole() -> None:
    data = {"status": "OK"}
    assert checks.verifier_champ_json(data, "status", "OK") == []
    anomalie = checks.verifier_champ_json(data, "model", contient="tfidf")[0]
    assert anomalie.type == checks.CONTENU_INATTENDU
    assert anomalie.details["champ"] == "model"
    assert "absent" in anomalie.message


def test_texte() -> None:
    page = "Avis positif 78% de confiance"
    assert checks.verifier_texte(page, "Avis positif") == []
    assert checks.verifier_texte(page, "Avis négatif")[0].type == (
        checks.CONTENU_INATTENDU
    )
    assert checks.extraire_pourcentages(page) == [78]


def test_verifier_score_dans_la_plage() -> None:
    assert checks.verifier_score("Avis positif 70% de confiance", 70, 90) == []
    assert checks.verifier_score("Avis positif 78% de confiance", 70, 90) == []
    assert checks.verifier_score("Avis positif 90% de confiance", 70, 90) == []


def test_verifier_score_hors_plage() -> None:
    for score in (69, 91):
        anomalies = checks.verifier_score(
            f"Avis positif {score}% de confiance", 70, 90
        )
        assert [anomalie.type for anomalie in anomalies] == [checks.CONTENU_INATTENDU]
        assert "hors de [70, 90]" in anomalies[0].message


def test_verifier_score_absent() -> None:
    anomalies = checks.verifier_score("Avis positif sans confiance", 70, 90)
    assert [anomalie.type for anomalie in anomalies] == [checks.CONTENU_INATTENDU]
    assert "aucun pourcentage" in anomalies[0].message


def test_duree() -> None:
    assert checks.verifier_duree(1500, 2000) == []
    assert checks.verifier_duree(2500, 2000)[0].type == checks.LENTEUR


def test_classement_echec_page() -> None:
    assert checks.classer_echec_page(
        "<h1>Page temporairement indisponible</h1>", "Avis positif"
    ).type == checks.PAGE_CASSEE
    assert checks.classer_echec_page(
        "<h1>Erreur HTTP 500</h1>", "Avis positif"
    ).type == checks.ERREUR_HTTP
    assert checks.classer_echec_page(
        "Avis négatif 75%", "Avis positif"
    ).type == checks.CONTENU_INATTENDU
    assert checks.classer_echec_page(
        "<form>Avis client</form>", "Avis positif"
    ).type == checks.ELEMENT_ABSENT


def test_resume() -> None:
    assert checks.resumer([]) == "aucune anomalie"
    anomalie = checks.Anomalie(checks.LENTEUR, "trop lent")
    assert "lenteur" in checks.resumer([anomalie])
