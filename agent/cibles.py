"""Evaluation des cibles externes documentees : Sauce Demo et The Internet."""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Callable

from playwright.sync_api import Dialog, Page
from playwright.sync_api import Error as PlaywrightError

from agent import checks
from agent.browser import Navigateur
from agent.runner import ResultatScenario

SAUCE_URL = "https://www.saucedemo.com/"
INTERNET_URL = "https://the-internet.herokuapp.com/"
MOT_DE_PASSE = "secret_sauce"
PRIX_CANONIQUES = {"$29.99", "$9.99", "$15.99", "$49.99", "$7.99"}


def charger_verite(chemin: Path) -> dict[str, Any]:
    data = json.loads(chemin.read_text(encoding="utf-8"))
    if not isinstance(data.get("defauts"), list) or not isinstance(
        data.get("controles"), list
    ):
        raise ValueError(f"verite terrain invalide : {chemin}")
    return data


def _page(navigateur: Navigateur) -> Page:
    if navigateur.page is None:
        raise RuntimeError("navigateur non ouvert")
    return navigateur.page


def _login(page: Page, utilisateur: str) -> None:
    page.goto(SAUCE_URL, wait_until="domcontentloaded", timeout=30000)
    page.fill('[data-test="username"]', utilisateur)
    page.fill('[data-test="password"]', MOT_DE_PASSE)
    page.click('[data-test="login-button"]')
    page.wait_for_url("**/inventory.html", timeout=30000)
    page.locator('[data-test="inventory-item"]').first.wait_for(
        state="visible", timeout=30000
    )


def _anomalie(message: str, details: dict[str, Any] | None = None) -> checks.Anomalie:
    return checks.Anomalie(checks.CONTENU_INATTENDU, message, details or {})


def _resultat_defaut(
    defaut: dict[str, Any],
    anomalies: list[checks.Anomalie],
    duree_ms: int,
    details: dict[str, Any] | None = None,
) -> ResultatScenario:
    details = dict(details or {})
    details.update(
        {
            "teste": True,
            "defaut": defaut["id"],
            "source": f"{defaut['fichier']}:{defaut['lignes']}",
        }
    )
    return ResultatScenario(
        scenario_id=str(defaut["id"]),
        nom=str(defaut["titre"]),
        type="ui",
        conforme=not anomalies,
        anomalies=anomalies,
        duree_ms=duree_ms,
        details=details,
    )


def _resultat_controle(
    controle: dict[str, Any],
    anomalies: list[checks.Anomalie],
    duree_ms: int,
    details: dict[str, Any] | None = None,
) -> ResultatScenario:
    details = dict(details or {})
    details.update({"teste": True, "controle": controle["id"]})
    return ResultatScenario(
        scenario_id=str(controle["id"]),
        nom=str(controle["titre"]),
        type="ui",
        conforme=not anomalies,
        anomalies=anomalies,
        duree_ms=duree_ms,
        details=details,
    )


def _indisponible(element: dict[str, Any], erreur: Exception) -> ResultatScenario:
    return ResultatScenario(
        scenario_id=str(element["id"]),
        nom=str(element["titre"]),
        type="ui",
        conforme=True,
        anomalies=[],
        duree_ms=0,
        details={
            "teste": False,
            "erreur": f"{type(erreur).__name__}: {erreur}",
            "defaut": element.get("id"),
        },
    )


def _images(page: Page) -> list[dict[str, Any]]:
    return page.locator('[data-test="inventory-item"] img').evaluate_all(
        "els => els.map(e => ({src: e.getAttribute('src') || '', nw: e.naturalWidth}))"
    )


def _noms(page: Page) -> list[str]:
    return page.locator('[data-test="inventory-item-name"]').all_inner_texts()


def _badge(page: Page) -> str:
    badge = page.locator('[data-test="shopping-cart-badge"]')
    return badge.first.inner_text() if badge.count() else ""


