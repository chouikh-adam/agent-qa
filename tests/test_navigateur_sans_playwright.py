"""Tests unitaires de la session Navigateur avec un faux Playwright."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from agent import browser


class FakeLocator:
    def __init__(self, page: FakePage, selecteur: str) -> None:
        self.page = page
        self.selecteur = selecteur

    @property
    def first(self) -> FakeLocator:
        return self

    def fill(self, valeur: str, timeout: int) -> None:
        self.page.appels.append(("fill", self.selecteur, valeur, timeout))

    def click(self, timeout: int) -> None:
        self.page.appels.append(("click", self.selecteur, timeout))

    def wait_for(self, state: str, timeout: int) -> None:
        self.page.appels.append(("wait_for", self.selecteur, state, timeout))

    def set_input_files(self, chemin: str, timeout: int) -> None:
        self.page.appels.append(("set_input_files", self.selecteur, chemin, timeout))


class FakePage:
    url = "http://page.test/final"

    def __init__(self) -> None:
        self.appels: list[tuple[Any, ...]] = []
        self.captures: list[tuple[str, bool]] = []

    def locator(self, selecteur: str) -> FakeLocator:
        self.appels.append(("locator", selecteur))
        return FakeLocator(self, selecteur)

    def get_by_role(self, role: str, name: str | None = None) -> FakeLocator:
        self.appels.append(("get_by_role", role, name))
        return FakeLocator(self, f"role={role}|{name or ''}")

    def get_by_text(self, texte: str, exact: bool = False) -> FakeLocator:
        self.appels.append(("get_by_text", texte, exact))
        return FakeLocator(self, f"text={texte}")

    def goto(self, url: str, wait_until: str, timeout: int) -> None:
        self.appels.append(("goto", url, wait_until, timeout))

    def content(self) -> str:
        return "<html>contenu</html>"

    def inner_text(self, selecteur: str) -> str:
        self.appels.append(("inner_text", selecteur))
        return "texte de la page"

    def screenshot(self, path: str, full_page: bool) -> None:
        self.captures.append((path, full_page))


class FakeContext:
    def __init__(self, page: FakePage) -> None:
        self.page = page
        self.ferme = False
        self.sessions: list[str] = []

    def new_page(self) -> FakePage:
        return self.page

    def close(self) -> None:
        self.ferme = True

    def storage_state(self, path: str) -> None:
        self.sessions.append(path)


class FakeBrowser:
    def __init__(self, context: FakeContext) -> None:
        self.context = context
        self.ferme = False
        self.options: dict[str, Any] = {}

    def new_context(self, **options: Any) -> FakeContext:
        self.options = options
        return self.context

    def close(self) -> None:
        self.ferme = True


class FakeChromium:
    def __init__(self, browser: FakeBrowser) -> None:
        self.browser = browser
        self.options: dict[str, Any] = {}

    def launch(self, **options: Any) -> FakeBrowser:
        self.options = options
        return self.browser


class FakePlaywright:
    def __init__(self, chromium: FakeChromium) -> None:
        self.chromium = chromium
        self.arrete = False

    def stop(self) -> None:
        self.arrete = True


class FakeSyncPlaywright:
    def __init__(self, playwright: FakePlaywright) -> None:
        self.playwright = playwright

    def start(self) -> FakePlaywright:
        return self.playwright


def _installer(monkeypatch: pytest.MonkeyPatch) -> tuple[FakePage, FakeContext, FakeBrowser, FakePlaywright, FakeChromium]:
    page = FakePage()
    context = FakeContext(page)
    fake_browser = FakeBrowser(context)
    chromium = FakeChromium(fake_browser)
    playwright = FakePlaywright(chromium)
    monkeypatch.setattr(
        browser, "sync_playwright", lambda: FakeSyncPlaywright(playwright)
    )
    return page, context, fake_browser, playwright, chromium


def test_navigateur_cycle_complet_avec_session(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    page, context, fake_browser, playwright, chromium = _installer(monkeypatch)
    session = tmp_path / "session.json"
    session.write_text("{}", encoding="utf-8")
    capture = tmp_path / "captures" / "page.png"

    with browser.Navigateur(
        headless=True,
        slow_mo_ms=-5,
        ignore_https_errors=True,
        stockage_session=session,
    ) as navigateur:
        assert navigateur.page is page
        navigateur.ouvrir("http://page.test", 1000)
        navigateur.remplir("#nom", "valeur", 2000)
        navigateur.cliquer("button", "Valider", 3000)
        navigateur.attendre_texte("Bravo", 4000)
        navigateur.televerser("#fichier", tmp_path / "avis.txt", 5000)
        assert navigateur.contenu() == "<html>contenu</html>"
        assert navigateur.texte() == "texte de la page"
        assert navigateur.url() == "http://page.test/final"
        navigateur.capture(capture)
        navigateur.sauvegarder_session(session)

    assert chromium.options == {"headless": True, "slow_mo": 0}
    assert fake_browser.options == {
        "viewport": {"width": 1280, "height": 900},
        "ignore_https_errors": True,
        "storage_state": str(session),
    }
    assert context.sessions == [str(session)]
    assert context.ferme is True
    assert fake_browser.ferme is True
    assert playwright.arrete is True
    assert navigateur.page is None
    assert ("goto", "http://page.test", "domcontentloaded", 1000) in page.appels
    assert ("fill", "#nom", "valeur", 2000) in page.appels
    assert ("click", "role=button|Valider", 3000) in page.appels
    assert ("wait_for", "text=Bravo", "visible", 4000) in page.appels
    assert (
        "set_input_files",
        "#fichier",
        str(tmp_path / "avis.txt"),
        5000,
    ) in page.appels
    assert page.captures == [(str(capture), True)]


def test_navigateur_sans_session_et_fermeture_minimale(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    page, context, fake_browser, playwright, _ = _installer(monkeypatch)
    session = tmp_path / "absente.json"

    navigateur = browser.Navigateur(
        headless=False,
        slow_mo_ms=10,
        ignore_https_errors=False,
        stockage_session=session,
    )
    with navigateur:
        assert fake_browser.options["storage_state"] is None
        navigateur.page = None
        with pytest.raises(RuntimeError, match="navigateur non ouvert"):
            navigateur.ouvrir("http://page.test", 1000)
        navigateur.page = page
        navigateur._context = None
        with pytest.raises(RuntimeError, match="navigateur non ouvert"):
            navigateur.sauvegarder_session(session)
        navigateur._context = context

    assert navigateur._context is None
    assert navigateur._browser is None
    assert navigateur._playwright is None
    assert context.ferme is True
    assert fake_browser.ferme is True
    assert playwright.arrete is True

    navigateur.fermer()
    assert navigateur.page is None
