# agent-qa
> Document rédigé avec l'aide d'un assistant IA (OpenCode) et relu par Adam Chouikh.


Agent QA logiciel générique : il rejoue des scénarios utilisateurs avec Playwright, vérifie
des contrats API, détecte les anomalies, prend des captures d'écran et produit des rapports
JSON, Markdown, HTML et PDF.

L'outil ne modifie pas les applications cibles. Il travaille en lecture seule sur des sites
publics de démonstration, une application locale ou toute cible décrite par un fichier JSON.

Version livrée : `1.2.0`. Elle ajoute l'export PDF des rapports et des explorations à la
version `1.1.1`.

Fiche de cadrage du projet : [`Chouikh_Projet13.md`](Chouikh_Projet13.md).

Ce README décrit l'outil générique ; les documents de
suivi pédagogique TP1 à TP6 restent disponibles dans [`docs/`](docs/).

## Fonctionnalités

- Scénarios API et UI déclaratifs, validés par schéma JSON.
- Sélecteurs nommés avec plusieurs replis, pour résister aux changements d'interface.
- Authentification par formulaire et secrets fournis uniquement par variables d'environnement.
- Mesure des durées, seuils absolus ou relatifs, détection des lenteurs.
- Captures d'écran, rapports JSON/Markdown/HTML/PDF et historique consultable.
- API FastAPI de lancement et de suivi, interface Streamlit de lecture.
- Générateur de scénarios depuis une spécification Markdown.
- Explorateur de sites autorisés, en lecture seule, avec rapports et captures par page.

## Prérequis

- Python 3.12.
- Chromium installé par Playwright.
- PowerShell 5.1 ou supérieur pour les scripts de démonstration.
- Pour la cible locale `sentiment-app` : son propre environnement Python et ses services
  FastAPI/Streamlit. Le chemin par défaut est surchargeable avec `SENTIMENT_APP_DIR`.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
.venv\Scripts\python -m playwright install chromium
.venv\Scripts\python scripts\check_setup.py
```

## Démarrage rapide

Lister les cibles livrées :

```powershell
.venv\Scripts\agent-qa.exe run --liste-cibles
```

Exécuter tous les scénarios d'une cible :

```powershell
.venv\Scripts\agent-qa.exe run --cible sauce-demo --sortie reports\sauce-demo.json
```

Exécuter un scénario précis et choisir le dossier des captures :

```powershell
.venv\Scripts\agent-qa.exe run --cible the-internet --scenario TI1 --captures-dir reports\captures
```

Pour `sentiment-app`, démarrer ses services puis passer leurs URL :

```powershell
.venv\Scripts\agent-qa.exe run --cible sentiment-app `
  --api-url http://127.0.0.1:8000 `
  --ui-url http://127.0.0.1:8501
```

Les identifiants de Sauce Demo sont lus dans `SAUCE_USER` et `SAUCE_PASSWORD`. Aucun secret
n'est stocké dans le dépôt.

## Explorer un site

L'explorateur peut tester un site public que vous possédez ou etes autorise a tester.
Les domaines non preconfigures demandent une preuve de controle. Il respecte `robots.txt`,
ne soumet aucun formulaire et écrit un rapport JSON, Markdown, HTML et PDF :

```powershell
.venv\Scripts\agent-qa.exe explorer https://the-internet.herokuapp.com/ `
  --profondeur 2 --max-pages 20 --sortie reports\explo\the-internet