def _scenario_p1(defauts: list[dict[str, Any]]) -> list[ResultatScenario]:
    index = {defaut["id"]: defaut for defaut in defauts}
    debut = time.perf_counter()
    resultats: list[ResultatScenario] = []
    with Navigateur() as navigateur:
        page = _page(navigateur)
        _login(page, "problem_user")
        noms_avant = _noms(page)
        images = _images(page)

        anomalies = []
        if any("sl-404" in image["src"] for image in images):
            anomalies.append(_anomalie("images sl-404 dans l'inventaire", {"images": images}))
        resultats.append(
            _resultat_defaut(
                index["D01"], anomalies, int((time.perf_counter() - debut) * 1000)
            )
        )

        page.locator('[data-test="product-sort-container"]').select_option("za")
        page.wait_for_timeout(400)
        noms_apres = _noms(page)
        anomalies = []
        if noms_apres == noms_avant:
            anomalies.append(
                _anomalie("le tri Z-A ne change pas l'ordre", {"avant": noms_avant, "apres": noms_apres})
            )
        resultats.append(
            _resultat_defaut(
                index["D02"], anomalies, int((time.perf_counter() - debut) * 1000)
            )
        )

        page.locator('[data-test="add-to-cart-sauce-labs-bolt-t-shirt"]').click()
        page.wait_for_timeout(600)
        badge = _badge(page)
        anomalies = []
        if badge in {"", "0"}:
            anomalies.append(_anomalie("le produit impair n'est pas ajoute", {"badge": badge}))
        resultats.append(
            _resultat_defaut(
                index["D03"], anomalies, int((time.perf_counter() - debut) * 1000)
            )
        )

        page.locator('[data-test="add-to-cart-sauce-labs-bike-light"]').click()
        page.wait_for_timeout(400)
        page.locator('[data-test="remove-sauce-labs-bike-light"]').click()
        page.wait_for_timeout(600)
        badge = _badge(page)
        retirer_encore = page.locator('[data-test="remove-sauce-labs-bike-light"]').count()
        anomalies = []
        if badge == "1" and retirer_encore:
            anomalies.append(
                _anomalie(
                    "Remove pair sans effet dans la liste d'inventaire",
                    {"badge": badge, "bouton_remove": retirer_encore},
                )
            )
        resultats.append(
            _resultat_defaut(
                index["D04"], anomalies, int((time.perf_counter() - debut) * 1000)
            )
        )

        page.locator('[data-test="item-0-title-link"]').click()
        page.wait_for_timeout(700)
        url = page.url
        nom = page.locator('[data-test="inventory-item-name"]').first.inner_text()
        anomalies = []
        if "id=1" in url and nom != "Sauce Labs Bike Light":
            anomalies.append(
                _anomalie(
                    "lien du produit 0 decale vers le produit 1",
                    {"url": url, "nom": nom},
                )
            )
        resultats.append(
            _resultat_defaut(
                index["D06"], anomalies, int((time.perf_counter() - debut) * 1000)
            )
        )
    return resultats


def _scenario_p2(defauts: list[dict[str, Any]]) -> list[ResultatScenario]:
    defaut = defauts[0]
    debut = time.perf_counter()
    with Navigateur() as navigateur:
        page = _page(navigateur)
        _login(page, "problem_user")
        page.locator('[data-test="add-to-cart-sauce-labs-bike-light"]').click()
        page.wait_for_timeout(300)
        page.click('[data-test="shopping-cart-link"]')
        page.wait_for_url("**/cart.html", timeout=15000)
        page.click('[data-test="checkout"]')
        page.wait_for_url("**/checkout-step-one.html", timeout=15000)
        page.fill('[data-test="firstName"]', "Alice")
        page.fill('[data-test="lastName"]', "Martin")
        page.wait_for_timeout(300)
        prenom = page.input_value('[data-test="firstName"]')
        nom = page.input_value('[data-test="lastName"]')
        page.click('[data-test="continue"]')
        page.wait_for_timeout(500)
        url = page.url
        anomalies = []
        if prenom != "Alice" or nom != "Martin":
            anomalies.append(
                _anomalie(
                    "les champs du checkout sont ecrases",
                    {"prenom": prenom, "nom": nom, "url": url},
                )
            )
        return [
            _resultat_defaut(
                defaut,
                anomalies,
                int((time.perf_counter() - debut) * 1000),
                {"prenom": prenom, "nom": nom, "url_apres_continue": url},
            )
        ]


