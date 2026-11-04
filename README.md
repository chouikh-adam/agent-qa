# agent-qa

Agent QA logiciel du projet n°13 : il rejoue des scénarios utilisateurs avec Playwright,
compare le résultat observé aux attentes, détecte les anomalies et produit un rapport avec
captures d'écran.

L'application cible est `sentiment-app` (API FastAPI + page Streamlit), utilisée en lecture
seule. Le dépôt cible n'est jamais modifié par l'agent.

## Démarrage

Python 3.12 est requis. Le `pip` global pointe sur Python 3.14 : toujours utiliser le
Python de l'environnement virtuel.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
.venv\Scripts\python -m playwright install chromium
.venv\Scripts\python scripts\check_setup.py
.venv\Scripts\python -m pytest -q
```

Si Chromium 1234 est déjà présent dans `%LOCALAPPDATA%\ms-playwright`, la commande
`playwright install chromium` ne télécharge rien. Le smoke test lance lui-même `uvicorn` et
`streamlit` depuis le `.venv` de `sentiment-app`, puis arrête les deux processus.

## Structure

```text
agent-qa/
├─ .github/workflows/ci.yml
├─ .gitignore
├─ .editorconfig
├─ .pre-commit-config.yaml
├─ README.md
├─ requirements.txt
├─ requirements-dev.txt
├─ pyproject.toml
├─ pytest.ini
├─ agent/                  # code de l'agent (TP2 à TP6)
├─ tests/                  # cadrage, environnement, smoke et tests suivants
├─ scripts/                # diagnostic et évaluation
├─ reports/                # rapports générés, ignorés par Git
└─ docs/
   ├─ cadrage.md
   ├─ journal.md
   └─ captures/            # captures versionnées
```

## Résultats

| Contrôle | Résultat réel |
|---|---|
| `python -m pytest -q` | `20 passed in 9.61s` |
| `ruff check .` | `All checks passed!` |
| `mypy agent` | `Success: no issues found in 1 source file` |
| Playwright | 1.62.0, Chromium 1234 déjà présent |
| Smoke Streamlit | `1 passed in 9.75s` |
| Capture smoke | `docs/captures/tp1-smoke.png` (25 094 octets) |

## Usage d'outils d'IA

Ce projet a été réalisé avec l'aide d'un assistant IA (OpenCode) pour le code, les tests et des brouillons de documentation. Les contenus ont été relus et adaptés par Adam Chouikh.

## Auteur

Adam Chouikh.
