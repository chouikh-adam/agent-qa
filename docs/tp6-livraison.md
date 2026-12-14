# TP6 : packaging, commande `agent-qa` et livrable
> Document rédigé avec l'aide d'un assistant IA (OpenCode) et relu par Adam Chouikh.


**Projet** : n°13, module « Développement et déploiement d'applications intelligentes ».
**Auteur** : Adam Chouikh.
**Statut du document** : version remise pour évaluation.
**Date des mesures** : 2026-11-07.


> **Archive TP6.** Les mesures de ce document décrivent la version `0.6.0` et le tag
> `v0.6.0`. La livraison finale `1.0.0` est décrite dans le README et le journal (Phase 8).

## Objectif

Le TP6 transforme le dépôt en paquet Python installable et fournit une commande unique
`agent-qa`. Le livrable contient la roue, l'archive source, les scénarios, la documentation
et les instructions d'installation.

La version est `0.6.0`, en cohérence avec le tag Git `v0.6.0`.

## Paquet Python

`pyproject.toml` déclare :

- les dépendances d'exécution : FastAPI, Playwright, pyarrow, Streamlit et Uvicorn ;
- les dépendances de développement dans l'extra `dev` ;
- le point d'entrée `agent-qa = "agent.cli:main"` ;
- les paquets `agent`, `api` et `ui` ;
- les six scénarios comme fichiers de données installés dans `scenarios/`.

`agent/__init__.py` expose `__version__ = "0.6.0"`.

## Commande `agent-qa`

```text
usage: agent-qa [-h] [--version] {version,run,serve} ...
```

- `agent-qa version` affiche la version installée ;
- `agent-qa run` exécute un ou plusieurs scénarios et écrit un rapport JSON ;
- `agent-qa serve` démarre l'API FastAPI de l'agent.

Le mode `run` accepte `--scenario`, `--dossier-scenarios`, `--api-url`, `--ui-url`,
`--dossier-cible`, `--sortie`, `--captures-dir` et les options du seuil relatif.

## Construction réelle

Commande exécutée :

```powershell
.venv\Scripts\python -m build
```

Sortie réelle :

```text
Successfully built agent_qa-0.6.0.tar.gz and agent_qa-0.6.0-py3-none-any.whl
```

| Fichier | Taille |
|---|---:|
| `dist/agent_qa-0.6.0-py3-none-any.whl` | 36 084 octets |
| `dist/agent_qa-0.6.0.tar.gz` | 50 243 octets |

La roue contient `agent/`, `api/`, `ui/`, les métadonnées et les six fichiers de
`scenarios/`.

## Test de la roue dans un environnement neuf

Commandes exécutées :

```powershell
py -3.12 -m venv "$env:TEMP\test-install"
& "$env:TEMP\test-install\Scripts\python.exe" -m pip install dist\agent_qa-0.6.0-py3-none-any.whl
& "$env:TEMP\test-install\Scripts\agent-qa.exe" version
```

Sortie réelle :

```text
agent-qa 0.6.0
```

Le paquet installé retrouve ses scénarios dans
`C:\Users\user\AppData\Local\Temp\test-install\scenarios` : `6` fichiers JSON.

### Exécution réelle depuis la roue

L'API de `sentiment-app` a été démarrée sur le port `8000`, puis :

```powershell
& "$env:TEMP\test-install\Scripts\agent-qa.exe" run --scenario S1 --sortie "$env:TEMP\test-install\rapport-s1.json"
```

Sortie réelle :

```text
S1 conforme 77 ms (0 anomalie(s))
Resultat : 1/1 conformes
Rapport : C:\Users\user\AppData\Local\Temp\test-install\rapport-s1.json
```

Le rapport contient `status=OK` et `model=tfidf-logreg`. Seul `S1` a été rejoué depuis la
roue ; les six scénarios sont couverts par la suite du dépôt et par les captures TP5.

### Serveur depuis la roue

```powershell
& "$env:TEMP\test-install\Scripts\agent-qa.exe" serve --host 127.0.0.1 --port 8101
```

Réponse réelle de `GET /health` :

```json
{"status":"ok","version":"0.6.0","cibles":["sentiment-app"],"horodatage":"2026-11-07T16:34:17+00:00"}
```

## Qualité finale

```powershell
.venv\Scripts\python -m pytest --cov=agent --cov=api --cov-report=term-missing -q
.venv\Scripts\ruff check .
.venv\Scripts\mypy agent api ui
.venv\Scripts\pre-commit run --all-files
```

| Contrôle | Résultat |
|---|---|
| Suite complète | `123 passed, 2 skipped, 1 warning in 70.18s` |
| Couverture `agent/` + `api/` | `92 %` (`1138` instructions, `93` manquées) — valeur historique au TP6 ; valeur actuelle : `91,07 %` (`2854` instructions, `255` manquées) |
| Couverture `agent/cli.py` | `95 %` |
| `ruff check .` | `All checks passed!` |
| `mypy agent api ui` | `Success: no issues found in 18 source files` |
| Tests de la CLI | `4 passed in 2.42s` |

## Contenu du livrable

Dossier : `C:\Users\user\Desktop\livrable-agent-qa\`.

```text
livrable-agent-qa/
├─ README.md
├─ pyproject.toml
├─ requirements.txt
├─ requirements-dev.txt
├─ pytest.ini
├─ .editorconfig
├─ .gitignore
├─ .pre-commit-config.yaml
├─ agent_qa-0.6.0-py3-none-any.whl
├─ agent_qa-0.6.0.tar.gz
├─ .github/workflows/ci.yml
├─ agent/
├─ api/
├─ ui/
├─ tests/
├─ scripts/
├─ data/
├─ scenarios/
└─ docs/
   ├─ cadrage.md
   ├─ tp2-evaluation.md
   ├─ tp3-api.md
   ├─ tp4-qualite.md
   ├─ tp5-interface.md
   ├─ tp6-livraison.md
   ├─ journal.md
   └─ captures/
```

Le dossier ne contient ni `.venv`, ni `.env`, ni les rapports générés dans `reports/`,
ni le cache parquet de `data/cache/`.

## Installation du livrable

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install agent_qa-0.6.0-py3-none-any.whl
.venv\Scripts\python -m playwright install chromium
.venv\Scripts\agent-qa.exe version
```

L'application cible reste nécessaire pour les scénarios UI. Son chemin peut être remplacé
par `--dossier-cible` ou par `SENTIMENT_APP_DIR`.

## Limites

- La roue ne contient pas Chromium ; `playwright install chromium` reste une étape
  obligatoire.
- Le chemin par défaut de `sentiment-app` est propre à la machine de développement ; il est
  surchargeable.
- Seul `S1` a été rejoué depuis l'environnement installé. Les scénarios UI dépendent de
  l'application cible et n'ont pas été rejoués depuis la roue.
- L'API conserve les runs en mémoire et n'ajoute ni authentification ni persistance.
- Le livrable est testé sous Windows avec Python 3.12 ; aucune garantie multi-plateforme
  n'est fournie.