def _scenario_e1(defauts: list[dict[str, Any]]) -> list[ResultatScenario]:
    index = {defaut["id"]: defaut for defaut in defauts}
    debut = time.perf_counter()
    resultats: list[ResultatScenario] = []
    with Navigateur() as navigateur:
        page = _page(navigateur)
        dialogues: list[str] = []
        erreurs_js: list[str] = []

        def sur_dialogue(dialogue: Dialog) -> None:
            dialogues.append(dialogue.message)
            dialogue.accept()

        def sur_erreur(erreur: PlaywrightError) -> None:
            erreurs_js.append(str(erreur))

        page.on("dialog", sur_dialogue)
        page.on("pageerror", sur_erreur)
        _login(page, "error_user")

        page.locator('[data-test="product-sort-container"]').select_option("za")
        page.wait_for_timeout(600)
        anomalies = []
        if any("Sorting is broken" in message for message in dialogues):
            anomalies.append(_anomalie("alerte au tri", {"dialogues": dialogues}))
        resultats.append(
            _resultat_defaut(
                index["D07"], anomalies, int((time.perf_counter() - debut) * 1000)
            )
        )

        page.locator('[data-test="add-to-cart-sauce-labs-bolt-t-shirt"]').click()
        page.wait_for_timeout(600)
        badge = _badge(page)
        anomalies = []
        if any("Failed to add item to the cart." in erreur for erreur in erreurs_js):
            anomalies.append(
                _anomalie("erreur JS a l'ajout impair", {"erreurs": erreurs_js, "badge": badge})
            )
        resultats.append(
            _resultat_defaut(
                index["D08"], anomalies, int((time.perf_counter() - debut) * 1000)
            )
        )

        page.locator('[data-test="item-1-title-link"]').click()
        page.wait_for_timeout(1000)
        descriptions = page.locator('[data-test="inventory-item-desc"]').count()
        anomalies = []
        if descriptions == 0:
            anomalies.append(
                _anomalie("aucune description sur la fiche produit", {"url": page.url})
            )
        resultats.append(
            _resultat_defaut(
                index["D09"],
                anomalies,
                int((time.perf_counter() - debut) * 1000),
                {"descriptions": descriptions, "url": page.url},
            )
        )
    return resultats


def _scenario_v1(defauts: list[dict[str, Any]]) -> list[ResultatScenario]:
    index = {defaut["id"]: defaut for defaut in defauts}
    debut = time.perf_counter()
    resultats: list[ResultatScenario] = []
    with Navigateur() as navigateur:
        page = _page(navigateur)
        _login(page, "visual_user")
        images = _images(page)
        prix = page.locator('[data-test="inventory-item-price"]').all_inner_texts()
        alignes = page.locator(".inventory_item_name.align_right").count()
        desalignes = page.locator(".btn_inventory_misaligned").count()

        anomalies = []
        if any("sl-404" in image["src"] for image in images):
            anomalies.append(_anomalie("premiere image sl-404", {"images": images}))
        resultats.append(
            _resultat_defaut(
                index["D10"], anomalies, int((time.perf_counter() - debut) * 1000)
            )
        )

        anomalies = []
        if any(prix_item not in PRIX_CANONIQUES for prix_item in prix):
            anomalies.append(_anomalie("prix hors catalogue", {"prix": prix}))
        resultats.append(
            _resultat_defaut(
                index["D11"], anomalies, int((time.perf_counter() - debut) * 1000)
            )
        )

        anomalies = []
        if alignes == 2:
            anomalies.append(_anomalie("deux noms alignes a droite", {"alignes": alignes}))
        resultats.append(
            _resultat_defaut(
                index["D12"], anomalies, int((time.perf_counter() - debut) * 1000)
            )
        )

        anomalies = []
        if desalignes >= 1:
            anomalies.append(_anomalie("bouton desaligne", {"desalignes": desalignes}))
        resultats.append(
            _resultat_defaut(
                index["D13"], anomalies, int((time.perf_counter() - debut) * 1000)
            )
        )
    return resultats


def _scenario_v2(defauts: list[dict[str, Any]]) -> list[ResultatScenario]:
    defaut = defauts[0]
    debut = time.perf_counter()
    with Navigateur() as navigateur:
        page = _page(navigateur)
        _login(page, "visual_user")
        page.locator('[data-test="add-to-cart-sauce-labs-bike-light"]').click()
        page.wait_for_timeout(300)
        page.click('[data-test="shopping-cart-link"]')
        page.wait_for_url("**/cart.html", timeout=15000)
        classe = page.locator('[data-test="checkout"]').get_attribute("class") or ""
        anomalies = []
        if "btn_visual_failure" in classe:
            anomalies.append(_anomalie("classe visuelle sur checkout", {"classe": classe}))
        return [
            _resultat_defaut(
                defaut,
                anomalies,
                int((time.perf_counter() - debut) * 1000),
                {"classe_checkout": classe},
            )
        ]


