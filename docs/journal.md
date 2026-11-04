# Journal de bord (travail individuel) — TP1

**Module** : Développement et déploiement d'applications intelligentes.
**Auteur** : Adam Chouikh.
**Dépôt** : `C:\Users\user\Desktop\PRojet_dev\agent-qa`.
**Application cible** : `sentiment-app`, utilisée en lecture seule.
**Statut** : TP1, brouillon à relire par Adam.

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

## Difficultés rencontrées

| Commande | Message | Cause | Solution |
|---|---|---|---|
| `.venv\Scripts\python -m pip install "playwright==1.62.1"` | `ERROR: Could not find a version that satisfies the requirement playwright==1.62.1` | La version 1.62.1 existe pour `playwright-core` (npm) mais pas pour le paquet Python ; PyPI propose 1.62.0. | Installation de `playwright==1.62.0`, puis `playwright install --dry-run chromium` a confirmé Chromium v1234. |
| `.venv\Scripts\python -m pytest -q` | `AttributeError: module 'playwright' has no attribute '__version__'` | Le module `playwright` n'expose pas `__version__`. | Le test lit la version avec `importlib.metadata.version("playwright")` ; la suite repasse à `20 passed`. |

## Bilan du TP1

> **Brouillon à relire par Adam.** Le dépôt `agent-qa` est initialisé avec l'environnement Python 3.12, Playwright 1.62.0 et Chromium 1234 déjà présent. Les trois fiches de cadrage, les tests de structure, le smoke test réel et la capture Streamlit sont en place, avec `20 passed`, `ruff` et `mypy` sans remarque.

## Usage d'outils d'IA

Ce projet a été réalisé avec l'aide d'un assistant IA (OpenCode) pour le code, les tests et des brouillons de documentation. Les contenus ont été relus et adaptés par Adam Chouikh.
