"""Smoke test reel : lancer sentiment-app et ouvrir sa page Streamlit avec Playwright."""
import json
import os
import socket
import subprocess
import time
import urllib.request
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SENTIMENT_APP = (
    r"C:\Users\user\Desktop\dev_ia\Tp1\Tp1\sentiment-app (2)\sentiment-app"
)
TARGET = Path(os.environ.get("SENTIMENT_APP_DIR", DEFAULT_SENTIMENT_APP))
TARGET_PYTHON = TARGET / ".venv" / "Scripts" / "python.exe"
CAPTURE = ROOT / "docs" / "captures" / "tp1-smoke.png"

pytestmark = pytest.mark.skipif(
    not TARGET.is_dir() or not TARGET_PYTHON.is_file(),
    reason=f"application cible ou venv absent : {TARGET}",
)


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_http(url: str, timeout: float) -> bytes:
    fin = time.time() + timeout
    derniere_erreur = ""
    while time.time() < fin:
        try:
            with urllib.request.urlopen(url, timeout=3) as reponse:
                if reponse.status == 200:
                    return reponse.read()
        except Exception as erreur:  # noqa: BLE001 - toute erreur signifie "pas encore pret"
            derniere_erreur = str(erreur)
        time.sleep(0.5)
    raise AssertionError(f"{url} indisponible apres {timeout}s : {derniere_erreur}")


def _stop(proc: subprocess.Popen | None) -> None:
    if proc is None or proc.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
            capture_output=True,
            check=False,
        )
    else:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        pass


def test_streamlit_smoke_and_capture():
    api_port = _free_port()
    ui_port = _free_port()
    while ui_port == api_port:
        ui_port = _free_port()

    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["STREAMLIT_BROWSER_GATHER_USAGE_STATS"] = "false"
    env["API_URL"] = f"http://127.0.0.1:{api_port}"

    api_proc: subprocess.Popen | None = None
    ui_proc: subprocess.Popen | None = None
    try:
        api_proc = subprocess.Popen(
            [str(TARGET_PYTHON), "-m", "uvicorn", "api.main:app", "--port", str(api_port)],
            cwd=TARGET,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        sante = json.loads(_wait_http(f"http://127.0.0.1:{api_port}/health", timeout=60))
        assert sante["status"] == "OK", f"health inattendu : {sante}"
        assert sante["model"].startswith("tfidf-logreg"), f"modele inattendu : {sante}"

        ui_proc = subprocess.Popen(
            [
                str(TARGET_PYTHON),
                "-m",
                "streamlit",
                "run",
                "ui/app.py",
                "--server.headless",
                "true",
                "--server.port",
                str(ui_port),
                "--browser.gatherUsageStats",
                "false",
            ],
            cwd=TARGET,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        _wait_http(f"http://127.0.0.1:{ui_port}/", timeout=120)

        with sync_playwright() as playwright:
            navigateur = playwright.chromium.launch(headless=True)
            try:
                page = navigateur.new_page(viewport={"width": 1280, "height": 900})
                page.goto(
                    f"http://127.0.0.1:{ui_port}/",
                    wait_until="domcontentloaded",
                    timeout=60000,
                )
                page.get_by_text("Avis client").first.wait_for(state="visible", timeout=120000)
                page.get_by_text("API prête").first.wait_for(state="visible", timeout=30000)
                page.wait_for_timeout(1500)
                CAPTURE.parent.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=str(CAPTURE), full_page=True)
            finally:
                navigateur.close()

        assert CAPTURE.is_file(), f"capture absente : {CAPTURE}"
        assert CAPTURE.stat().st_size > 0, f"capture vide : {CAPTURE}"
    finally:
        _stop(ui_proc)
        _stop(api_proc)