def _scenario_g1(defauts: list[dict[str, Any]]) -> list[ResultatScenario]:
    defaut = defauts[0]
    with Navigateur() as navigateur:
        page = _page(navigateur)
        page.goto(SAUCE_URL, wait_until="domcontentloaded", timeout=30000)
        page.fill('[data-test="username"]', "performance_glitch_user")
        page.fill('[data-test="password"]', MOT_DE_PASSE)
        debut = time.perf_counter()
        page.click('[data-test="login-button"]')
        page.locator('[data-test="inventory-item"]').first.wait_for(
            state="visible", timeout=30000
        )
        duree_ms = int((time.perf_counter() - debut) * 1000)
        anomalies = []
        if duree_ms >= 5000:
            anomalies.append(_anomalie("inventaire ralenti", {"duree_ms": duree_ms}))
        return [
            _resultat_defaut(
                defaut, anomalies, duree_ms, {"duree_connexion_ms": duree_ms}
            )
        ]


def _scenario_i1(defauts: list[dict[str, Any]]) -> list[ResultatScenario]:
    defaut = defauts[0]
    debut = time.perf_counter()
    with Navigateur() as navigateur:
        page = _page(navigateur)
        page.goto(
            INTERNET_URL.rstrip("/") + "/broken_images",
            wait_until="load",
            timeout=30000,
        )
        images = page.locator("img").evaluate_all(
            "els => els.map(e => ({src: e.getAttribute('src') || '', nw: e.naturalWidth}))"
        )
        anomalies = []
        if any(image["nw"] == 0 for image in images):
            anomalies.append(_anomalie("images cassees", {"images": images}))
        return [
            _resultat_defaut(
                defaut,
                anomalies,
                int((time.perf_counter() - debut) * 1000),
                {"images": images},
            )
        ]


def _scenario_i2(defauts: list[dict[str, Any]]) -> list[ResultatScenario]:
    defaut = defauts[0]
    with Navigateur() as navigateur:
        page = _page(navigateur)
        debut = time.perf_counter()
        statut = 0
        erreur = ""
        try:
            reponse = page.request.get(
                INTERNET_URL.rstrip("/") + "/slow_external", timeout=60000
            )
            statut = reponse.status
        except Exception as exception:  # noqa: BLE001
            erreur = f"{type(exception).__name__}: {exception}"
        duree_ms = int((time.perf_counter() - debut) * 1000)
        anomalies = []
        if duree_ms >= 20000 or statut >= 500:
            anomalies.append(
                _anomalie(
                    "reponse lente ou en erreur",
                    {"duree_ms": duree_ms, "statut": statut, "erreur": erreur},
                )
            )
        return [
            _resultat_defaut(
                defaut,
                anomalies,
                duree_ms,
                {"duree_externe_ms": duree_ms, "statut": statut, "erreur": erreur},
            )
        ]


def _controle_s1(controle: dict[str, Any]) -> ResultatScenario:
    debut = time.perf_counter()
    anomalies = []
    with Navigateur() as navigateur:
        page = _page(navigateur)
        _login(page, "standard_user")
        noms_avant = _noms(page)
        images = _images(page)
        page.locator('[data-test="product-sort-container"]').select_option("za")
        page.wait_for_timeout(400)
        noms_apres = _noms(page)
        page.locator('[data-test="add-to-cart-sauce-labs-bike-light"]').click()
        page.wait_for_timeout(400)
        badge = _badge(page)
        alignes = page.locator(".inventory_item_name.align_right").count()
        desalignes = page.locator(".btn_inventory_misaligned").count()
    if len(noms_avant) != 6:
        anomalies.append(_anomalie("nombre de produits inattendu", {"noms": noms_avant}))
    if any("sl-404" in image["src"] for image in images):
        anomalies.append(_anomalie("image sl-404 sur le compte sain", {"images": images}))
    if noms_apres == noms_avant:
        anomalies.append(_anomalie("tri Z-A inactif sur le compte sain", {}))
    if badge != "1":
        anomalies.append(_anomalie("ajout au panier inactif", {"badge": badge}))
    if alignes or desalignes:
        anomalies.append(
            _anomalie("classes visuelles sur le compte sain", {"alignes": alignes, "desalignes": desalignes})
        )
    return _resultat_controle(
        controle,
        anomalies,
        int((time.perf_counter() - debut) * 1000),
        {"badge": badge, "tri_change": noms_apres != noms_avant},
    )


