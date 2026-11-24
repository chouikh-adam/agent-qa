# Journal de bord (travail individuel) — TP1 à TP6

**Module** : Développement et déploiement d'applications intelligentes.
**Auteur** : Adam Chouikh.
**Dépôt** : `C:\Users\user\Desktop\PRojet_dev\agent-qa`.
**Application cible** : `sentiment-app`, utilisée en lecture seule.
**Statut** : TP1 à TP6, brouillon à relire par Adam.

> **Brouillon à relire par Adam.**

Chaque bloc indique la commande, le résultat attendu, la sortie réellement obtenue, la case
« Conforme » et une capture lorsque le contrôle produit une image.

## TP1 : cadrer l'agent et préparer l'environnement

### T0 — Structure initiale du dépôt

```powershell
git init
Get-ChildItem -Force
```

**Attendu** : un dépôt Git vide, les dossiers `agent`, `tests`, `scripts`, `docs`,
`docs/captures`, `reports`, `.github`, et les fichiers de configuration.

**Obtenu** :

```text
Initialized empty Git repository in C:/Users/user/Desktop/PRojet_dev/agent-qa/.git/

d--h-- .git
d----- .github
d----- .mypy_cache
d----- .pytest_cache
d----- .ruff_cache
d----- .venv
d----- agent
d----- docs
d----- reports
d----- scripts
d----- tests

-a---- .editorconfig
-a---- .gitignore
-a---- .pre-commit-config.yaml
-a---- pyproject.toml
-a---- pytest.ini
-a---- README.md
-a---- requirements-dev.txt
-a---- requirements.txt
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** La structure reprend celle de `sentiment-app` et ajoute les dossiers propres à l'agent. Les caches et `.venv` sont présents sur le disque mais ne seront pas suivis par Git.

Capture : non applicable pour ce contrôle en ligne de commande.

### T1 — Python, pip et navigateur Playwright

```powershell
py -3.12 --version
.venv\Scripts\python --version
.venv\Scripts\python -m pip --version
.venv\Scripts\python -m playwright install --dry-run chromium
```

**Attendu** : Python 3.12.10, pip 25.0.1 dans le `.venv`, et une version de Playwright qui réutilise Chromium 1234 déjà installé.

**Obtenu** :

```text
Python 3.12.10
Python 3.12.10
pip 25.0.1 from C:\Users\user\Desktop\PRojet_dev\agent-qa\.venv\Lib\site-packages\pip (python 3.12)

Chrome for Testing 151.0.7922.34 (playwright chromium v1234)
  Install location:    C:\Users\user\AppData\Local\ms-playwright\chromium-1234
Chrome Headless Shell 151.0.7922.34 (playwright chromium-headless-shell v1234)
  Install location:    C:\Users\user\AppData\Local\ms-playwright\chromium_headless_shell-1234
FFmpeg (playwright ffmpeg v1011)
  Install location:    C:\Users\user\AppData\Local\ms-playwright\ffmpeg-1011
Winldd (playwright winldd v1007)
  Install location:    C:\Users\user\AppData\Local\ms-playwright\winldd-1007
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Playwright 1.62.0 pointe sur Chromium v1234, déjà présent dans `%LOCALAPPDATA%\ms-playwright` ; aucun navigateur n'a donc été téléchargé. Le `pip` global étant en 3.14, toutes les commandes passent par `.venv\Scripts\python -m pip`.

Capture : non applicable pour ce contrôle en ligne de commande.

### T2 — Les trois fiches de cadrage

```powershell
.venv\Scripts\python -m pytest tests\test_cadrage.py -q
```

**Attendu** : les trois fiches existent, leurs rubriques sont présentes et remplies, et la marque « Brouillon à relire par Adam » figure dans chaque fiche.

**Obtenu** :

```text
.............                                                            [100%]
13 passed in 0.04s
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Les treize tests couvrent la présence des fiches, sept rubriques de la fiche 1, quatre de la fiche 2 et cinq de la fiche 3. Les seuils chiffrés et les six scénarios sont explicitement vérifiés.

Capture : non applicable pour ce contrôle en ligne de commande.

### T3 — Environnement Python et cible

```powershell
.venv\Scripts\python -m pytest tests\test_environment.py -q
```

**Attendu** : Python 3.12, environnement virtuel actif, Playwright 1.62.0 importable, Chromium 1234 présent et application cible accessible.

**Obtenu** :

```text
......                                                                   [100%]
6 passed in 0.03s
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Les six contrôles portent sur Python 3.12, le `.venv`, l'import de Playwright, l'exécutable Chromium, les fichiers du projet et les fichiers de `sentiment-app`. L'application cible est trouvée à son emplacement attendu.

Capture : non applicable pour ce contrôle en ligne de commande.

### T4 — Smoke test réel et capture Streamlit

```powershell
.venv\Scripts\python -m pytest tests\test_smoke.py -q
```

**Attendu** : le test lance `uvicorn` et `streamlit` depuis le `.venv` de `sentiment-app`, ouvre la page avec Playwright, vérifie « Avis client », capture `docs/captures/tp1-smoke.png`, puis arrête les deux processus.

**Obtenu** :

```text
.                                                                        [100%]
1 passed in 9.75s
```

Fichier produit :

```text
docs\captures\tp1-smoke.png    25 094 octets
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** La page Streamlit a été ouverte par Chromium 1234 et le texte « Avis client » a été trouvé. Les processus `uvicorn` et `streamlit` ont été arrêtés dans le bloc `finally`, et la capture non vide est enregistrée dans `docs/captures/`.

![T4 : smoke Streamlit](captures/tp1-smoke.png)

### T5 — Qualité statique

```powershell
.venv\Scripts\ruff check .
.venv\Scripts\mypy agent
```

**Attendu** : aucune remarque de ruff et aucune erreur de typage dans `agent/`.

**Obtenu** :

```text
All checks passed!
Success: no issues found in 1 source file
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Ruff ne signale aucune erreur sur les fichiers Python du dépôt et mypy ne trouve aucun problème dans le paquet `agent`. La cible est Python 3.12 et la longueur de ligne est fixée à 100.

Capture : non applicable pour ce contrôle en ligne de commande.

### T6 — Suite complète

```powershell
.venv\Scripts\python -m pytest -q
```

**Attendu** : tous les tests passent, smoke test compris.

**Obtenu** :

```text
....................                                                     [100%]
20 passed in 9.61s
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Les vingt tests couvrent le cadrage, l'environnement et le smoke test réel. Aucun test n'est ignoré sur ce poste puisque l'application cible et son `.venv` sont présents.

Capture : non applicable pour ce contrôle en ligne de commande.

### T7 — Diagnostic du poste

```powershell
.venv\Scripts\python scripts\check_setup.py
```

**Attendu** : `0 erreur(s), 0 avertissement(s)` et `Tout est en place.`

**Obtenu** :

```text
Cadrage
  OK         3 fiches presentes
  OK         21 marques de relecture
Git
  OK         depot Git detecte
  OK         .venv/ n'est pas suivi par Git
Application cible
  OK         application cible trouvee : C:\Users\user\Desktop\dev_ia\Tp1\Tp1\sentiment-app (2)\sentiment-app
  OK         cible : api/main.py
  OK         cible : ui/app.py
  OK         cible : models/sentiment.joblib

Resultat : 0 erreur(s), 0 avertissement(s)
Tout est en place.
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Le script vérifie Python, les paquets, Chromium, la structure, le cadrage, Git et l'application cible. Il ne signale ni erreur ni avertissement sur ce poste.

Capture : non applicable pour ce contrôle en ligne de commande.

## TP2 : évaluer l'agent sur des scénarios et des pannes

### T8 — Contrat des six scénarios

```powershell
.venv\Scripts\python -m pytest tests\test_scenarios.py -q
```

**Attendu** : les six fichiers `scenarios/*.json` sont valides, les identifiants sont uniques et une action ou un attendu inconnu est refusé.

**Obtenu** :

```text
...........                                                              [100%]
11 passed in 0.05s
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Les scénarios S1 à S6 reprennent exactement les six cas du cadrage : santé API, avis positif, avis négatif, abstention, texte refusé et lot CSV. Le validateur vérifie aussi les clés obligatoires et refuse les doublons.

Capture : non applicable pour ce contrôle en ligne de commande.

### T9 — Comparaisons et rapport

```powershell
.venv\Scripts\python -m pytest tests\test_checks.py tests\test_report.py -q
```

**Attendu** : les comparaisons de statut, JSON, texte, score et durée produisent les bons types d'anomalie ; les métriques et le rapport JSON sont calculés sans valeur inventée.

**Obtenu** :

```text
..............                                                           [100%]
14 passed in 0.80s
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Les tests couvrent `erreur_http`, `page_cassee`, `element_absent`, `contenu_inattendu` et `lenteur`, ainsi que l'écriture et la relecture d'un rapport. Les cas ajoutés isolent `verifier_score`, `verifier_champ_json` et l'historique des runs avec `numero`, `runs` et `resume` min/médiane/max.

Capture : non applicable pour ce contrôle en ligne de commande.

### T10 — Téléchargement et échantillon Allociné

```powershell
.venv\Scripts\python scripts\telecharger_donnees.py
```

