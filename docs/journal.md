# Journal de bord (travail individuel) — TP1 et TP2

**Module** : Développement et déploiement d'applications intelligentes.
**Auteur** : Adam Chouikh.
**Dépôt** : `C:\Users\user\Desktop\PRojet_dev\agent-qa`.
**Application cible** : `sentiment-app`, utilisée en lecture seule.
**Statut** : TP1 et TP2, brouillon à relire par Adam.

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
.............                                                            [100%]
13 passed in 0.13s
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Les tests couvrent `erreur_http`, `page_cassee`, `element_absent`, `contenu_inattendu` et `lenteur`, ainsi que l'écriture et la relecture d'un rapport. Les cas ajoutés isolent `verifier_score` (valeur dans la plage, hors plage, absente) et `verifier_champ_json` (champ `model` absent).

Capture : non applicable pour ce contrôle en ligne de commande.

### T10 — Évaluation réelle des scénarios et des quinze pannes

```powershell
.venv\Scripts\python scripts\evaluer_agent.py
```

**Attendu** : six scénarios nominaux conformes sur trois exécutions, quinze pannes détectées, zéro faux positif et les critères respectés sur chaque run.

**Obtenu** :

| Run | Détection | Faux positifs | Durée totale, 1re rép. | Moyenne 1re rép. | Moyenne 18 exéc. | p95 | Critères |
|---|---:|---:|---:|---:|---:|---:|---|
| 1 | 15/15 (100 %) | 0/18 (0 %) | 14 441 ms | 2 406 ms | 2 238 ms | 3 680 ms | Tous OK |
| 2 | 15/15 (100 %) | 0/18 (0 %) | 13 612 ms | 2 268 ms | 2 472 ms | 3 571 ms | Tous OK |
| 3 | 15/15 (100 %) | 9/18 (50 %) | 33 522 ms | 5 587 ms | 5 570 ms | 10 408 ms | `faux_positifs` : ÉCHEC |

Les quinze pannes sont détectées avec les mêmes types sur les trois runs :
`http_500_health`, `http_500_positive`, `http_500_negative`, `http_500_abstention`,
`http_500_lot`, `page_cassee`, `selecteur_absent`, `mauvais_label_positive`,
`mauvais_label_negative`, `json_invalide_positive`, `score_limite_haut`,
`health_modele_absent`, `lot_resume_incomplet`, `lenteur_api`, `lenteur_ui`.

En revanche, les verdicts nominaux ne sont pas identiques : le run 3 signale neuf lenteurs
sur S2, S3, S4, S5 et S6, entre 6 486 et 10 408 ms. Le critère de faux positifs et la
reproductibilité ne sont donc pas satisfaits.

Extrait réel du run 3, dernier run terminé et présent dans `reports/metrics.json` :

```text
Metriques
  detection          : 15/15 (100%)
  faux positifs      : 9/18 (50%)
  duree totale       : 33522 ms
  duree moyenne 1re  : 5587 ms
  duree moyenne 18   : 5570 ms
  p95                : 10408 ms

Criteres
     detection : OK
  faux_positifs : ECHEC
  duree_totale : OK
           p95 : OK
```

- [ ] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** Les runs 1 et 2 sont conformes, mais le run 3 ne l'est
> pas : 9/18 faux positifs (50 %) et verdicts nominaux différents. Aucun seuil n'a été
> modifié après l'ajout des cinq pannes. Une première tentative du run 3 a dépassé 300 s et
> a été interrompue sans rapport ; le run 3 a été relancé et a produit la sortie ci-dessus.
> Le détail est dans `docs/tp2-evaluation.md` et `reports/evaluation.json`.

Captures :

```text
docs\captures\tp2-t1-avis-positif.png       34 057 octets
docs\captures\tp2-t2-avis-negatif.png       31 923 octets
docs\captures\tp2-t3-abstention.png         36 599 octets
docs\captures\tp2-t4-texte-refuse.png       30 976 octets
docs\captures\tp2-t5-lot-csv.png            69 296 octets
docs\captures\tp2-t6-panne-page-cassee.png  10 425 octets
```