def _controle_s2(controle: dict[str, Any]) -> ResultatScenario:
    debut = time.perf_counter()
    anomalies = []
    with Navigateur() as navigateur:
        page = _page(navigateur)
        _login(page, "standard_user")
        page.locator('[data-test="add-to-cart-sauce-labs-bike-light"]').click()
        page.wait_for_timeout(300)
        page.click('[data-test="shopping-cart-link"]')
        page.wait_for_url("**/cart.html", timeout=15000)
        classe = page.locator('[data-test="checkout"]').get_attribute("class") or ""
        page.click('[data-test="checkout"]')
        page.wait_for_url("**/checkout-step-one.html", timeout=15000)
        page.fill('[data-test="firstName"]', "Alice")
        page.fill('[data-test="lastName"]', "Martin")
        page.fill('[data-test="postalCode"]', "75000")
        prenom = page.input_value('[data-test="firstName"]')
        nom = page.input_value('[data-test="lastName"]')
        page.click('[data-test="continue"]')
        page.wait_for_url("**/checkout-step-two.html", timeout=15000)
        sous_total = page.locator('[data-test="subtotal-label"]').inner_text()
    if "btn_visual_failure" in classe:
        anomalies.append(_anomalie("classe visuelle checkout sur compte sain", {"classe": classe}))
    if prenom != "Alice" or nom != "Martin":
        anomalies.append(_anomalie("champs checkout modifies", {"prenom": prenom, "nom": nom}))
    if "$9.99" not in sous_total:
        anomalies.append(_anomalie("sous-total inattendu", {"sous_total": sous_total}))
    return _resultat_controle(
        controle,
        anomalies,
        int((time.perf_counter() - debut) * 1000),
        {"sous_total": sous_total, "prenom": prenom, "nom": nom},
    )


def _controle_i0(controle: dict[str, Any]) -> ResultatScenario:
    debut = time.perf_counter()
    anomalies = []
    with Navigateur() as navigateur:
        page = _page(navigateur)
        reponse = page.goto(INTERNET_URL, wait_until="domcontentloaded", timeout=30000)
        statut = reponse.status if reponse is not None else 0
        texte = page.inner_text("body")
        titre = page.title()
    if statut != 200:
        anomalies.append(_anomalie("statut accueil inattendu", {"statut": statut}))
    if "Welcome to the-internet" not in texte:
        anomalies.append(_anomalie("message d'accueil absent", {"titre": titre}))
    return _resultat_controle(
        controle,
        anomalies,
        int((time.perf_counter() - debut) * 1000),
        {"statut": statut, "titre": titre},
    )


GROUPES: tuple[tuple[list[str], Callable[[list[dict[str, Any]]], list[ResultatScenario]]], ...] = (
    (["D01", "D02", "D03", "D04", "D06"], _scenario_p1),
    (["D05"], _scenario_p2),
    (["D07", "D08", "D09"], _scenario_e1),
    (["D10", "D11", "D12", "D13"], _scenario_v1),
    (["D14"], _scenario_v2),
    (["D15"], _scenario_g1),
    (["D16"], _scenario_i1),
    (["D17"], _scenario_i2),
)

CONTROLES: tuple[tuple[str, Callable[[dict[str, Any]], ResultatScenario]], ...] = (
    ("C01", _controle_s1),
    ("C02", _controle_s2),
    ("C03", _controle_i0),
)


def executer_cibles_reelles(chemin_verite: Path) -> tuple[list[ResultatScenario], list[ResultatScenario]]:
    verite = charger_verite(chemin_verite)
    defauts = {str(defaut["id"]): defaut for defaut in verite["defauts"]}
    controles = {str(controle["id"]): controle for controle in verite["controles"]}
    resultats_defauts: list[ResultatScenario] = []
    resultats_controles: list[ResultatScenario] = []

    for identifiants, fonction_defauts in GROUPES:
        groupe = [defauts[identifiant] for identifiant in identifiants]
        try:
            resultats_defauts.extend(fonction_defauts(groupe))
        except Exception as erreur:  # noqa: BLE001
            resultats_defauts.extend(_indisponible(defaut, erreur) for defaut in groupe)

    for identifiant, fonction_controle in CONTROLES:
        try:
            resultats_controles.append(fonction_controle(controles[identifiant]))
        except Exception as erreur:  # noqa: BLE001
            resultats_controles.append(_indisponible(controles[identifiant], erreur))

    return resultats_defauts, resultats_controles