**Attendu** : télécharger le parquet Allociné `tblard/allocine`, vérifier sa provenance et
produire un échantillon versionnable de 500 avis équilibrés.

**Obtenu** :

```text
Fichier : data/cache/allocine_test.parquet
Taille  : 7 580 549 octets
SHA256  : 0E313C31E2DB65EAE40072F525EB0BC3567817BAAD70A85F798836B1E5BE5A88
Lignes  : 20 000

Echantillon : data/allocine_test_500.csv
Taille      : 287 399 octets
SHA256      : 59204588A2674B949BBA81CA7923100DFD6B5BE68139DD66119D1AC22BD9E9FA
Avis        : 500 (250 negatifs, 250 positifs)
Graine      : 20261106
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Le parquet complet reste dans `data/cache/`, ignoré par
> Git. L'échantillon versionné est déterministe et accompagné de `data/SOURCES.md` avec la
> licence MIT, les URL, la taille, les empreintes SHA256 et la citation. Les labels servent
> uniquement à vérifier l'équilibre de l'échantillon, pas de vérité terrain d'exactitude.

Capture : non applicable pour ce téléchargement de données.

### T11 — Évaluation réelle sur Allociné, Sauce Demo et The Internet

```powershell
.venv\Scripts\python scripts\evaluer_agent.py
```

**Attendu** : trois évaluations complètes, 17 défauts documentés détectés, 5 contrôles sains
conformes, 0 faux positif, et les critères respectés sur chaque run.

**Obtenu** :

| Run | Détection | Faux positifs | Durée des contrôles | Moyenne des contrôles | p95 | Durée complète | Critères |
|---|---:|---:|---:|---:|---:|---:|---|
| 1 | 17/17 (100 %) | 0/5 (0 %) | 50 395 ms | 10 079 ms | 22 780 ms | 130 064 ms | Tous OK |
| 2 | 17/17 (100 %) | 0/5 (0 %) | 38 355 ms | 7 671 ms | 12 233 ms | 123 855 ms | Tous OK |
| 3 | 17/17 (100 %) | 0/5 (0 %) | 42 169 ms | 8 433 ms | 12 732 ms | 139 660 ms | Tous OK |

Les 17 défauts détectés sont `D01` à `D17` : images `sl-404`, tri inactif, ajout ou retrait
sans effet, checkout écrasé, lien décalé, alerte et erreur JavaScript, description absente,
prix et alignements anormaux, bouton checkout cassé, inventaire ralenti, images cassées The
Internet et `/slow_external` en 503. Les détails source et fichier sont dans
`data/verite_terrain.json`.

Les 5 contrôles sont conformes :

```text
C01  Sauce Demo, inventaire et tri                CONFORME
C02  Sauce Demo, panier et checkout               CONFORME
C03  The Internet, accueil                        CONFORME
C04  API Allocine, 500 avis                       CONFORME (500 valides, 0 invalide)
C05  UI Allocine, premier avis                    CONFORME (INDETERMINE, 55 %)
```

Distribution API Allociné observée : `390 INDETERMINE`, `87 POSITIVE`, `23 NEGATIVE`.
Aucun avis n'a produit de réponse invalide. Le taux d'abstention de 78 % n'est pas une mesure
d'exactitude.

Extrait du run 1 :

```text
Defauts documentes
  D01 |      DETECTE |   3761 ms | images sl-404 dans l'inventaire
  ...
  D15 |      DETECTE |   5333 ms | inventaire ralenti
  D16 |      DETECTE |   5180 ms | images cassees
  D17 |      DETECTE |  32014 ms | reponse lente ou en erreur

Controles sains
  C01 |     CONFORME |   5312 ms | aucune anomalie
  C02 |     CONFORME |   5382 ms | aucune anomalie
  C03 |     CONFORME |   7388 ms | aucune anomalie
   A1 |     CONFORME |   9533 ms | aucune anomalie
   A2 |     CONFORME |  22780 ms | aucune anomalie

Metriques : detection 17/17 (100%), faux positifs 0/5 (0%), duree controles 50395 ms
Criteres : OK {'detection': True, 'faux_positifs': True, 'duree_totale': True, 'p95': True}
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Les trois runs finaux donnent les mêmes verdicts :
> 17/17 défauts détectés et 0/5 faux positif. Le seuil de durée de 120 secondes porte sur
> les 5 contrôles sains ; la durée complète, qui inclut D17 et les 500 appels Allociné, est
> reportée séparément et dépasse 120 secondes. Le contrôle UI Allociné du run 1 dure
> 22 780 ms, au-delà du seuil indicatif de 20 secondes par contrôle, qui n'est pas automatisé.
> Aucun seuil de `agent/config.py` n'a été modifié.

Captures :

```text
docs\captures\tp2-allocs-ui.png   55 339 octets
```

Les captures TP1 et les anciennes captures du TP2 synthétique restent dans `docs/captures/`
pour l'historique, mais ne sont pas utilisées dans les métriques officielles.

### T12 — Qualité statique et suite complète

```powershell
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m mypy agent
.venv\Scripts\python -m pytest -q
$env:TP2_RESEAU="1"
.venv\Scripts\python -m pytest -q -m reseau
```

**Attendu** : aucune remarque de ruff, aucune erreur de typage, tous les tests passent et les
deux cibles externes répondent lorsque les tests réseau sont explicitement activés.

**Obtenu** :

```text
All checks passed!
Success: no issues found in 9 source files
65 passed, 2 skipped in 37.44s
2 passed, 65 deselected in 1.97s
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** La suite couvre désormais les données Allociné, la vérité
> terrain, les contrats API/UI, la persistance des métriques et les tests réseau optionnels.
> Sans `TP2_RESEAU=1`, les deux tests réseau sont ignorés ; avec la variable, Sauce Demo et
> The Internet répondent en HTTP 200. `mypy agent` couvre neuf fichiers.

Capture : non applicable pour ce contrôle en ligne de commande.

## Bilan du TP2

> **Brouillon à relire par Adam.** Les trois runs finaux donnent `17/17` défauts détectés sur
> 17 documentés et `0/5` faux positifs sur 5 contrôles sains à chaque run. Les durées des cinq
> contrôles sont `21 294 / 18 561 / 17 652 ms` (médiane `18 561 ms`), sous le seuil de
> 120 secondes, avec un p95 de `5 345 / 5 910 / 5 766 ms`. La durée complète est de
> `84 148 / 79 655 / 78 908 ms` parce qu'elle inclut D17 et les 500 appels Allociné ; elle est
> reportée séparément. Les valeurs antérieures `50 395 / 38 355 / 42 169 ms`,
> `22 780 / 12 233 / 12 732 ms` et `130 064 / 123 855 / 139 660 ms` sont des mesures
> historiques du TP2, conservées dans les rapports d'origine. Les 500 avis Allociné produisent
> 500 réponses valides, dont 390 abstentions. Aucun seuil de `agent/config.py` n'a été modifié
> et aucun résultat synthétique n'entre dans les métriques officielles.

## TP3 : API de l'agent (FastAPI)

### T13 — Tests de l'API

```powershell
.venv\Scripts\python -m pytest tests\test_api.py -q
```

**Attendu** : la sante, la liste blanche, les erreurs `422` et `404`, le lancement en tache de
fond et le rapport en memoire sont couverts.

**Obtenu** :

```text
9 passed, 1 warning in 11.02s
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Les tests injectent une cible de test et un executeur
> deterministe pour ne pas dependre de Playwright. Le test de lancement verifie que le
> rapport JSON est ecrit et relu depuis l'etat memoire.

Capture : non applicable pour ce controle en ligne de commande.

### T14 — Appels reels avec curl.exe

```powershell
curl.exe -s -w "`nHTTP %{http_code}`n" "http://127.0.0.1:8100/health"
curl.exe -s -w "`nHTTP %{http_code}`n" -X POST -H "Content-Type: application/json" -d '{\"cible\":\"sentiment-app\",\"scenarios\":[\"S1\"]}' "http://127.0.0.1:8100/runs"
curl.exe -s -w "`nHTTP %{http_code}`n" "http://127.0.0.1:8100/runs/run-0001"
```

**Attendu** : `GET /health` repond `200`, `POST /runs` cree un run en `202`, puis
`GET /runs/run-0001` renvoie l'etat `termine` et le rapport du scenario `S1`.

**Obtenu** :