```

Le rapport et les captures sont écrits dans `reports/explo/the-internet/`. La même fonction
est disponible par `POST /explorations` et dans l'onglet Streamlit « Explorer un site », où
l'utilisateur saisit son URL et ses critères de vérification. Les règles, les limites et les
résultats réels sont dans
[`docs/explorateur.md`](docs/explorateur.md).

![Rapport d'exploration Streamlit](docs/captures/explo-rapport.png)

### Résultats et limites de l'exploration

Les deux runs ci-dessous sont conservés côte à côte. Le
second est un run complémentaire, il ne remplace pas la référence à `20` pages.

| Run | Pages | Anomalies | Durée | Captures | Ressources ignorées | Pages non explorées |
|---|---:|---:|---:|---:|---:|---:|
| Référence, 20 pages | 20 | 19 | 60 144 ms | 20 | non mesuré | 62 |
| Run complémentaire, limite relevée | 100 | 55 | 311 242 ms | 100 | 39 | 18 |

Le run à `100` pages se termine avec `0` erreur de navigation. Anomalies par catégorie :
`22` `contenu_inattendu`, `2` `element_absent`, `29` `erreur_http`, `2` `page_cassee`. Les
`39` liens de téléchargement sont notés « ressource téléchargeable, non explorée » et aucun
fichier n'est enregistré.

L'exploration s'arrêtait sur un lien de téléchargement ;
corrigé en v1.1.1. Playwright levait `Page.goto: Download is starting`, la CLI sortait en
erreur et aucun rapport complet n'était écrit. L'outil poursuit maintenant l'exploration et
écrit un rapport partiel en cas d'interruption.

Classement des `19` anomalies du run de référence :

| Constat | Occurrences | Classement |
|---|---:|---|
| Lenteur de l'accueil (`6 621 ms`) | 1 | `(c)` non expliquée, probablement réseau |
| `accessibility_issues` : `avatar.jpg` sans `alt` | 1 | `(a)` comportement voulu |
| `basic_auth` : statut `401`, ressource `401`, titre absent | 3 | `(a)` authentification attendue |
| `broken_images` : deux ressources `404` | 2 | `(b)` couvert par `D16` |
| `broken_images` : deux images cassées | 2 | `(b)` couvert par `D16` |
| `broken_images` : trois images sans `alt` | 3 | `(c)` images réellement sans `alt`, non documentées |
| `digest_auth` : statut `401`, ressource `401`, titre absent | 3 | `(a)` authentification attendue |
| `disappearing_elements` : quatre liens morts | 4 | `(a)` liens voulus par la démonstration |

Total : `11 (a)`, `4 (b)` liées à `D16`, `4 (c)` non expliquées. Aucun taux de précision
global n'est calculé : la vérité terrain ne couvre que `D16` et `D17`, et `D17` n'a pas été
observé.

Limites constatées : un `401` n'est pas distingué d'une
vraie erreur HTTP ; les défauts d'interaction de UITestingPlayground ne sont pas détectés ;
`sentiment-app` n'expose qu'une page ; quatre tests ont échoué une fois sous forte charge
(`100 %` CPU, `86,5 %` RAM) puis ont passé en relance, sans reproduction.

## Cibles fournies

| Cible | Type | Scénarios | Remarque |
|---|---|---:|---|
| `sentiment-app` | locale | 6 | API FastAPI et interface Streamlit en lecture seule |
| `sauce-demo` | publique | 2 | Site public avec compte de test fourni par variables d'environnement |
| `the-internet` | publique | 3 | Pages de démonstration publiques |

La démonstration complète des trois cibles est décrite dans [`docs/demo.md`](docs/demo.md).
Le guide d'ajout d'une cible est dans
[`docs/ajouter-une-cible.md`](docs/ajouter-une-cible.md).

![Démonstration Sauce Demo](docs/captures/demo-sauce-demo.png)

## Rapports et suivi

Chaque run écrit un rapport JSON et, par défaut, ses variantes Markdown et HTML à côté. Le
rapport contient les scénarios, les anomalies, les avertissements, les durées et les chemins
des captures. Les captures sont référencées en chemins relatifs dans le Markdown et le HTML.

L'API de suivi expose :

| Route | Rôle |
|---|---|
| `GET /health` | Santé et version de l'agent |
| `GET /cibles` | Cibles disponibles |
| `POST /runs` | Lancement en tâche de fond |
| `GET /runs/{id}` | État d'un run |
| `POST /explorations` | Lancement d'une exploration en tâche de fond |
| `GET /explorations/{id}` | État et rapport d'une exploration |
| `GET /rapports` | Historique des rapports |
| `GET /rapports/{id}` | Rapport complet |
| `GET /metrics` | Métriques agrégées |

```powershell
.venv\Scripts\python -m uvicorn api.main:app --host 127.0.0.1 --port 8100
.venv\Scripts\python -m streamlit run ui/app.py --server.address 127.0.0.1 --server.port 8502
```

Documentation interactive de l'API : `http://127.0.0.1:8100/docs`.

## Démonstration réelle

```powershell
& .\scripts\demo.ps1
```

Le script démarre `sentiment-app` sur deux ports libres, exécute les trois cibles, copie une
capture par cible dans `docs/captures/`, puis arrête proprement les arbres de processus. Il
échoue si un rapport ou une capture manque ; les anomalies réelles sont conservées et
signalées sans être masquées.

Dernière démonstration de référence, exécutée le `2026-11-16`. Les rapports produits ne sont
pas versionnés (`reports/` est ignoré par Git, sauf `reports/metrics.json`) : relancez
`scripts\demo.ps1` pour les régénérer.

| Cible | Résultat | Observation |
|---|---:|---|
| `sentiment-app` | 3/6 | 3 lenteurs UI réelles : `S2` `7 996 ms`, `S5` `6 136 ms`, `S6` `6 465 ms`, au-delà du seuil inchangé de `6 000 ms` |
| `sauce-demo` | 2/2 | Aucune anomalie |
| `the-internet` | 3/3 | Aucune anomalie |

Un run plus ancien du `2026-11-06` donnait `1/6` sur `sentiment-app`, avec `5` lenteurs entre
`10 071` et `16 433 ms` sous une charge machine plus forte. Les deux runs sont conservés dans
le journal ; le tableau ci-dessus décrit les rapports présents dans le dépôt.

## Évaluation de référence

L'évaluation TP2 utilise 500 avis Allociné comme entrées de contrat, sans mesurer l'exactitude
du modèle de démonstration. Les trois runs finaux détectent les 17 défauts documentés et ne
produisent aucun faux positif sur les 5 contrôles sains.

