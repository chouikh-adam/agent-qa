"""Resolution de selecteurs avec replis et avertissement d'interface modifiee."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from playwright.sync_api import Locator, Page

EtatAttente = Literal["attached", "visible"]


class TousSelecteursAbsents(RuntimeError):
    """Aucun selecteur de la liste de repli n'a ete trouve."""

    def __init__(self, candidats: tuple[str, ...]) -> None:
        super().__init__("aucun selecteur disponible : " + ", ".join(candidats))
        self.candidats = candidats


@dataclass(frozen=True)
class SelecteurResolu:
    locator: Locator
    candidat: str
    rang: int
    avertissement: dict[str, str] | None

    @property
    def fallback_utilise(self) -> bool:
        return self.rang > 0


def _echapper_attribut(valeur: str) -> str:
    return valeur.replace("\\", "\\\\").replace('"', '\\"')


def _locator(page: Page, candidat: str) -> Locator:
    if candidat.startswith("css="):
        return page.locator(candidat[4:])
    if candidat.startswith("id="):
        return page.locator(f'[id="{_echapper_attribut(candidat[3:])}"]')
    if candidat.startswith("data-testid="):
        return page.locator(
            f'[data-testid="{_echapper_attribut(candidat[12:])}"]'
        )
    if candidat.startswith("aria="):
        return page.locator(f'[aria-label="{_echapper_attribut(candidat[5:])}"]')
    if candidat.startswith("role="):
        valeur = candidat[5:]
        if "|" not in valeur:
            return page.get_by_role(valeur)  # type: ignore[arg-type]
        role, nom = valeur.split("|", 1)
        return page.get_by_role(role, name=nom)  # type: ignore[arg-type]
    if candidat.startswith("text="):
        return page.get_by_text(candidat[5:], exact=False)
    return page.locator(candidat)


def resoudre(
    page: Page,
    candidats: tuple[str, ...],
    timeout_ms: int,
    etat: EtatAttente = "visible",
) -> SelecteurResolu:
    """Essaie chaque candidat dans l'ordre, du principal vers les replis."""
    if not candidats:
        raise TousSelecteursAbsents(candidats)
    par_candidat = max(500, min(2000, timeout_ms // len(candidats)))
    for rang, candidat in enumerate(candidats):
        try:
            locator = _locator(page, candidat)
            locator.first.wait_for(state=etat, timeout=par_candidat)
        except Exception:  # noqa: BLE001 - chaque candidat doit pouvoir echouer
            continue
        avertissement = None
        if rang > 0:
            avertissement = {
                "type": "interface_modifiee",
                "message": (
                    "selecteur principal absent ; repli utilise "
                    f"{candidat!r} (rang {rang + 1}/{len(candidats)})"
                ),
                "selecteur_utilise": candidat,
                "selecteur_principal": candidats[0],
                "rang": str(rang + 1),
            }
        return SelecteurResolu(locator, candidat, rang, avertissement)
    raise TousSelecteursAbsents(candidats)


def remplir(
    page: Page,
    candidats: tuple[str, ...],
    valeur: str,
    timeout_ms: int,
) -> SelecteurResolu:
    resolu = resoudre(page, candidats, timeout_ms, etat="visible")
    resolu.locator.first.fill(valeur, timeout=timeout_ms)
    return resolu


def cliquer(
    page: Page,
    candidats: tuple[str, ...],
    timeout_ms: int,
) -> SelecteurResolu:
    resolu = resoudre(page, candidats, timeout_ms, etat="visible")
    resolu.locator.first.click(timeout=timeout_ms)
    return resolu


def choisir(
    page: Page,
    candidats: tuple[str, ...],
    valeur: str,
    timeout_ms: int,
) -> SelecteurResolu:
    resolu = resoudre(page, candidats, timeout_ms, etat="visible")
    resolu.locator.first.select_option(valeur, timeout=timeout_ms)
    return resolu


def televerser(
    page: Page,
    candidats: tuple[str, ...],
    chemin: str,
    timeout_ms: int,
) -> SelecteurResolu:
    resolu = resoudre(page, candidats, timeout_ms, etat="attached")
    resolu.locator.first.set_input_files(chemin, timeout=timeout_ms)
    return resolu


def nombre(page: Page, candidats: tuple[str, ...], timeout_ms: int) -> SelecteurResolu:
    resolu = resoudre(page, candidats, timeout_ms, etat="attached")
    return resolu


def texte(page: Page, candidats: tuple[str, ...], timeout_ms: int) -> tuple[str, SelecteurResolu]:
    resolu = resoudre(page, candidats, timeout_ms, etat="visible")
    return resolu.locator.first.inner_text(timeout=timeout_ms), resolu