```text
GET /health
{"status":"ok","version":"0.1.0","cibles":["sentiment-app"],"horodatage":"2026-11-06T20:22:16+00:00"}
HTTP 200

POST /runs
{"id":"run-0001","cible":"sentiment-app","statut":"en_attente","scenarios":["S1"],"cree_le":"2026-11-06T20:22:16+00:00","demarre_le":null,"termine_le":null,"erreur":null,"rapport":null}
HTTP 202

GET /runs/run-0001
{"id":"run-0001","cible":"sentiment-app","statut":"termine","scenarios":["S1"],"cree_le":"2026-11-06T20:22:16+00:00","demarre_le":"2026-11-06T20:22:16+00:00","termine_le":"2026-11-06T20:22:16+00:00","erreur":null,"rapport":{"genere_le":"2026-11-06T20:22:16+00:00","resultats":[{"id":"S1","nom":"Sante de l'API","type":"api","conforme":true,"duree_ms":101,"capture":null,"anomalies":[],"details":{"etapes":1,"statut":200,"corps":"{\"status\":\"OK\",\"model\":\"tfidf-logreg (TP2, models/sentiment.joblib)\"}","json":{"status":"OK","model":"tfidf-logreg (TP2, models/sentiment.joblib)"},"duree_ms":101}}]}}
HTTP 200
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Le run a ete execute contre l'application cible reelle,
> demarree sur le port `8000`. Le scenario `S1` est conforme en `101 ms`. Aucune valeur n'a
> ete modifiee apres l'execution.

Capture : voir T15 pour la documentation interactive.

### T15 — Capture Playwright de /docs

```powershell
.venv\Scripts\python C:\Users\user\AppData\Local\Temp\opencode\tp3_capture.py
```

**Attendu** : ouvrir la documentation interactive reelle avec Chromium et produire une capture
non vide.

**Obtenu** :

```text
capture=C:\Users\user\Desktop\PRojet_dev\agent-qa\docs\captures\tp3-api-docs.png
taille=41973
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** La capture correspond a la page `/docs` servie par
> l'application FastAPI locale. Aucune image n'a ete fabriquee.

![TP3 : documentation FastAPI](captures/tp3-api-docs.png)

### T16 — Qualite statique et suite complete

```powershell
.venv\Scripts\ruff check .
.venv\Scripts\mypy agent api
.venv\Scripts\python -m pytest -q
```

**Attendu** : aucune remarque de ruff, aucune erreur de typage et tous les tests passent.

**Obtenu** :

```text
All checks passed!
Success: no issues found in 12 source files
74 passed, 2 skipped, 1 warning in 41.08s
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Les deux tests reseau restent ignores sans
> `TP2_RESEAU=1`. L'avertissement Starlette sur `httpx` est informatif et n'empeche pas les
> tests de l'API de passer.

Capture : non applicable pour ce controle en ligne de commande.

## TP4 : tests approfondis et seuil relatif

### T17 - Tests de limites et d'intégration

```powershell
.venv\Scripts\python -m pytest tests\test_limites.py tests\test_integration.py -q
```

**Attendu** : les cas limites, les propriétés Hypothesis, le seuil relatif et le parcours
API → runner → rapport sont couverts.

**Obtenu** :

```text
19 passed, 1 warning in 24.06s
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Les tests injectent une cible locale et un serveur fautif
> de test. Aucun résultat synthétique n'entre dans les métriques officielles.

Capture : non applicable pour ce contrôle en ligne de commande.

### T18 - Couverture

```powershell
.venv\Scripts\python -m pytest --cov=agent --cov=api --cov-report=term-missing -q
```

**Attendu** : une couverture totale supérieure ou égale à 90 %.

**Obtenu** :

```text
TOTAL                   1053     87    92%
108 passed, 2 skipped, 1 warning in 76.23s (0:01:16)
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** La couverture est de `92 %` sur `agent/` et `api/` (valeur
> historique au TP4 ; valeur actuelle : `91,07 %`). Les fichiers les moins couverts sont
> `agent/runner.py` (`69 %`) et
> `agent/calibration.py` (`78 %`). Le détail est dans `docs/tp4-qualite.md`.

Capture : non applicable pour ce contrôle en ligne de commande.

### T19 - Évaluation 3 runs absolus et 3 runs relatifs

```powershell
.venv\Scripts\python scripts\evaluer_tp4.py
```

**Attendu** : trois runs avec le seuil absolu, trois avec le seuil relatif, puis comparaison
des faux positifs sans modifier les seuils après les mesures.

**Obtenu** :

```text
Seuil absolu : API 13 ms, UI 9039 ms, facteur 3.0
Seuil relatif : API 11 ms, UI 9554 ms, facteur 3.0

absolu : conformes [1, 1, 1], non conformes [5, 5, 5], durees [42934, 40363, 40605] ms
relatif : conformes [6, 6, 6], non conformes [0, 0, 0], durees [38970, 37184, 37505] ms
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Le seuil absolu de `6000 ms` produit `5` faux positifs
> par run sur les scénarios UI sains. Le seuil relatif, calibré sur la même application,
> produit `0` faux positif sur les trois runs. Les séries brutes sont dans
> `reports/tp4_absolu_run_*.json` et `reports/tp4_relatif_run_*.json`.

Capture : non applicable pour cette évaluation en ligne de commande.

### T20 - Qualité statique et pre-commit

```powershell
$env:PATH = "$PWD\.venv\Scripts;$env:PATH"
.venv\Scripts\ruff check .
.venv\Scripts\mypy agent api
.venv\Scripts\pre-commit run --all-files
```

**Attendu** : aucune remarque de ruff, aucune erreur de typage et les deux hooks passent.

**Obtenu** :

```text
All checks passed!
Success: no issues found in 14 source files
ruff (erreurs probables, imports)........................................Passed
mypy (contrat type de l'agent)...........................................Passed
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Les hooks `pre-commit` utilisent les exécutables de
> l'environnement virtuel. Il faut donc ajouter `.venv\Scripts` au `PATH` avant de lancer
> `pre-commit`.

Capture : non applicable pour ce contrôle en ligne de commande.

## TP5 : interface Streamlit

### T21 - Tests du client et des fonctions de l'interface

```powershell
.venv\Scripts\python -m pytest tests\test_client.py tests\test_interface.py -q
```

**Attendu** : les appels HTTP, les erreurs réseau/JSON et les fonctions pures de l'interface
sont couverts sans lancer Streamlit.

**Obtenu** :

```text
11 passed in 1.12s
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Les tests injectent un faux `urlopen` et vérifient l'URL,
> la méthode, la charge JSON et les messages d'erreur. Aucun service externe n'est contacté.

Capture : non applicable pour ce contrôle en ligne de commande.

### T22 - Capture réelle des quatre écrans

```powershell
.venv\Scripts\python.exe "$env:TEMP\opencode\tp5_capture.py"
Get-ChildItem docs\captures\tp5-*.png | Select-Object Name, Length
```

**Attendu** : Chromium ouvre les pages réelles, attend les textes attendus, puis produit
quatre captures non vides.

**Obtenu** :

```text
capture=docs/captures/tp5-accueil.png
capture=docs/captures/tp5-run-en-cours.png
capture=docs/captures/tp5-rapport.png
capture=docs/captures/tp5-api-injoignable.png

Name                    Length
----                    ------
tp5-accueil.png          63828
tp5-api-injoignable.png  48645
tp5-rapport.png          80055
tp5-run-en-cours.png     72669
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Le script démarre la cible sur `8000`/`8501`, l'API de
> l'agent sur `8100`, l'interface sur `8502` et une seconde interface sur `8503` avec
> `AGENT_QA_API_URL=http://127.0.0.1:9`. Chaque capture attend un texte réel avant l'arrêt
> des processus. Les journaux sont dans `reports/logs/tp5-*.log`.

![TP5 : accueil](captures/tp5-accueil.png)

![TP5 : run en cours](captures/tp5-run-en-cours.png)

![TP5 : rapport terminé](captures/tp5-rapport.png)

![TP5 : API injoignable](captures/tp5-api-injoignable.png)

### T23 - Rapport réel produit par l'interface

```powershell
.venv\Scripts\python -c "import json, pathlib; r=json.loads(pathlib.Path('reports/runs/run-0001.json').read_text(encoding='utf-8')); res=r['resultats']; print('scenarios=', len(res)); print('conformes=', sum(1 for x in res if x['conforme'])); print('anomalies=', sum(1 for x in res if not x['conforme'])); print('durees=', [x['duree_ms'] for x in res])"
```

**Attendu** : le run lancé depuis l'interface contient six scénarios et les verdicts bruts de
l'agent, sans correction manuelle.

**Obtenu** :

```text
scenarios= 6
conformes= 3
anomalies= 3
durees= [176, 13789, 10550, 8515, 5371, 5214]
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Les trois anomalies sont des lenteurs UI au-delà du seuil
> absolu de `6000 ms`, conformément aux mesures du TP4. Les scénarios `S1`, `S5` et `S6`
> sont conformes. Le rapport complet est dans `reports/runs/run-0001.json`.

Capture : voir `tp5-rapport.png` dans T22.

### T24 - Suite complète, qualité et pre-commit

```powershell
.venv\Scripts\python -m pytest --cov=agent --cov=api --cov-report=term-missing -q
.venv\Scripts\ruff check .
.venv\Scripts\mypy agent api ui
$env:PATH = "$PWD\.venv\Scripts;$env:PATH"
.venv\Scripts\pre-commit run --all-files
```

**Attendu** : la suite complète passe, la couverture reste à `92 %` ou plus (valeur historique
au TP5 ; seuil réel appliqué : `90 %`), et les hooks `ruff` et `mypy` passent avec les nouveaux
modules `ui/`.

**Obtenu** :

```text
TOTAL                   1053     87    92%
119 passed, 2 skipped, 1 warning in 56.44s

All checks passed!
Success: no issues found in 17 source files