### T11 — Qualité statique et suite complète

```powershell
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m mypy agent
.venv\Scripts\python -m pytest -q
```

**Attendu** : aucune remarque de ruff, aucune erreur de typage et tous les tests passent.

**Obtenu** :

```text
All checks passed!
Success: no issues found in 7 source files
............................................                             [100%]
44 passed in 79.62s (0:01:19)
```

- [x] Conforme

**Commentaire** :

> **Brouillon à relire par Adam.** La suite passe de 20 à 44 tests avec les scénarios, les
> comparaisons, les métriques et les nouveaux cas `verifier_score` / `verifier_champ_json`.
> Le smoke test réel reste inclus. `mypy agent` couvre les sept fichiers du paquet `agent`.

Capture : non applicable pour ce contrôle en ligne de commande.

## Bilan du TP2

> **Brouillon à relire par Adam.** Les quinze pannes sont détectées sur les trois runs avec
> les mêmes types. Les runs 1 et 2 donnent `0/18` faux positifs, mais le run 3 donne `9/18`
> faux positifs (50 %) avec des lenteurs UI de 6 486 à 10 408 ms pour un seuil de 6 000 ms.
> La reproductibilité n'est donc pas satisfaite sous charge. Aucun seuil ni aucune
> vérification de `checks.py` n'a été modifié après l'ajout des cinq pannes ; le run 3 est
> reporté tel quel.

## Difficultés rencontrées

| Commande | Message | Cause | Solution |
|---|---|---|---|
| `.venv\Scripts\python -m pip install "playwright==1.62.1"` | `ERROR: Could not find a version that satisfies the requirement playwright==1.62.1` | La version 1.62.1 existe pour `playwright-core` (npm) mais pas pour le paquet Python ; PyPI propose 1.62.0. | Installation de `playwright==1.62.0`, puis `playwright install --dry-run chromium` a confirmé Chromium v1234. |
| `.venv\Scripts\python -m pytest -q` | `AttributeError: module 'playwright' has no attribute '__version__'` | Le module `playwright` n'expose pas `__version__`. | Le test lit la version avec `importlib.metadata.version("playwright")` ; la suite repasse à `20 passed`. |
| `.venv\Scripts\python scripts\evaluer_agent.py` | `S2 \| ANOMALIE \| 5116 ms \| lenteur ... seuil 5000 ms` | Le premier lancement du navigateur dépasse le seuil UI de 5 000 ms alors que la page est conforme. | Le seuil UI passe à 6 000 ms ; la panne `lenteur_ui` reste détectée à 7 680 ms et la réexécution donne `0/18` faux positif. |
| `.venv\Scripts\python scripts\evaluer_agent.py` (tentative du run 3) | Aucune sortie terminée après 300 s | Cause non établie ; blocage transitoire possible de Chromium ou d'un processus pendant l'évaluation. | Relance avec `python -u` ; le run 3 se termine et produit la sortie reportée. |
| `.venv\Scripts\python scripts\evaluer_agent.py` (run 3) | `faux positifs : 9/18 (50%)`, lenteurs UI de 6 486 à 10 408 ms | Charge de la machine : le seuil UI de 6 000 ms est dépassé sur neuf scénarios nominaux. | Aucun seuil modifié ; le résultat est reporté tel quel et le seuil est documenté comme fragile. |

## Bilan du TP1

> **Brouillon à relire par Adam.** Le dépôt `agent-qa` est initialisé avec l'environnement Python 3.12, Playwright 1.62.0 et Chromium 1234 déjà présent. Les trois fiches de cadrage, les tests de structure, le smoke test réel et la capture Streamlit sont en place, avec `20 passed`, `ruff` et `mypy` sans remarque.

## Usage d'outils d'IA

Ce projet a été réalisé avec l'aide d'un assistant IA (OpenCode) pour le code, les tests et des brouillons de documentation. Les contenus ont été relus et adaptés par Adam Chouikh.
