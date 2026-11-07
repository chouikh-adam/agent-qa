"""Session Playwright et captures d'ecran."""
from __future__ import annotations

from pathlib import Path
from typing import Any, cast

from playwright.sync_api import Browser, BrowserContext, Page, Playwright, sync_playwright

from agent import config


class Navigateur:
    """Session Chromium minimale utilisee par le runner."""

    def __init__(
        self,
        headless: bool | None = None,
        slow_mo_ms: int | None = None,
        ignore_https_errors: bool | None = None,
        stockage_session: Path | None = None,
    ) -> None:
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None
        self.page: Page | None = None
        self.headless = config.HEADLESS if headless is None else headless
        self.slow_mo_ms = config.SLOW_MO_MS if slow_mo_ms is None else slow_mo_ms
        self.ignore_https_errors = (
            False if ignore_https_errors is None else ignore_https_errors
        )
        self.stockage_session = stockage_session

    def __enter__(self) -> Navigateur:
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch(
            headless=self.headless, slow_mo=max(0, self.slow_mo_ms)
        )
        etat = (
            str(self.stockage_session)
            if self.stockage_session is not None and self.stockage_session.is_file()
            else None
        )
        self._context = self._browser.new_context(
            viewport={"width": 1280, "height": 900},
            ignore_https_errors=self.ignore_https_errors,
            storage_state=etat,
        )
        self.page = self._context.new_page()
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self.fermer()

    def fermer(self) -> None:
        if self._context is not None:
            self._context.close()
            self._context = None
        if self._browser is not None:
            self._browser.close()
            self._browser = None
        if self._playwright is not None:
            self._playwright.stop()
            self._playwright = None
        self.page = None

    def _page(self) -> Page:
        if self.page is None:
            raise RuntimeError("navigateur non ouvert")
        return self.page

    def ouvrir(self, url: str, timeout_ms: int) -> None:
        self._page().goto(url, wait_until="domcontentloaded", timeout=timeout_ms)

    def remplir(self, selecteur: str, valeur: str, timeout_ms: int) -> None:
        self._page().locator(selecteur).first.fill(valeur, timeout=timeout_ms)

    def cliquer(self, role: str, nom: str, timeout_ms: int) -> None:
        role_playwright = cast(Any, role)
        self._page().get_by_role(role_playwright, name=nom).first.click(timeout=timeout_ms)

    def attendre_texte(self, texte: str, timeout_ms: int) -> None:
        self._page().get_by_text(texte, exact=False).first.wait_for(
            state="visible", timeout=timeout_ms
        )

    def televerser(self, selecteur: str, chemin: Path, timeout_ms: int) -> None:
        self._page().locator(selecteur).first.set_input_files(
            str(chemin), timeout=timeout_ms
        )

    def contenu(self) -> str:
        return self._page().content()

    def texte(self) -> str:
        return self._page().inner_text("body")

    def url(self) -> str:
        return self._page().url

    def sauvegarder_session(self, chemin: Path) -> None:
        if self._context is None:
            raise RuntimeError("navigateur non ouvert")
        chemin.parent.mkdir(parents=True, exist_ok=True)
        self._context.storage_state(path=str(chemin))

    def capture(self, chemin: Path) -> None:
        chemin.parent.mkdir(parents=True, exist_ok=True)
        self._page().screenshot(path=str(chemin), full_page=True)
