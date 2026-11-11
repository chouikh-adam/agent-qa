"""Test d'integration de l'explorateur sur une page locale, sans Internet."""
from __future__ import annotations

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from agent import checks, explorateur


class _Handler(BaseHTTPRequestHandler):
    pages = {
        "/": (
            "<html><head><title>Local</title></head><body>"
            '<a href="/a">A</a>'
            '<a href="/b">B</a>'
            '<a href="/dead">Mort</a>'
            '<a href="https://externe.test/">Externe</a>'
            '<img src="/absente.png">'
            '<form action="/envoyer" method="post"><input name="x"></form>'
            "</body></html>"
        ),
        "/a": "<html><head><title>A</title></head><body>Page A</body></html>",
        "/b": "<html><head><title>B</title></head><body>Page B</body></html>",
        "/telechargements": (
            "<html><head><title>Telechargements</title></head><body>"
            '<a href="/fichier">Fichier</a>'
            '<a href="/apres">Apres</a>'
            "</body></html>"
        ),
        "/apres": "<html><head><title>Apres</title></head><body>Suite</body></html>",
        "/robots.txt": "User-agent: *\nAllow: /\n",
    }

    def do_GET(self) -> None:  # noqa: N802 - API http.server
        if self.path == "/fichier":
            self._repondre_fichier()
            return
        self._repondre()

    def do_HEAD(self) -> None:  # noqa: N802 - API http.server
        if self.path == "/fichier":
            self._repondre_fichier(entete_seulement=True)
            return
        self._repondre(entete_seulement=True)

    def _repondre_fichier(self, entete_seulement: bool = False) -> None:
        corps = b"contenu telechargeable"
        self.send_response(200)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Disposition", 'attachment; filename="fichier.txt"')
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        if not entete_seulement:
            self.wfile.write(corps)

    def _repondre(self, entete_seulement: bool = False) -> None:
        contenu = self.pages.get(self.path)
        if contenu is None:
            self.send_error(404)
            return
        corps = contenu.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        if not entete_seulement:
            self.wfile.write(corps)

    def log_message(self, *_: object) -> None:
        return


def test_exploration_locale_reelle(tmp_path: Path) -> None:
    serveur = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    fil = threading.Thread(target=serveur.serve_forever, daemon=True)
    fil.start()
    try:
        port = serveur.server_address[1]
        url = f"http://127.0.0.1:{port}/"
        resultat = explorateur.explorer(
            url,
            explorateur.OptionsExploration(
                profondeur=1,
                max_pages=3,
                timeout_ms=15000,
                delai_s=0,
                max_liens_par_page=5,
                delai_liens_s=0,
                captures_dir=tmp_path / "captures",
            ),
        )
    finally:
        serveur.shutdown()
        serveur.server_close()

    assert [page.url for page in resultat.pages] == [
        url,
        f"http://127.0.0.1:{port}/a",
        f"http://127.0.0.1:{port}/b",
    ]
    assert resultat.preuve.methode == "liste_blanche"
    accueil = resultat.pages[0]
    assert accueil.statut == 200
    assert accueil.titre == "Local"
    assert accueil.formulaires == [
        {"action": "/envoyer", "methode": "post", "champs": 1}
    ]
    assert any(
        anomalie.type == checks.ERREUR_HTTP and "lien mort" in anomalie.message
        for anomalie in accueil.anomalies
    )
    assert any("absente.png" in image for image in accueil.images_sans_alt)
    assert resultat.pages_non_explorees
    assert len(list((tmp_path / "captures").glob("page-*.png"))) == 3


def test_exploration_ignore_telechargement_et_continue(tmp_path: Path) -> None:
    serveur = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    fil = threading.Thread(target=serveur.serve_forever, daemon=True)
    fil.start()
    try:
        port = serveur.server_address[1]
        url = f"http://127.0.0.1:{port}/telechargements"
        resultat = explorateur.explorer(
            url,
            explorateur.OptionsExploration(
                profondeur=1,
                max_pages=5,
                timeout_ms=15000,
                delai_s=0,
                max_liens_par_page=5,
                delai_liens_s=0,
                captures_dir=tmp_path / "captures",
            ),
        )
    finally:
        serveur.shutdown()
        serveur.server_close()

    assert [page.url for page in resultat.pages] == [
        url,
        f"http://127.0.0.1:{port}/apres",
    ]
    assert resultat.ressources_non_explorees == [
        {
            "url": f"http://127.0.0.1:{port}/fichier",
            "raison": "ressource téléchargeable, non explorée",
        }
    ]
    assert resultat.erreurs_navigation == []
    assert resultat.interruption is None