| Run | Détection | Faux positifs | Contrôles | p95 | Évaluation complète |
|---|---:|---:|---:|---:|---:|
| 1 | 17/17 | 0/5 | 21 294 ms | 5 345 ms | 84 148 ms |
| 2 | 17/17 | 0/5 | 18 561 ms | 5 910 ms | 79 655 ms |
| 3 | 17/17 | 0/5 | 17 652 ms | 5 766 ms | 78 908 ms |

Les 500 réponses API du run 1 sont valides, avec `80 POSITIVE`, `26 NEGATIVE` et
`394 INDETERMINE`. L'interface affiche un verdict `INDETERMINE` à `59 %`. L'échantillon est
limité à 500 avis, la graine par défaut est `42` et le parquet source a pour SHA256
`0E313C31E2DB65EAE40072F525EB0BC3567817BAAD70A85F798836B1E5BE5A88`.

Le détail complet et les limites sont dans
[`docs/tp2-evaluation.md`](docs/tp2-evaluation.md), [`docs/journal.md`](docs/journal.md) et
`reports/metrics.json`.

## Ajouter une cible en 5 étapes

1. Déclarer `cibles/<nom>.json` à partir de `schemas/cible.schema.json`.
2. Placer les scénarios dans `cibles/<nom>/scenarios/`, un fichier JSON par scénario.
3. Décrire les actions et les attendus en utilisant les sélecteurs nommés de la cible.
4. Valider avec `agent-qa run --liste-cibles`, puis un run réel sur un scénario.
5. Ajouter un test de non-régression, puis lancer `pytest`, `ruff` et `mypy`.

Le guide détaillé, avec exemples et conventions de secrets, est dans
[`docs/ajouter-une-cible.md`](docs/ajouter-une-cible.md).

## Qualité

Le workflow CI exécute les tests, `ruff`, `mypy agent api ui` et une couverture minimale de
`90 %` sur `agent/` et `api/`.

```powershell
.venv\Scripts\python -m pytest --cov=agent --cov=api --cov-fail-under=90 -q
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m mypy agent api ui
```

Dernière validation locale de référence :

Résultats de la validation du correctif.

| Contrôle | Résultat |
|---|---|
| Suite complète | `222 passed, 5 skipped` |
| `ruff check .` | `All checks passed!` |
| `mypy agent api ui` | `Success: no issues found in 24 source files` |
| Couverture | `91,07 %` (seuil `90 %`) |

Les résultats détaillés et les difficultés rencontrées sont consignés dans le journal.

## Structure

```text
agent-qa/
├── agent/                  # moteur, scénarios, cibles, rapports, CLI
├── api/                    # API FastAPI de lancement et de suivi
├── ui/                     # interface Streamlit
├── cibles/                 # descriptions et scénarios des cibles
│   ├── sentiment-app/
│   ├── sauce-demo/
│   └── the-internet/
├── schemas/                # schémas JSON cible et scénario
├── data/                   # vérité terrain et provenance des données
├── scripts/                # diagnostic, données, évaluation et démonstration
├── tests/                  # unitaires, intégration, réseau et smoke
├── docs/                   # documentation, journal et captures
└── reports/                # sorties générées, métriques versionnées
```

## Données et limites

- Les sites tiers peuvent changer, ralentir ou devenir indisponibles ; l'agent signale
  l'échec au lieu de le remplacer par une panne synthétique.
- Les 17 défauts documentés ne couvrent pas tout le code de Sauce Demo et de The Internet.
- L'échantillon Allociné de 500 avis sert au contrat, pas à l'exactitude du modèle.
- Les mesures viennent d'une seule machine, d'un seul Chromium headless et de trois runs.
- Les défauts visuels et temporels dépendent du rendu et de la charge.
- La démo locale `sentiment-app` produit de vraies lenteurs UI sous charge ; elles sont
  conservées dans les rapports et expliquées dans le journal.
- Aucun test de charge, de sécurité, d'accessibilité ou de compatibilité multi-navigateur
  n'est revendiqué.
- Mizane n'est pas testé sans identifiants fournis par l'utilisateur.

## Documentation

- [`docs/ajouter-une-cible.md`](docs/ajouter-une-cible.md) : ajouter une application.
- [`docs/demo.md`](docs/demo.md) : rejouer la démonstration des trois cibles.
- [`docs/tp2-evaluation.md`](docs/tp2-evaluation.md) : évaluation réelle et métriques.
- [`docs/journal.md`](docs/journal.md) : suivi des phases, résultats et difficultés.
- [`data/SOURCES.md`](data/SOURCES.md) : provenance et licences des données.
- [`docs/specs/README.md`](docs/specs/README.md) : schéma du générateur de scénarios.
- [`docs/tp3-api.md`](docs/tp3-api.md), [`docs/tp4-qualite.md`](docs/tp4-qualite.md),
  [`docs/tp5-interface.md`](docs/tp5-interface.md),
  [`docs/tp6-livraison.md`](docs/tp6-livraison.md) : archives pédagogiques.

## Usage d'outils d'IA

Ce projet a été réalisé avec l'aide d'un assistant IA (OpenCode) pour le code, les tests et
des brouillons de documentation. Les contenus ont été relus et adaptés par Adam Chouikh.

## Auteur

Adam Chouikh.
