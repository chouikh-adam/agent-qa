# agent-qa

Agent QA logiciel du projet n°13 : il rejoue des scénarios utilisateurs avec Playwright,
compare le résultat observé aux attentes, détecte les anomalies et produit un rapport avec
captures d'écran.

L'application cible locale est `sentiment-app` (API FastAPI + page Streamlit), utilisée en
lecture seule. Le dépôt cible n'est jamais modifié par l'agent.

À partir du TP2, l'évaluation principale porte sur :

- 500 avis réels Allociné, utilisés comme **entrées** pour vérifier le contrat de l'API et de
  l'interface, sans mesurer l'exactitude du modèle de démonstration ;
- 17 défauts documentés dans le code officiel de Sauce Demo et de The Internet ;
- 5 contrôles sains, dont 3 sur les sites externes et 2 sur `sentiment-app`.

## Démarrage

Python 3.12 est requis. Le `pip` global pointe sur Python 3.14 : toujours utiliser le
Python de l'environnement virtuel.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
.venv\Scripts\python -m playwright install chromium
.venv\Scripts\python scripts\check_setup.py
.venv\Scripts\python scripts\telecharger_donnees.py
.venv\Scripts\python -m pytest -q
```

Si Chromium 1234 est déjà présent dans `%LOCALAPPDATA%\ms-playwright`, la commande
`playwright install chromium` ne télécharge rien. Le smoke test lance lui-même `uvicorn` et
`streamlit` depuis le `.venv` de `sentiment-app`, puis arrête les deux processus.

Le téléchargement Allociné écrit le parquet complet dans `data/cache/` (ignoré par Git).
L'échantillon officiel est tiré à l'exécution (500 avis, graine `42` par défaut) et chaque
run enregistre l'URL, le code HTTP, la graine, les versions Playwright/Chromium et le SHA256.
La provenance, la licence MIT et les empreintes sont documentées dans
[`data/SOURCES.md`](data/SOURCES.md).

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
├─ agent/                  # agent, contrats Allociné et cibles externes
├─ api/                    # API FastAPI de lancement et de suivi
├─ ui/                     # interface Streamlit (TP5)
├─ scenarios/              # six scénarios JSON S1 à S6
├─ data/
│  ├─ cache/                # parquet Allociné téléchargé, ignoré par Git
│  ├─ SOURCES.md
│  └─ verite_terrain.json  # 17 défauts et 5 contrôles
├─ tests/                  # tests unitaires, données, réseau et smoke
│  └─ fixtures/            # serveur fautif local, réservé aux tests unitaires
├─ scripts/                # téléchargement, diagnostic et évaluation
├─ reports/                # rapports générés, dont metrics.json versionné
└─ docs/
   ├─ cadrage.md
   ├─ tp2-evaluation.md
   ├─ tp3-api.md
   ├─ tp4-qualite.md
   ├─ tp5-interface.md
   ├─ tp6-livraison.md
   ├─ journal.md
   └─ captures/            # captures versionnées
```

## Résultats réels

| Contrôle | Résultat |
|---|---|
| `python -m pytest -q` | `123 passed, 2 skipped, 1 warning in 70.18s` |
| `ruff check .` | `All checks passed!` |
| `mypy agent api ui` | `Success: no issues found in 18 source files` |
| Détection des défauts | `17/17` sur les 3 runs finaux, soit `100 %` |
| Faux positifs sur les contrôles | `0/5` sur les 3 runs finaux, soit `0 %` |
| Durée des 5 contrôles | runs 1-3 : `50 395 / 38 355 / 42 169 ms` |
| 95e centile des contrôles | runs 1-3 : `22 780 / 12 233 / 12 732 ms` |
| Durée de l'évaluation complète | runs 1-3 : `130 064 / 123 855 / 139 660 ms` |
| Contrat API Allociné | `500/500` réponses valides, `0` invalide |
| Distribution API observée | `390 INDETERMINE`, `87 POSITIVE`, `23 NEGATIVE` |
| Contrat UI Allociné | premier avis accepté, verdict `INDETERMINE`, confiance `55 %` |
| Capture UI Allociné | `docs/captures/tp2-allocs-ui.png` (55 339 octets) |
| Échantillon Allociné | 500 avis tirés à l'exécution, graine `42` par défaut, parquet SHA256 `0E313C31…B1E5BE5A88` |

