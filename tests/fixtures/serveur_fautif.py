"""Serveur local fautif pour mesurer la detection de l'agent (TP2).

Il ne modifie jamais sentiment-app : il simule les pannes du contrat de test.
"""
from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, cast

PANNES = (
    "http_500_health",
    "http_500_positive",
    "http_500_negative",
    "http_500_abstention",
    "http_500_lot",
    "page_cassee",
    "selecteur_absent",
    "mauvais_label_positive",
    "mauvais_label_negative",
    "json_invalide_positive",
    "score_limite_haut",
    "health_modele_absent",
    "lot_resume_incomplet",
    "lenteur_api",
    "lenteur_ui",
)

PAGE_ERREUR = "<!doctype html><html><body><h1>Erreur HTTP 500</h1></body></html>"
PAGE_CASSEE = (
    "<!doctype html><html><body>"
    "<h1>Page temporairement indisponible</h1>"
    "</body></html>"
)
PAGE_REPONSE_INVALIDE = (
    "<!doctype html><html><body><h1>Réponse invalide</h1></body></html>"
)
PAGE_LOT_INCOMPLET = (
    "<!doctype html><html><body>"
    "<h1>Analyse de sentiment des avis</h1>"
    '<label for="avis">Avis client</label>'
    '<textarea id="avis"></textarea>'
    '<div role="tablist">'
    '<button type="button" role="tab">Un fichier d\'avis</button>'
    "</div>"
    '<input type="file" aria-label="Fichier CSV">'
    '<div role="status"><h2>INDETERMINE</h2></div>'
    "</body></html>"
)


def _page(resultat: str, score: str, avec_resultat: bool = True) -> str:
    bloc = (
        f'<div role="status"><h2>{resultat}</h2><p>{score}</p></div>'
        if avec_resultat
        else ""
    )
    return (
        "<!doctype html><html><body>"
        "<h1>Analyse de sentiment des avis</h1>"
        '<label for="avis">Avis client</label>'
        '<textarea id="avis"></textarea>'
        '<button type="button">Analyser</button>'
        f"{bloc}"
        "</body></html>"
    )


def page_pour_panne(panne: str) -> str:
    if panne == "page_cassee":
        return PAGE_CASSEE
    if panne.startswith("http_500"):
        return PAGE_ERREUR
    if panne == "json_invalide_positive":
        return PAGE_REPONSE_INVALIDE
    if panne == "score_limite_haut":
        return _page("Avis positif", "91%")
    if panne == "lot_resume_incomplet":
        return PAGE_LOT_INCOMPLET
    if panne == "selecteur_absent":
        return _page("", "", avec_resultat=False)
    if panne == "mauvais_label_positive":
        return _page("Avis négatif", "75%")
    if panne == "mauvais_label_negative":
        return _page("Avis positif", "78%")
    return _page("Avis positif", "78%")


def reponse_api(panne: str, texte: str) -> dict[str, Any]:
    if panne == "mauvais_label_positive":
        return {"label": "NEGATIVE", "score": 0.7465, "text": texte[:100]}
    if panne == "mauvais_label_negative":
        return {"label": "POSITIVE", "score": 0.777, "text": texte[:100]}
    return {"label": "POSITIVE", "score": 0.777, "text": texte[:100]}


class _Handler(BaseHTTPRequestHandler):
    panne = ""

    def log_message(self, format: str, *args: object) -> None:
        return

    def _envoyer(self, code: int, corps: str, type_contenu: str) -> None:
        donnees = corps.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", type_contenu)
        self.send_header("Content-Length", str(len(donnees)))
        self.end_headers()
        self.wfile.write(donnees)

    def _json(self, code: int, data: dict[str, Any]) -> None:
        self._envoyer(
            code,
            json.dumps(data, ensure_ascii=False),
            "application/json; charset=utf-8",
        )

    def do_GET(self) -> None:
        if self.path.rstrip("/") == "/health":
            if self.panne == "http_500_health":
                self._json(500, {"detail": "panne simulee"})
                return
            if self.panne == "health_modele_absent":
                self._json(200, {"status": "OK"})
                return
            if self.panne == "lenteur_api":
                time.sleep(3)
            self._json(
                200,
                {
                    "status": "OK",
                    "model": "tfidf-logreg (TP2, models/sentiment.joblib)",
                },
            )
            return
        if self.path in {"/", "/index.html"}:
            if self.panne == "lenteur_ui":
                time.sleep(7)
            self._envoyer(200, page_pour_panne(self.panne), "text/html; charset=utf-8")
            return
        self._json(404, {"detail": "introuvable"})

    def do_POST(self) -> None:
        if self.path.rstrip("/") != "/predict":
            self._json(404, {"detail": "introuvable"})
            return
        longueur = int(self.headers.get("Content-Length", "0"))
        corps = self.rfile.read(longueur) if longueur else b"{}"
        try:
            charge: Any = json.loads(corps)
        except json.JSONDecodeError:
            self._json(422, {"detail": "JSON invalide"})
            return
        texte = str(charge.get("text", "")) if isinstance(charge, dict) else ""
        if self.panne.startswith("http_500"):
            self._json(500, {"detail": "panne simulee"})
            return
        if self.panne == "lenteur_api":
            time.sleep(3)
        if self.panne == "json_invalide_positive":
            self._envoyer(200, "pas un json", "text/plain; charset=utf-8")
            return
        self._json(200, reponse_api(self.panne, texte))


class _Serveur(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class ServeurFautif:
    """Serveur fautif sur un port libre, utilisable comme context manager."""

    def __init__(self, panne: str) -> None:
        if panne not in PANNES:
            raise ValueError(f"panne inconnue : {panne}")
        handler = cast(type[_Handler], type("Handler", (_Handler,), {"panne": panne}))
        self._httpd = _Serveur(("127.0.0.1", 0), handler)
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)

    @property
    def url(self) -> str:
        hote, port = self._httpd.server_address[:2]
        return f"http://{str(hote)}:{int(port)}"

    def demarrer(self) -> str:
        self._thread.start()
        return self.url

    def arreter(self) -> None:
        self._httpd.shutdown()
        self._httpd.server_close()
        self._thread.join(timeout=5)

    def __enter__(self) -> ServeurFautif:
        self.demarrer()
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self.arreter()
