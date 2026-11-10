#!/usr/bin/env python
"""Diagnostic de l'environnement du TP1.

Usage : python scripts/check_setup.py
Affiche une ligne par verification (OK / ATTENTION / ERREUR) et un code de sortie
non nul si une verification bloquante echoue.
"""
from __future__ import annotations

import importlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SENTIMENT_APP = (
    r"C:\Users\user\Desktop\dev_ia\Tp1\Tp1\sentiment-app (2)\sentiment-app"
)
SENTIMENT_APP = Path(os.environ.get("SENTIMENT_APP_DIR", DEFAULT_SENTIMENT_APP))
MS_PLAYWRIGHT = Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright"
CHROME = MS_PLAYWRIGHT / "chromium-1234" / "chrome-win64" / "chrome.exe"

REQUIRED_DIRS = ["agent", "tests", "scripts", "docs", "docs/captures", "reports"]
REQUIRED_FILES = [
    ".gitignore",
    ".editorconfig",
    "README.md",
    "requirements.txt",
    "requirements-dev.txt",
    "pyproject.toml",
    "pytest.ini",
    ".pre-commit-config.yaml",
    "docs/cadrage.md",
]
RUBRIQUES_CADRAGE = (
    "### Problème",
    "### Utilisateurs",
    "### Application cible",
    "### Approche retenue",
    "### Justification",
    "### Périmètre",
    "### Risques",
    "### Scénarios",
    "### Données d'entrée",
    "### Données de sortie",
    "### Critères d'acceptation",
    "### Taux de détection des défauts documentés",
    "### Taux de faux positifs",
    "### Durée d'exécution",
    "### Seuils d'acceptation",
    "### Méthode de mesure",
)
CORE_PACKAGES = {"playwright": "playwright", "pytest": "pytest"}

errors = 0
warnings = 0


def ok(msg: str) -> None:
    print(f"  OK         {msg}")


def warn(msg: str) -> None:
    global warnings
    warnings += 1
    print(f"  ATTENTION  {msg}")


def err(msg: str) -> None:
    global errors
    errors += 1
    print(f"  ERREUR     {msg}")


def check_python() -> None:
    print("Python")
    v = sys.version_info
    if (v.major, v.minor) == (3, 12):
        ok(f"version {v.major}.{v.minor}.{v.micro}")
    else:
        err(f"version {v.major}.{v.minor} : Python 3.12 attendu")
    if sys.prefix != getattr(sys, "base_prefix", sys.prefix):
        ok(f"environnement virtuel actif ({sys.prefix})")
    else:
        err("aucun environnement virtuel actif : .venv\\Scripts\\Activate.ps1")


def check_packages() -> None:
    print("Paquets")
    for module, pip_name in CORE_PACKAGES.items():
        try:
            paquet = importlib.import_module(module)
            version = getattr(paquet, "__version__", "")
            ok(f"{pip_name} {version}")
        except ImportError:
            err(f"{pip_name} absent : .venv\\Scripts\\python -m pip install -r requirements.txt")
    try:
        importlib.import_module("pytest_playwright")
        ok("pytest-playwright installe")
    except ImportError:
        err("pytest-playwright absent : .venv\\Scripts\\python -m pip install -r requirements.txt")


def check_browser() -> None:
    print("Navigateur Playwright")
    if CHROME.is_file():
        ok(f"Chromium 1234 present : {CHROME}")
    else:
        err(
            "Chromium 1234 absent : .venv\\Scripts\\python -m playwright install chromium"
        )


def check_structure() -> None:
    print("Structure du depot")
    for dossier in REQUIRED_DIRS:
        (ok if (ROOT / dossier).is_dir() else err)(f"dossier {dossier}/")
    for fichier in REQUIRED_FILES:
        (ok if (ROOT / fichier).is_file() else err)(f"fichier {fichier}")
    workflow = ROOT / ".github" / "workflows" / "ci.yml"
    (ok if workflow.is_file() else warn)("fichier .github/workflows/ci.yml")
    (ok if (ROOT / "agent" / "__init__.py").is_file() else err)("paquet agent/__init__.py")
    (ok if (ROOT / "tests" / "__init__.py").is_file() else err)("paquet tests/__init__.py")


def check_cadrage() -> None:
    print("Cadrage")
    chemin = ROOT / "docs" / "cadrage.md"
    if not chemin.is_file():
        err("docs/cadrage.md absent")
        return
    texte = chemin.read_text(encoding="utf-8")
    fiches = sum(1 for i in range(1, 4) if f"## Fiche {i}" in texte)
    if fiches == 3:
        ok("3 fiches presentes")
    else:
        err(f"{fiches} fiche(s) presente(s), 3 attendues")
    manquantes = [titre for titre in RUBRIQUES_CADRAGE if titre not in texte]
    if manquantes:
        warn("rubriques absentes : " + ", ".join(manquantes))
    else:
        ok(f"{len(RUBRIQUES_CADRAGE)} rubriques attendues presentes")


def check_git() -> None:
    print("Git")
    if shutil.which("git") is None:
        err("git introuvable dans le PATH")
        return
    if not (ROOT / ".git").exists():
        err("ce dossier n'est pas un depot Git : git init")
        return
    ok("depot Git detecte")
    suivi = subprocess.run(
        ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=False
    ).stdout
    if ".venv/" in suivi:
        err(".venv/ est suivi par Git : git rm -r --cached .venv")
    else:
        ok(".venv/ n'est pas suivi par Git")


def check_target() -> None:
    print("Application cible")
    if not SENTIMENT_APP.is_dir():
        warn(f"application cible absente : {SENTIMENT_APP}")
        return
    ok(f"application cible trouvee : {SENTIMENT_APP}")
    for fichier in ["api/main.py", "ui/app.py", "models/sentiment.joblib"]:
        (ok if (SENTIMENT_APP / fichier).is_file() else warn)(f"cible : {fichier}")


def main() -> int:
    print(f"Diagnostic TP1 dans {ROOT}\n")
    check_python()
    check_packages()
    check_browser()
    check_structure()
    check_cadrage()
    check_git()
    check_target()
    print(f"\nResultat : {errors} erreur(s), {warnings} avertissement(s)")
    if errors:
        print("Corriger les erreurs avant de continuer.")
    elif warnings:
        print("Environnement utilisable ; traiter les avertissements avant la fin du TP.")
    else:
        print("Tout est en place.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