Les trois runs finaux ont tous les mêmes verdicts : `17/17` défauts détectés, `0/5` faux
positif. Le détail complet est dans [`docs/tp2-evaluation.md`](docs/tp2-evaluation.md) et
`reports/metrics.json`.

## Évaluation TP2

```powershell
.venv\Scripts\python scripts\telecharger_donnees.py
.venv\Scripts\python scripts\evaluer_agent.py --graine 42 --taille 500
```

Le script lance `sentiment-app` sur des ports libres, exécute trois évaluations complètes,
puis vérifie les cibles réelles :

- Sauce Demo : `problem_user`, `error_user`, `visual_user` et
  `performance_glitch_user` ;
- The Internet : page Broken Images et endpoint `/slow_external` ;
- `sentiment-app` : contrat API sur 500 avis Allociné et contrat UI sur un avis.

Il écrit `reports/evaluation_run_1.json` à `reports/evaluation_run_3.json`,
`reports/evaluation.json` et le résumé versionnable `reports/metrics.json`. Les captures et
les logs sont dans `docs/captures/` et `reports/logs/`.

Le serveur `tests/fixtures/serveur_fautif.py` et ses pannes synthétiques restent réservés aux
tests unitaires : ils ne sont pas utilisés pour les métriques officielles du TP2.

## API TP3

L'API FastAPI expose `GET /health`, `POST /runs` et `GET /runs/{id}`. Seule la cible
`sentiment-app` est autorisée par liste blanche ; les runs sont exécutés en tâche de fond et
leur état reste en mémoire.

```powershell
.venv\Scripts\python -m uvicorn api.main:app --host 127.0.0.1 --port 8100
```

Documentation interactive : `http://127.0.0.1:8100/docs`. Le détail des vérifications réelles
et des erreurs `422`/`404` est dans [`docs/tp3-api.md`](docs/tp3-api.md).

## TP4 : tests, couverture et seuil relatif

```powershell
.venv\Scripts\python -m pytest --cov=agent --cov=api --cov-report=term-missing -q
.venv\Scripts\python scripts\evaluer_tp4.py
```

| Contrôle | Résultat |
|---|---|
| Suite complète | `108 passed, 2 skipped, 1 warning in 76.23s` |
| Couverture `agent/` + `api/` | `92 %` (`1053` instructions, `87` manquées) |
| `ruff check .` | `All checks passed!` |
| `mypy agent api` | `Success: no issues found in 14 source files` |
| Seuil absolu, 3 runs | `1/6` conforme par run, `5` faux positifs par run |
| Seuil relatif, 3 runs | `6/6` conformes par run, `0` faux positif |
| Durées absolues | `42 934 / 40 363 / 40 605 ms` |
| Durées relatives | `38 970 / 37 184 / 37 505 ms` |

Le seuil relatif vaut `référence saine × 3,0`, avec repli sur le seuil absolu sans
référence. La référence est le maximum de cinq mesures sur l'application saine. Les séries
brutes sont dans `reports/tp4_absolu_run_*.json`, `reports/tp4_relatif_run_*.json` et
`reports/tp4_evaluation.json`. L'analyse complète est dans
[`docs/tp4-qualite.md`](docs/tp4-qualite.md).

## TP5 : interface Streamlit

L'interface `ui/app.py` pilote l'API du TP3 : contrôle de santé, sélection des scénarios
`S1` à `S6`, lancement, rafraîchissement et lecture du rapport. Le client `ui/client.py`
utilise la bibliothèque standard et transforme les erreurs HTTP, réseau et JSON en messages
lisibles.

```powershell
.venv\Scripts\python -m uvicorn api.main:app --host 127.0.0.1 --port 8100
.venv\Scripts\python -m streamlit run ui/app.py --server.address 127.0.0.1 --server.port 8502
```

| Contrôle | Résultat |
|---|---|
| Tests `ui/` | `11 passed in 1.12s` |
| Suite complète | `119 passed, 2 skipped, 1 warning in 56.44s` |
| Couverture `agent/` + `api/` | `92 %` (`1053` instructions, `87` manquées) |
| `ruff check .` | `All checks passed!` |
| `mypy agent api ui` | `Success: no issues found in 17 source files` |
| Run réel depuis l'interface | `3/6` conformes, `3/6` anomalies de lenteur |
| Capture accueil | `docs/captures/tp5-accueil.png` (63 828 octets) |
| Capture run en cours | `docs/captures/tp5-run-en-cours.png` (72 669 octets) |
| Capture rapport | `docs/captures/tp5-rapport.png` (80 055 octets) |
| Capture API injoignable | `docs/captures/tp5-api-injoignable.png` (48 645 octets) |

