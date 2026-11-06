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
├─ scenarios/              # six scénarios JSON S1 à S6
├─ tests/                  # cadrage, environnement, smoke et tests TP2
│  └─ fixtures/            # serveur fautif local
├─ scripts/                # diagnostic et évaluation
├─ reports/                # rapports générés, dont metrics.json versionné
└─ docs/
   ├─ cadrage.md
   ├─ tp2-evaluation.md
   ├─ journal.md
   └─ captures/            # captures versionnées
```

## Résultats

| Contrôle | Résultat réel |
|---|---|
| `python -m pytest -q` | `44 passed in 79.62s` |
| `ruff check .` | `All checks passed!` |
| `mypy agent` | `Success: no issues found in 7 source files` |
| Playwright | 1.62.0, Chromium 1234 déjà présent |
| Smoke Streamlit | inclus dans les 44 tests |
| Capture smoke | `docs/captures/tp1-smoke.png` (25 094 octets) |
| Évaluation TP2 | `15/15` pannes détectées ; `0/18` faux positifs runs 1-2, `9/18` run 3 |
| Durée TP2 | runs 1-2 : `14 441 / 13 612 ms`, p95 `3 680 / 3 571 ms` ; run 3 : `33 522 ms`, p95 `10 408 ms` |

## Évaluation TP2

```powershell
.venv\Scripts\python scripts\evaluer_agent.py
```

Le script lance `sentiment-app` sur des ports libres, rejoue les six scénarios trois fois,
injecte quinze pannes avec `tests/fixtures/serveur_fautif.py` et écrit
`reports/evaluation.json` ainsi que `reports/metrics.json`. Trois évaluations complètes ont
été lancées de suite ; le run 3 échoue le critère de faux positifs sous charge (9/18) et est
reporté tel quel. Le détail est dans [`docs/tp2-evaluation.md`](docs/tp2-evaluation.md).

## Usage d'outils d'IA

Ce projet a été réalisé avec l'aide d'un assistant IA (OpenCode) pour le code, les tests et des brouillons de documentation. Les contenus ont été relus et adaptés par Adam Chouikh.

## Auteur

Adam Chouikh.