ruff (erreurs probables, imports)........................................Passed
mypy (contrat type de l'agent)...........................................Passed
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Les deux tests réseau restent ignorés sans
> `TP2_RESEAU=1`. La couverture ne porte que sur `agent/` et `api/`. L'avertissement
> Starlette sur `httpx` est informatif et n'empêche pas les tests de passer.

Capture : non applicable pour ce contrôle en ligne de commande.

## TP6 : packaging et livraison

### T25 - Version de la commande `agent-qa`

```powershell
.venv\Scripts\python -m agent.cli version
.venv\Scripts\python -m agent.cli --version
```

**Attendu** : la commande affiche la version `0.6.0`.

**Obtenu** :

```text
agent-qa 0.6.0
agent-qa 0.6.0
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** La version de `agent/__init__.py` et celle de
> `pyproject.toml` sont alignées sur `0.6.0`, qui sera aussi le tag Git.

Capture : non applicable pour ce contrôle en ligne de commande.

### T26 - Tests de la CLI

```powershell
.venv\Scripts\python -m pytest tests\test_cli.py -q
```

**Attendu** : la version, l'écriture du rapport, le refus d'un scénario inconnu et le
démarrage du serveur sont couverts.

**Obtenu** :

```text
4 passed in 2.42s
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Le test d'exécution remplace le runner par un faux
> déterministe et vérifie le JSON produit. Le test `serve` remplace `uvicorn.run`.

Capture : non applicable pour ce contrôle en ligne de commande.

### T27 - Construction de la roue et de l'archive source

```powershell
.venv\Scripts\python -m build
Get-ChildItem dist | Select-Object Name, Length
```

**Attendu** : une roue et une archive source pour la version `0.6.0`.

**Obtenu** :

```text
Successfully built agent_qa-0.6.0.tar.gz and agent_qa-0.6.0-py3-none-any.whl

agent_qa-0.6.0-py3-none-any.whl  36084
agent_qa-0.6.0.tar.gz            50243
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** La roue contient `agent/`, `api/`, `ui/` et les six
> scénarios installés dans `scenarios/`.

Capture : non applicable pour ce contrôle en ligne de commande.

### T28 - Installation de la roue dans un environnement neuf

```powershell
py -3.12 -m venv "$env:TEMP\test-install"
& "$env:TEMP\test-install\Scripts\python.exe" -m pip install dist\agent_qa-0.6.0-py3-none-any.whl
& "$env:TEMP\test-install\Scripts\agent-qa.exe" version
```

**Attendu** : la roue s'installe avec ses dépendances et la commande `agent-qa` fonctionne.

**Obtenu** :

```text
agent-qa 0.6.0

version= 0.6.0
scenarios= C:\Users\user\AppData\Local\Temp\test-install\scenarios
exists= True
nb_json= 6
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** L'environnement est créé hors du dépôt. Les scénarios
> sont retrouvés depuis `sys.prefix` après installation.

Capture : non applicable pour ce contrôle en ligne de commande.

### T29 - Exécution réelle de S1 depuis la roue

```powershell
& "$env:TEMP\test-install\Scripts\agent-qa.exe" run --scenario S1 --sortie "$env:TEMP\test-install\rapport-s1.json"
```

**Attendu** : le paquet installé lance un scénario réel contre l'API de `sentiment-app` et
écrit un rapport JSON.

**Obtenu** :

```text
S1 conforme 77 ms (0 anomalie(s))
Resultat : 1/1 conformes
Rapport : C:\Users\user\AppData\Local\Temp\test-install\rapport-s1.json
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Le rapport contient `status=OK` et
> `model=tfidf-logreg`. Seul `S1` a été rejoué depuis la roue ; les six scénarios sont
> couverts par la suite du dépôt et les captures TP5.

Capture : non applicable pour cette exécution en ligne de commande.

### T30 - Serveur démarré depuis la roue

```powershell
& "$env:TEMP\test-install\Scripts\agent-qa.exe" serve --host 127.0.0.1 --port 8101
```

**Attendu** : `GET /health` répond avec la version `0.6.0`.

**Obtenu** :

```text
{"status":"ok","version":"0.6.0","cibles":["sentiment-app"],"horodatage":"2026-11-07T16:34:17+00:00"}
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Le serveur est lancé depuis l'environnement temporaire,
> puis arrêté après la vérification. Aucun processus n'est laissé en arrière-plan.

Capture : non applicable pour ce contrôle en ligne de commande.

### T31 - Dossier livrable, droits et archive ZIP

```powershell
robocopy . C:\Users\user\Desktop\livrable-agent-qa /E /XD .git .venv reports build dist .pytest_cache .mypy_cache .ruff_cache .hypothesis __pycache__ agent_qa.egg-info data\cache /XF .coverage .env
$cache = 'C:\Users\user\Desktop\livrable-agent-qa\data\cache'; if (Test-Path -LiteralPath $cache) { Remove-Item -LiteralPath $cache -Recurse -Force }; Test-Path -LiteralPath $cache
Copy-Item dist\agent_qa-0.6.0-py3-none-any.whl C:\Users\user\Desktop\livrable-agent-qa
Copy-Item dist\agent_qa-0.6.0.tar.gz C:\Users\user\Desktop\livrable-agent-qa
icacls C:\Users\user\Desktop\livrable-agent-qa /grant "$($env:USERNAME):(OI)(CI)F" /T
Compress-Archive -Path C:\Users\user\Desktop\livrable-agent-qa -DestinationPath C:\Users\user\Desktop\livrable-agent-qa.zip -Force
```

**Attendu** : un dossier complet sans environnement virtuel, secrets, caches ni rapports
générés, des droits complets pour l'utilisateur, puis une archive ZIP.

**Obtenu** :

```text
Robocopy : data\cache copié malgré /XD data\cache
Suppression : Remove-Item exécuté manuellement après la copie
Test-Path data\cache : False
Dossier : C:\Users\user\Desktop\livrable-agent-qa
Droits  : utilisateur courant, (OI)(CI)F, appliqués récursivement
Archive : C:\Users\user\Desktop\livrable-agent-qa.zip
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Le filtre `/XD data\cache` n'a pas exclu le cache lors de
> l'exécution : `data/cache/` a été copié, puis supprimé manuellement avec
> `Remove-Item -Recurse -Force`, et son absence a été vérifiée. Le dossier final contient le
> code source, les tests, les scénarios, les données versionnées, la documentation, les
> captures, la roue et l'archive source. `data/cache/` et `reports/` sont exclus.

Capture : non applicable pour cette livraison de fichiers.

### T32 - Contrôle final et tag `v0.6.0`

```powershell
.venv\Scripts\python -m pytest --cov=agent --cov=api --cov-report=term-missing -q
.venv\Scripts\ruff check .
.venv\Scripts\mypy agent api ui
.venv\Scripts\pre-commit run --all-files
git tag -a v0.6.0 -m "TP6 : paquet installable"
git tag -l
git status --short
```

**Attendu** : tous les contrôles passent, le tag `v0.6.0` existe et le dépôt est propre.

**Obtenu** :

```text
123 passed, 2 skipped, 1 warning in 70.18s
TOTAL                   1138     93    92%

All checks passed!
Success: no issues found in 18 source files
ruff (erreurs probables, imports)........................................Passed
mypy (contrat type de l'agent)...........................................Passed

v0.6.0
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Le tag pointe sur le commit TP6. La sortie de
> `git status --short` est vide après le commit, hors fichiers générés ignorés.

Capture : non applicable pour ce contrôle en ligne de commande.

## Projet 13 : agent QA générique

### P2 - Données Allociné téléchargées à l'exécution

```powershell
.venv\Scripts\python scripts\telecharger_donnees.py --force --taille 500 --graine 42
.venv\Scripts\python -m pytest -q
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m mypy agent
```

**Attendu** : télécharger le parquet officiel avec vérification SHA256, tirer un échantillon
aléatoire équilibré à l'exécution, enregistrer les métadonnées du run et supprimer l'usage du
CSV figé pour les métriques officielles.

**Obtenu** :

```text
source : https://huggingface.co/datasets/tblard/allocine/resolve/main/allocine/test-00000-of-00001.parquet
statut HTTP : 200
cache : data/cache/allocine_test.parquet (7580549 octets)
SHA256 : 0E313C31E2DB65EAE40072F525EB0BC3567817BAAD70A85F798836B1E5BE5A88
echantillon : 500 avis, graine 42

148 passed, 2 skipped, 1 warning in 52.64s
All checks passed!
Success: no issues found in 16 source files
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Le CSV `data/allocine_test_500.csv` est supprimé du dépôt.
> `agent/donnees.py` télécharge le parquet dans `data/cache/` (ignoré), vérifie la taille et
> le SHA256, tire l'échantillon avec la graine demandée et conserve les métadonnées. Chaque
> rapport enregistre la date et l'heure, l'URL réelle, le code HTTP, la graine, le SHA256 et
> les versions Playwright/Chromium. La version exposée par la cible est lue sur `/health`.

Capture : non applicable pour ce contrôle en ligne de commande.

### P3 - Générateur de scénarios depuis une spécification Markdown

```powershell
.venv\Scripts\agent-qa.exe generer --spec docs\specs\the-internet.md --sortie scenarios_the-internet --force
.venv\Scripts\agent-qa.exe run --cible the-internet --dossier-scenarios scenarios_the-internet --sortie reports\cli\the-internet\generation.json
.venv\Scripts\python -m pytest -q
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m mypy agent
```

**Attendu** : convertir une spécification lisible en scénarios JSON valides, sans modèle de
langage, refuser toute ligne inconnue et fournir un exemple réel sur The Internet.

**Obtenu** :

```text
Genere : scenarios_the-internet\01-ti1.json
Genere : scenarios_the-internet\02-ti2.json
Genere : scenarios_the-internet\03-ti3.json
Scenarios generes : 3

TI1 conforme 9927 ms (0 anomalie(s), 0 avertissement(s))
TI2 conforme 4182 ms (0 anomalie(s), 0 avertissement(s))
TI3 conforme 4423 ms (0 anomalie(s), 0 avertissement(s))
Resultat : 3/3 conformes

162 passed, 2 skipped, 1 warning in 52.88s
All checks passed!
Success: no issues found in 17 source files
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** `agent/generateur.py` analyse une spécification Markdown
> par règles déterministes, valide chaque scénario avec `schemas/scenario.schema.json` puis
> écrit les fichiers JSON. La commande `agent-qa generer` refuse d'écraser un dossier non vide
> sans `--force`. Les sorties `scenarios_*/` sont ignorées par Git. Le passage réel The
> Internet ci-dessus a été effectué une seule fois pour cet exemple.

Capture : non applicable pour ce contrôle en ligne de commande.

### P4 - Replis de sélecteurs et avertissements d'interface modifiée

```powershell
.venv\Scripts\python -m pytest tests\test_replis.py -q
.venv\Scripts\python -m pytest -q
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m mypy agent
```

**Attendu** : si le sélecteur principal disparaît après une modification de l'interface mais
qu'un repli fonctionne, produire un avertissement `interface_modifiee` sans anomalie ; échouer
seulement si tous les sélecteurs manquent.

**Obtenu** :

```text
2 passed in 4.89s

164 passed, 2 skipped, 1 warning in 57.81s
All checks passed!
Success: no issues found in 17 source files
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Les tests de bout en bout utilisent le serveur local
> `tests/fixtures/serveur_fautif.py` avec une page dont les anciens sélecteurs ont disparu.
> Le runner conserve `conforme: true`, remonte deux avertissements `interface_modifiee` et
> échoue avec `element_absent` lorsque tous les replis manquent. Le comportement existait déjà
> dans le cœur générique ; cette phase le verrouille par des tests de non-régression.

Capture : non applicable pour ce contrôle en ligne de commande.

### P5 - Rapports Markdown/HTML, historique et métriques

```powershell
.venv\Scripts\python -m pytest tests\test_report.py tests\test_api.py tests\test_client.py tests\test_interface.py -q
.venv\Scripts\python -m pytest -q
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m mypy agent api ui
```

**Attendu** : chaque rapport produit un JSON, un Markdown et un HTML cohérents ; l'API expose
l'historique et les métriques ; l'interface Streamlit permet de consulter les rapports passés
et les métriques agrégées sans relancer l'agent.

**Obtenu** :

```text
31 passed, 1 warning in 3.71s

171 passed, 2 skipped, 1 warning in 56.93s
All checks passed!
Success: no issues found in 23 source files
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** `ecrire_rapport` ajoute désormais les chemins `json`,
> `markdown` et `html` au rapport, calcule un verdict global et lie les captures en chemins
> relatifs. Les anomalies sont regroupées par catégorie et les avertissements de repli sont
> affichés séparément. Le HTML échappe les textes issus des scénarios. L'API expose
> `GET /rapports`, `GET /rapports/{id}` et `GET /metrics` ; l'interface affiche l'historique,
> le détail d'un rapport et les métriques. Les tests utilisent des dossiers temporaires et
> n'ajoutent aucune valeur aux métriques officielles.

Capture : non applicable pour ce contrôle en ligne de commande.

### P6 - Évaluation réelle, variabilité et démonstration des trois cibles

```powershell
.venv\Scripts\python scripts\evaluer_agent.py --graine 42 --taille 500
& .\scripts\demo.ps1
```

**Attendu** : trois exécutions réelles complètes avec la même graine et le même échantillon,
puis une démonstration reproductible des trois cibles avec captures, ports distincts et arrêt
propre des services. Les échecs, lenteurs et tailles d'échantillon doivent rester visibles.

**Obtenu** :

```text
Run 1 : 17/17 défauts, 0/5 faux positifs, total 21294 ms, moyenne 4258 ms, p95 5345 ms, évaluation 84148 ms
Run 2 : 17/17 défauts, 0/5 faux positifs, total 18561 ms, moyenne 3712 ms, p95 5910 ms, évaluation 79655 ms
Run 3 : 17/17 défauts, 0/5 faux positifs, total 17652 ms, moyenne 3530 ms, p95 5766 ms, évaluation 78908 ms

sentiment-app : API http://127.0.0.1:51224, UI http://127.0.0.1:51225
S1 conforme 134 ms (0 anomalie(s), 0 avertissement(s))
S2 anomalie 16433 ms (1 anomalie(s), 0 avertissement(s))
S3 anomalie 10802 ms (1 anomalie(s), 0 avertissement(s))
S4 anomalie 11219 ms (1 anomalie(s), 0 avertissement(s))
S5 anomalie 10071 ms (1 anomalie(s), 0 avertissement(s))
S6 anomalie 11166 ms (1 anomalie(s), 0 avertissement(s))
Cible : sentiment-app
Resultat : 1/6 conformes
SD1 conforme 4823 ms (0 anomalie(s), 0 avertissement(s))
SD2 conforme 4672 ms (0 anomalie(s), 0 avertissement(s))
Cible : sauce-demo
Resultat : 2/2 conformes
TI1 conforme 6901 ms (0 anomalie(s), 0 avertissement(s))
TI2 conforme 8528 ms (0 anomalie(s), 0 avertissement(s))
TI3 conforme 8612 ms (0 anomalie(s), 0 avertissement(s))
Cible : the-internet
Resultat : 3/3 conformes
Anomalies observees : sentiment-app
Arret propre : aucun nouveau processus python/uvicorn/streamlit/Chromium.
```

Variabilité sur trois runs : durée totale de 17 652 à 21 294 ms (médiane 18 561 ms, étendue
3 642 ms, soit 19,6 % de la médiane) ; durée moyenne par scénario de 3 530 à 4 258 ms ; p95 de
5 345 à 5 910 ms ; durée complète de l'évaluation de 78 908 à 84 148 ms. Les trois runs sont
sous les seuils de 120 s et de 25 s au p95. L'échantillon Allociné reste de 500 avis avec la
graine 42 ; au run 1, les 500 appels API sont valides, avec 80 `POSITIVE`, 26 `NEGATIVE` et
394 `INDETERMINE`. Le parquet source fait 7 580 549 octets et son SHA256 est
`0E313C31E2DB65EAE40072F525EB0BC3567817BAAD70A85F798836B1E5BE5A88`.

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Les fichiers `reports/evaluation_run_1.json` à
> `evaluation_run_3.json` et `reports/evaluation.json` contiennent les sorties réelles ; les
> anciennes métriques ont été archivées dans `$env:TEMP\agent-qa-metrics-avant-p6.json` avant
> de régénérer `reports/metrics.json`. Les trois runs détectent les 17 défauts documentés sans
> faux positif sur les 5 contrôles sains, mais cette variabilité ne doit pas être lue comme une
> garantie : l'échantillon Allociné reste limité à 500 avis et les sites tiers peuvent changer.
>
> Le premier essai générique de Sauce Demo a donné `0/2` : la cible utilisait
> `data-testid=inventory-item` alors que le site expose `data-test="inventory-item"`. Le
> correctif dans `cibles/sauce-demo.json`, verrouillé par un test de non-régression, donne
> `2/2` sur le nouvel essai. Le test générique de The Internet donne `3/3`.
>
> La démo locale `sentiment-app` donne `1/6` : les cinq scénarios UI dépassent le seuil absolu
> de 6 000 ms sous la charge de la machine (S2 à 16 433 ms, puis S3 à S6 entre 10 071 et
> 11 219 ms), alors que S1 répond en 134 ms. Ces lenteurs sont réelles et conservées dans le
> rapport `reports/demo/sentiment-app.json` ; aucun seuil n'a été relevé ni masqué. Les
> captures `docs/captures/demo-sentiment-app.png`, `demo-sauce-demo.png` et
> `demo-the-internet.png` proviennent de cette exécution. Mizane n'a pas été testé faute de
> `MIZANE_USER` et `MIZANE_PASSWORD`.

> **Brouillon à relire par Adam.** Les valeurs `S1` à `S6` ci-dessus sont celles du run historique
> du `2026-11-06` (`1/6`). Le rapport actuel `reports/demo/sentiment-app.json`, généré le
> `2026-11-16T21:30:57+00:00`, donne `3/6` conformes : `S1 49 ms`, `S2 7996 ms`, `S3 4936 ms`,
> `S4 5529 ms`, `S5 6136 ms`, `S6 6465 ms` ; `S2`, `S5` et `S6` dépassent le seuil inchangé de
> `6000 ms`.

![P6 : démonstration sentiment-app](captures/demo-sentiment-app.png)

![P6 : démonstration Sauce Demo](captures/demo-sauce-demo.png)

![P6 : démonstration The Internet](captures/demo-the-internet.png)

### P7 - Documentation générique et guide de démonstration

```powershell
.venv\Scripts\python -m pytest -q
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m mypy agent api ui
```

**Attendu** : un README qui décrit l'outil générique et non seulement les TP, un guide pour
ajouter une cible en cinq étapes, une démonstration reproductible en six étapes, et une mise
à jour des métriques réelles de la phase 6.

**Obtenu** :

```text
172 passed, 2 skipped, 1 warning in 114.75s (0:01:54)
All checks passed!
Success: no issues found in 23 source files
Liens locaux OK : README.md, docs/demo.md, docs/ajouter-une-cible.md, docs/tp2-evaluation.md
```

- [x] Conforme pour les livrables documentaires

**Commentaire** :

> **Brouillon à relire par Adam.** Le README est désormais centré sur l'agent générique :
> installation, commandes, cibles fournies, rapports, API, démonstration, données, limites et
> ajout d'une cible. Il renvoie vers les documents pédagogiques TP1 à TP6 sans les réécrire.
>
> `docs/ajouter-une-cible.md` décrit la procédure complète en cinq étapes : déclaration JSON,
> scénarios, sélecteurs nommés et replis, authentification par variables d'environnement,
> puis validation et tests. `docs/demo.md` décrit la démonstration en six étapes avec les
> sorties réelles, les trois captures et l'interprétation des lenteurs de `sentiment-app`.
> `docs/tp2-evaluation.md` utilise les trois runs de la phase 6, les 500 avis Allociné et la
> capture UI actualisée.
>
> Le contrôle de couverture de la CI (`--cov-fail-under=90`) mesure `82,94 %` après l'ajout
> des modules génériques. Ce point n'est pas documenté comme un succès et aucun seuil n'a été
> abaissé : il est transmis à la phase 8 pour être corrigé avant la livraison.

Capture : non applicable pour cette livraison de documentation.

### P8 - Couverture, version `1.0.0` et livraison

**Date** : 2026-11-08.

```powershell
.venv\Scripts\python -m pytest --cov=agent --cov=api --cov-fail-under=90 -q
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m mypy agent api ui
.venv\Scripts\python -m build
py -3.12 -m venv "$env:TEMP\agent-qa-install-1.0.0"
& "$env:TEMP\agent-qa-install-1.0.0\Scripts\python.exe" -m pip install dist\agent_qa-1.0.0-py3-none-any.whl
& "$env:TEMP\agent-qa-install-1.0.0\Scripts\agent-qa.exe" version
& "$env:TEMP\agent-qa-install-1.0.0\Scripts\agent-qa.exe" run --liste-cibles
```

**Attendu** : couverture supérieure ou égale à `90 %` sans modifier le seuil, version `1.0.0`
cohérente dans le paquet, la CLI et les tests, roue installable dans un environnement neuf.

**Obtenu** :

```text
191 passed, 2 skipped, 1 warning in 187.22s (0:03:07)
Required test coverage of 90% reached. Total coverage: 91.61%
All checks passed!
Success: no issues found in 23 source files
Successfully built agent_qa-1.0.0.tar.gz and agent_qa-1.0.0-py3-none-any.whl
agent-qa 1.0.0
sauce-demo - Site public Sauce Demo, utilise en lecture seule avec un compte de test fourni par variables d'environnement.
sentiment-app - Application locale de demonstration : API FastAPI et interface Streamlit en lecture seule.
the-internet - Site public The Internet, navigue en lecture seule sur des pages de demonstration.
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** La couverture était mesurée à `82,94 %` en phase 7. La cause
> principale était l'utilisation de la session Playwright synchrone : le greenlet associé
> perturbe la collecte dans les blocs UI, alors que les tests de repli passaient. Trois fichiers
> de tests sans navigateur réel ont été ajoutés : `tests/test_runner_sans_playwright.py`,
> `tests/test_navigateur_sans_playwright.py` et `tests/test_selecteurs_sans_playwright.py`, soit
> 19 tests unitaires supplémentaires. La couverture atteint `100 %` pour `agent/browser.py` et
> `agent/selecteurs.py`, `97 %` pour `agent/runner.py` et `91,61 %` au total. Le seuil
> `--cov-fail-under=90` n'a pas été modifié.
>
> La version passe à `1.0.0` dans `pyproject.toml`, `agent/__init__.py` et le test de la CLI.
> Le README affiche les résultats réels, et `docs/tp6-livraison.md` porte un bandeau d'archive
> pour conserver ses mesures `0.6.0` sans les confondre avec la livraison finale.
>
> La roue `agent_qa-1.0.0-py3-none-any.whl` fait 62 546 octets et l'archive source
> `agent_qa-1.0.0.tar.gz` 83 636 octets. Leurs SHA256 sont respectivement
> `AEF2333670BC612C4E3F75D6EF661799F6673506C53DD35CCB7F41E0CE9069C7` et
> `742244878491569D6A3DFEEE1E4E2B751D7CDE0BB7338912829AE17A450E5493`. L'installation
> dans un environnement Python 3.12 neuf affiche `agent-qa 1.0.0` et liste les trois cibles
> livrées. Après ce commit, la branche est fusionnée dans `main`, le tag `v1.0.0` est créé et
> poussé avec `main`, puis le ZIP de livraison est régénéré avec ses contrôles de hash et de
> droits.

Capture : non applicable pour cette livraison de paquet.

### P9 - Explorateur de sites et validations réelles

**Date** : 2026-11-09.

```powershell
.venv\Scripts\python -m pytest tests\test_reseau.py -q
.venv\Scripts\python -m pytest --cov=agent --cov=api --cov-fail-under=90 -q
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m mypy agent api ui
.venv\Scripts\agent-qa.exe explorer https://the-internet.herokuapp.com/ --profondeur 2 --max-pages 20 --sortie reports\explo\the-internet
.venv\Scripts\agent-qa.exe explorer http://uitestingplayground.com/ --profondeur 2 --max-pages 20 --sortie reports\explo\uitestingplayground
.venv\Scripts\agent-qa.exe explorer http://127.0.0.1:8501/ --profondeur 2 --max-pages 20 --sortie reports\explo\sentiment-app
```

**Attendu** : un explorateur générique limité aux domaines autorisés, respectueux de
`robots.txt`, sans soumission de formulaire, avec vérification de propriété, rapports
JSON/Markdown/HTML et captures ; des validations réelles sur The Internet,
UITestingPlayground et `sentiment-app`.

**Obtenu** :

```text
5 passed in 46.28s
220 passed, 5 skipped, 1 warning in 161.98s (0:02:41)
Required test coverage of 90% reached. Total coverage: 91.16%
All checks passed!
Success: no issues found in 24 source files

The Internet : 20 pages, 19 anomalies, 60 144 ms, 20 captures
UITestingPlayground : 20 pages, 0 anomalie, 68 078 ms, 20 captures
sentiment-app : 1 page, 0 anomalie, 5 355 ms, 1 capture
```

- [x] Conforme pour l'exploration et les validations réelles

**Commentaire** :

> **Brouillon à relire par Adam.** L'explorateur parcourt uniquement l'origine de départ,
> refuse les pages interdites par `robots.txt` et ne soumet aucun formulaire. Il vérifie la
> propriété par liste blanche, fichier `.well-known` ou balise meta ; le jeton reste hors du
> dépôt et n'apparaît jamais dans le rapport.
>
> La première exploration de The Internet comptait `309` anomalies, dominées par `143`
> requêtes tierces Optimizely en échec et `147` erreurs console génériques
> `Failed to load resource`. Ces signaux concernent des tiers et non le site évalué. Le
> filtrage les retire du compteur d'anomalies tout en les conservant dans
> `details.ressources_tierces_echouees` et dans une section dédiée des rapports. Le résultat
> final est de `19` anomalies : `6` contenus inattendus, `2` éléments absents, `10` erreurs
> HTTP et `1` lenteur. Aucun seuil n'a été changé.
>
> UITestingPlayground en HTTPS est bloqué depuis cet environnement par un certificat dont le
> nom ne correspond pas à l'hôte (`net::ERR_CERT_COMMON_NAME_INVALID`,
> `SSLCertVerificationError`, `SEC_E_WRONG_PRINCIPAL`). L'URL HTTP répond `200` et a été
> explorée sans activer de contournement TLS ; l'échec HTTPS reste documenté.
>
> `sentiment-app` a été démarrée localement, explorée en lecture seule, puis arrêtée. Le test
> de navigateur local sans Internet et les tests réseau optionnels passent. Le seuil de
> couverture `90 %` reste inchangé.

![P9 : formulaire d'exploration](captures/explo-formulaire.png)

![P9 : exploration en cours](captures/explo-en-cours.png)

![P9 : rapport d'exploration](captures/explo-rapport.png)

![P9 : captures locales](captures/explo-captures.png)

### P10 - Documentation, version `1.1.0` et livraison

**Date** : 2026-11-09.

```powershell
.venv\Scripts\python -m pytest --cov=agent --cov=api --cov-fail-under=90 -q
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m mypy agent api ui
.venv\Scripts\python -m build
py -3.12 -m venv "$env:TEMP\agent-qa-install-1.1.0"
& "$env:TEMP\agent-qa-install-1.1.0\Scripts\python.exe" -m pip install dist\agent_qa-1.1.0-py3-none-any.whl
& "$env:TEMP\agent-qa-install-1.1.0\Scripts\agent-qa.exe" version
& "$env:TEMP\agent-qa-install-1.1.0\Scripts\agent-qa.exe" run --liste-cibles
& "$env:TEMP\agent-qa-install-1.1.0\Scripts\agent-qa.exe" explorer --help
```

**Attendu** : documentation de l'explorateur, captures Streamlit versionnées, version `1.1.0`
cohérente dans le paquet, la CLI et les tests, roue installable dans un environnement neuf.

**Obtenu** :

```text
220 passed, 5 skipped, 1 warning in 125.68s (0:02:05)
Required test coverage of 90% reached. Total coverage: 91.16%
All checks passed!
Success: no issues found in 24 source files
Successfully built agent_qa-1.1.0.tar.gz and agent_qa-1.1.0-py3-none-any.whl
agent-qa 1.1.0
sauce-demo - Site public Sauce Demo, utilise en lecture seule avec un compte de test fourni par variables d'environnement.
sentiment-app - Application locale de demonstration : API FastAPI et interface Streamlit en lecture seule.
the-internet - Site public The Internet, navigue en lecture seule sur des pages de demonstration.
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Le README, `docs/explorateur.md` et `data/SOURCES.md`
> documentent le périmètre, les garde-fous, les commandes, l'API, l'interface et les résultats
> réels. Quatre captures Streamlit sont versionnées : formulaire, exploration en cours,
> rapport et captures locales.
>
> La version passe à `1.1.0` dans `pyproject.toml`, `agent/__init__.py`, le test de la CLI et
> l'en-tête de l'explorateur. La roue `agent_qa-1.1.0-py3-none-any.whl` fait 75 676 octets et
> l'archive source `agent_qa-1.1.0.tar.gz` 102 172 octets. Leurs SHA256 sont respectivement
> `7EC6C4A25632132C90D85570916C536DF67352EEEA0FF8283D17C71453949EE2` et
> `8C2769C1892199C35ACD80097B04048178685906DAA32217E270848A38751605`. L'installation dans
> un environnement Python 3.12 neuf affiche `agent-qa 1.1.0`, liste les trois cibles et
> présente l'aide de la commande `explorer`.
>
> Le tag `v1.0.0` reste intact et téléchargeable comme livraison de secours. Après ce commit,
> la branche `exploration` est fusionnée dans `main`, le tag `v1.1.0` est créé et poussé, puis
> le ZIP de livraison est régénéré avec ses contrôles de hash et de droits.

Capture : non applicable pour cette livraison de documentation et de paquet.

### P11 - Robustesse des téléchargements et version `1.1.1`

**Date** : 2026-11-11.

```powershell
.venv\Scripts\python -m pytest tests\test_explorateur_local.py tests\test_explorateur_sans_playwright.py tests\test_cli.py tests\test_api_exploration.py -q
.venv\Scripts\python -m pytest --cov=agent --cov=api --cov-report=term-missing --cov-fail-under=90 -q
.venv\Scripts\python -m ruff check agent\explorateur.py agent\cli.py api\main.py tests\test_explorateur_local.py tests\test_explorateur_sans_playwright.py tests\test_cli.py tests\test_api_exploration.py
.venv\Scripts\python -m mypy agent api ui
.venv\Scripts\agent-qa.exe explorer https://the-internet.herokuapp.com/ --profondeur 2 --max-pages 100 --timeout-ms 30000 --delai 1 --max-liens-par-page 5 --sortie reports\explo\the-internet-max100
```

**Attendu** : un lien de téléchargement ne doit plus interrompre l'exploration ; les rapports
doivent rester écrits en cas d'interruption ; un run complémentaire à `100` pages doit
terminer avec un code de sortie `0`.

**Obtenu** :

```text
Avant correctif : 4 tests ajoutés échouent (FFFF)
Après correctif : 4 passed in 6.89s
Tests ciblés : 35 passed, 1 warning in 18.25s
Suite complète : 222 passed, 5 skipped, 1 warning
Couverture : 91.07 %
ruff : All checks passed!
mypy : Success: no issues found in 24 source files

The Internet, 20 pages : 20 pages, 19 anomalies, 60 144 ms, 20 captures
The Internet, 100 pages : 100 pages, 55 anomalies, 311 242 ms, 100 captures
Catégories 100 pages : contenu_inattendu 22, element_absent 2, erreur_http 29, page_cassee 2
Ressources non explorées : 39
Pages non explorées : 18
Erreurs de navigation : 0
Code de sortie : 0
```

- [ ] Non conforme pour la détection de `D17` en exploration : l'URL `/slow_external` n'a pas été visitée au run à 100 pages ; la robustesse des téléchargements et les validations locales restent conformes.

**Commentaire** :

> **Brouillon à relire par Adam.** L'exploration s'arrêtait sur un lien de téléchargement ;
> corrigé en v1.1.1. Playwright levait `Page.goto: Download is starting`, la commande sortait
> en erreur et aucun rapport complet n'était écrit. Le lien est maintenant noté « ressource
> téléchargeable, non explorée », la page suivante est traitée et un rapport partiel reste
> écrit si une interruption survient. La CLI retourne `1` sur interruption, sinon `0`.

> **Brouillon à relire par Adam.** Les deux runs The Internet sont conservés côte à côte. Le
> second est un run complémentaire, il ne remplace pas la référence à `20` pages.

| Run | Pages | Anomalies | Durée | Captures | Ressources ignorées | Pages non explorées |
|---|---:|---:|---:|---:|---:|---:|
| Référence, 20 pages | 20 | 19 | 60 144 ms | 20 | non mesuré | 62 |
| Run complémentaire, limite relevée | 100 | 55 | 311 242 ms | 100 | 39 | 18 |

> **Brouillon à relire par Adam.** Classement des `19` anomalies du run de référence :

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

> **Brouillon à relire par Adam.** Total : `11 (a)`, `4 (b)` liées à `D16`, `4 (c)` non
> expliquées. Aucun taux de précision global n'est calculé : la vérité terrain ne couvre que
> `D16` et `D17`, et `D17` (`slow_external`) n'a pas été observé dans les runs à `20` et `100`
> pages.

D17 non détecté par l'explorateur au run à 100 pages ; cause : l'URL `https://the-internet.herokuapp.com/slow_external` n'apparaît dans aucun lien découvert (0 occurrence dans `exploration.json`), donc aucune page ni requête correspondante n'a été visitée, avec aucun temps ni code HTTP mesurés pour D17 ; seules `/slow` (450 ms, statut 200) et `/slow_api` (331 ms, statut 200) ont été visitées en profondeur 1, et ni le délai de 30 000 ms, ni la limite de 5 liens par page, ni l'ordre de parcours n'ont écarté une occurrence existante.

> **Brouillon à relire par Adam.** Limites constatées : un `401` n'est pas distingué d'une
> vraie erreur HTTP ; les défauts d'interaction de UITestingPlayground ne sont pas détectés ;
> `sentiment-app` n'expose qu'une page ; quatre tests ont échoué une fois sous forte charge
> (`100 %` CPU, `86,5 %` RAM) puis ont passé en relance, sans reproduction. Après GO, la
> branche a été fusionnée et la version est passée à `1.1.1` ; le tag, le build et
> l'installation temporaire sont contrôlés ensuite.

Capture : voir les captures du run dans `reports/explo/the-internet-max100/`.

### P12 - Qualité finale et reproductibilité

```powershell
.venv\Scripts\python -m pytest --cov=agent --cov=api --cov-report=term-missing --cov-fail-under=90 -q
.venv\Scripts\python -m pytest --cov=agent --cov=api --cov-report=term-missing --cov-fail-under=90 -q
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m mypy agent api ui
$env:PATH = "$PWD\.venv\Scripts;$env:PATH"
pre-commit run --all-files
```

**Attendu** : deux exécutions consécutives de la suite complète sans échec, couverture au moins égale à `90 %` sans modifier le seuil, aucune remarque de ruff, aucune erreur de typage et les hooks pre-commit au vert.

**Obtenu** :

```text
Exécution 1 : 222 passed, 5 skipped, 1 warning in 96.33s (0:01:36)
Exécution 2 : 222 passed, 5 skipped, 1 warning in 97.17s (0:01:37)
Couverture : 91,07 % (2854 instructions, 255 manquées), seuil 90 % inchangé
ruff : All checks passed!
mypy : Success: no issues found in 24 source files
pre-commit : ruff Passed ; mypy Passed
```

- [x] Conforme

**Commentaire** :

Les deux deadlines Hypothesis à l'origine de l'échec intermittent observé sous charge ont été désactivées uniquement pour les deux tests concernés ; les seuils applicatifs restent inchangés. Les deux exécutions consécutives donnent les mêmes compteurs et la même couverture.

Capture : non applicable pour ces contrôles en ligne de commande.

## Difficultés rencontrées

| Commande | Message | Cause | Solution |
|---|---|---|---|
| `.venv\Scripts\python -m pip install -r requirements.txt` | `ModuleNotFoundError: No module named 'pyarrow'` au téléchargement Allociné | Le paquet n'était pas déclaré dans les dépendances. | Ajout de `pyarrow==17.0.0` dans `requirements.txt` et `pyproject.toml`, puis installation dans le `.venv`. |
| `.venv\Scripts\python scripts\evaluer_agent.py` | D15 mesuré à environ 54 ms alors que l'inventaire met cinq secondes | La mesure s'arrêtait à `wait_for_url`, avant le rendu des produits. | Mesure déplacée sur la visibilité de `[data-test="inventory-item"]` ; trois essais donnent 5 146, 5 113 et 5 153 ms. |
| `.venv\Scripts\python scripts\evaluer_agent.py` | D10 non détecté sur un run intermédiaire | La connexion rendait la main avant le chargement de la liste `visual_user`. | `_login()` attend le premier `[data-test="inventory-item"]` visible ; cinq essais V1 détectent D10 à D13. |
| `.venv\Scripts\python scripts\evaluer_agent.py` | Durée complète de 123 à 140 secondes | D17 attend environ 32 secondes et 500 appels Allociné sont exécutés à chaque run. | Le seuil de 120 secondes reste appliqué aux cinq contrôles sains ; la durée complète est reportée séparément. |
| `.venv\Scripts\python scripts\evaluer_agent.py` | Contrôle UI Allociné à 22 780 ms au run 1 | Le premier rendu Streamlit et l'analyse de l'avis sont plus lents que 20 secondes. | Aucun seuil automatisé modifié ; le dépassement du seuil indicatif de 20 secondes par contrôle est documenté dans les limites. |
| `.venv\Scripts\python -m streamlit run ui/app.py` | `use_container_width` est déprécié | Streamlit 1.67.0 demande le nouveau paramètre de largeur. | Remplacement par `width="stretch"` dans `ui/app.py`, puis recapture des quatre écrans. |
| `icacls ... /grant "$env:USERNAME:(OI)(CI)F"` | `Paramètre non valide «(OI)(CI)F»` | PowerShell interprète mal la variable suivie de deux-points. | Utilisation de `"$($env:USERNAME):(OI)(CI)F"` ; les droits sont appliqués à tous les fichiers. |
| `agent-qa explorer https://uitestingplayground.com/` | `Page.goto: net::ERR_CERT_COMMON_NAME_INVALID` | Le certificat présenté ne correspond pas au nom d'hôte demandé depuis cet environnement ; `urllib` et `curl` échouent aussi. | L'échec HTTPS reste documenté ; l'exploration réelle utilise `http://uitestingplayground.com/`, qui répond `200`, sans option d'ignorance TLS. |
| `.venv\Scripts\python -m pytest --cov` | `DeadlineExceeded` : `267,61 ms` mesurés contre `200 ms` | La durée des deux tests Hypothesis dépend de la charge machine ; la relance isolée passe en `5,44 s`. | `@settings(deadline=None)` ajouté uniquement à `test_valider_scenario_refuse_identifiant_vide` et `test_valider_scenario_refuse_duree_non_positive` ; aucun seuil applicatif modifié. |
| `.venv\Scripts\agent-qa.exe explorer ... --max-pages 100` | `D17` non détecté | L'URL `/slow_external` n'est dans aucun lien découvert ; seules `/slow` et `/slow_api` ont été visitées. | Diagnostic écrit dans `docs/explorateur.md` et dans le bloc P11 ; aucun nouveau passage sur un site tiers. |
| `.venv\Scripts\pytest tests\test_explorateur_local.py` | `Page.goto: Download is starting` avant v1.1.1 | Un lien de téléchargement interrompait l'exploration et empêchait le rapport complet. | Correctif fusionné en v1.1.1 : lien classé « ressource téléchargeable, non explorée », exploration poursuivie, rapport partiel conservé. |
| `gh run list --limit 5` | `5 × startup_failure`, `0 s` | GitHub indique « This run likely failed because of a workflow file issue. » ; aucun log n'est téléchargé, la facturation n'est pas établie. | Les contrôles locaux `pytest`, `ruff`, `mypy` et `pre-commit` sont exécutés et documentés ; la CI distante reste non exécutable depuis cet environnement. |

## Bilan du TP1

> **Brouillon à relire par Adam.** Le dépôt `agent-qa` est initialisé avec l'environnement Python 3.12, Playwright 1.62.0 et Chromium 1234 déjà présent. Les trois fiches de cadrage, les tests de structure, le smoke test réel et la capture Streamlit sont en place, avec `20 passed`, `ruff` et `mypy` sans remarque.

## Bilan du TP3

> **Brouillon à relire par Adam.** Les tests de l'API donnent `9 passed` ; les appels réels donnent `GET /health` en HTTP `200`, `POST /runs` en HTTP `202`, `GET /runs/run-0001` en HTTP `200` et `S1` conforme en `101 ms`. La capture réelle de `/docs` fait `41 973` octets. La suite complète donne `74 passed, 2 skipped, 1 warning in 41.08s`, `ruff` sans remarque et `mypy` sans erreur sur `12` fichiers.

## Bilan du TP4

> **Brouillon à relire par Adam.** Les tests de limites donnent `19 passed, 1 warning in 24.06s`. La couverture mesurée au TP4 est `92 %` sur `1 053` instructions avec `87` manquées, pour `108 passed, 2 skipped, 1 warning in 76.23s` (valeur historique ; valeur actuelle `91,07 %`). Sur trois runs, le seuil absolu produit `5` faux positifs par run et le seuil relatif `0` faux positif par run, avec des durées de `42 934 / 40 363 / 40 605 ms` en absolu et `38 970 / 37 184 / 37 505 ms` en relatif. Les seuils `2000 ms`, `6000 ms` et le facteur `3.0` restent ceux du cadrage.

## Bilan du TP5

> **Brouillon à relire par Adam.** Les tests du client et des fonctions Streamlit donnent `11 passed in 1.12s`. Les quatre captures Playwright font `63 828`, `48 645`, `80 055` et `72 669` octets. Le run réel depuis l'interface contient `6` scénarios, `3` conformes et `3` anomalies, avec des durées de `176 / 13 789 / 10 550 / 8 515 / 5 371 / 5 214 ms`. La suite complète donne `119 passed, 2 skipped, 1 warning in 56.44s` et une couverture de `92 %` au TP5 (valeur historique ; valeur actuelle `91,07 %`).

## Bilan du TP6

> **Brouillon à relire par Adam.** Les trois runs finaux donnent `17/17` défauts détectés sur `17` documentés et `0/5` faux positifs sur `5` contrôles sains à chaque run ; les durées des contrôles sont `21 294 / 18 561 / 17 652 ms`, le p95 `5 345 / 5 910 / 5 766 ms` et la durée complète `84 148 / 79 655 / 78 908 ms`. La démo actuelle `reports/demo/sentiment-app.json` donne `3/6` conformes, avec `S2 7996 ms`, `S5 6136 ms` et `S6 6465 ms` au-dessus du seuil inchangé de `6000 ms` ; le run historique du `2026-11-06` était à `1/6`. La suite complète est à `222 passed, 5 skipped` avec une couverture de `91,07 %`.

## Contrôle de conformité du journal et des chiffres

> **Brouillon à relire par Adam.** Les `43` cases initiales du journal ont été revérifiées : `42` restent `[x]`, la case P11 est repassée `[ ]` parce que `D17` n'a pas été détecté par l'explorateur au run à 100 pages. Les blocs T10, T11, P7, P8, P10 et P11 ont reçu le champ capture manquant ; `13` liens d'images ont été contrôlés, avec `0` lien cassé. La section « Difficultés rencontrées » est à jour avec la charge machine et les deadlines Hypothesis, le lien de téléchargement corrigé en v1.1.1, la CI GitHub Actions en `startup_failure` et l'absence de HTTPS valide sur UITestingPlayground.
>
> Écarts de chiffres corrigés : `docs/tp6-livraison.md` (`92 %` qualifié « valeur historique au TP6 » et `91,07 %` ajouté), `docs/tp4-qualite.md` et `docs/tp5-interface.md` (`92 %` qualifié historique), Bilan TP2 du journal (durées finales remplacées par `21 294 / 18 561 / 17 652 ms`, p95 `5 345 / 5 910 / 5 766 ms`, évaluation `84 148 / 79 655 / 78 908 ms`), bloc P6 (démo actuelle `3/6` ajoutée à côté du run historique `1/6`). `README.md` affiche déjà la version `1.1.1`, `222 passed, 5 skipped`, `91,07 %` et les trois runs de `reports/metrics.json` : aucun écart restant relevé.

## Usage d'outils d'IA

Ce projet a été réalisé avec l'aide d'un assistant IA (OpenCode) pour le code, les tests et des brouillons de documentation. Les contenus ont été relus et adaptés par Adam Chouikh.