Les quatre captures sont produites par Chromium headless sur les services locaux réels. Le
run observé contient trois lenteurs UI au-delà du seuil absolu de `6 000 ms`, cohérentes avec
les mesures du TP4. Le détail est dans [`docs/tp5-interface.md`](docs/tp5-interface.md).

## TP6 : packaging et livrable

Le paquet `agent-qa` version `0.6.0` expose la commande `agent-qa` avec les sous-commandes
`version`, `run` et `serve`. Les six scénarios sont installés comme fichiers de données.

```powershell
.venv\Scripts\python -m build
py -3.12 -m venv "$env:TEMP\test-install"
& "$env:TEMP\test-install\Scripts\python.exe" -m pip install dist\agent_qa-0.6.0-py3-none-any.whl
& "$env:TEMP\test-install\Scripts\agent-qa.exe" version
& "$env:TEMP\test-install\Scripts\agent-qa.exe" run --scenario S1
& "$env:TEMP\test-install\Scripts\agent-qa.exe" serve --port 8101
```

| Contrôle | Résultat |
|---|---|
| Roue | `agent_qa-0.6.0-py3-none-any.whl` (36 084 octets) |
| Archive source | `agent_qa-0.6.0.tar.gz` (50 243 octets) |
| Installation neuve | `agent-qa 0.6.0`, scénarios installés (`6` JSON) |
| `agent-qa run --scenario S1` | `S1 conforme 77 ms`, `1/1` conforme |
| `agent-qa serve` | `GET /health` renvoie la version `0.6.0` |
| Suite complète | `123 passed, 2 skipped, 1 warning in 70.18s` |
| Couverture `agent/` + `api/` | `92 %` (`1138` instructions, `93` manquées) |
| `mypy agent api ui` | `Success: no issues found in 18 source files` |

Le livrable est dans `C:\Users\user\Desktop\livrable-agent-qa\` et l'archive
`C:\Users\user\Desktop\livrable-agent-qa.zip`. Le détail est dans
[`docs/tp6-livraison.md`](docs/tp6-livraison.md).

## Données et limites

- L'échantillon Allociné est tiré à l'exécution (500 avis, graine `42` par défaut) ; il sert
  uniquement à vérifier que l'API accepte 500 entrées réelles et respecte son contrat.
- Les labels Allociné ne servent pas de vérité terrain : aucune exactitude, précision, rappel
  ou F1 n'est revendiqué pour le modèle de démonstration.
- Sauce Demo et The Internet sont des sites publics externes. Une indisponibilité est
  signalée comme telle et n'est pas remplacée par une panne synthétique.
- Les 17 défauts ne couvrent pas tout le code des deux sites ; ils ont été vérifiés sur les
  commits documentés dans `data/SOURCES.md`.
- L'évaluation utilise un seul Chromium headless, une seule machine et trois runs. Ce n'est
  pas une mesure de charge, de sécurité, d'accessibilité ni de compatibilité multi-navigateur.
- Les défauts visuels ou temporels peuvent dépendre du rendu et de la charge de la machine.
- Le seuil de durée de `120 000 ms` porte sur la somme des 5 contrôles sains, comme
  auparavant sur les scénarios nominaux. La durée de l'évaluation complète, qui inclut les 17
  défauts et le endpoint volontairement lent, est reportée séparément.
- Le seuil indicatif de 20 secondes par scénario n'est pas un critère automatisé ; le premier
  run mesure `22 780 ms` pour le contrôle UI Allociné. Ce point est reporté dans les limites.
- Le seuil UI absolu de `6 000 ms` est trop strict pour le rendu Streamlit observé au TP4 :
  il produit `5` faux positifs par run sur les scénarios sains. Le seuil relatif réduit ce
  nombre à `0`, sans modifier l'application ni les scénarios.

## Usage d'outils d'IA

Ce projet a été réalisé avec l'aide d'un assistant IA (OpenCode) pour le code, les tests et des brouillons de documentation. Les contenus ont été relus et adaptés par Adam Chouikh.

## Auteur

Adam Chouikh.
