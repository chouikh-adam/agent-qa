# TP5 : interface Streamlit de l'agent QA
> Document rédigé avec l'aide d'un assistant IA (OpenCode) et relu par Adam Chouikh.


**Projet** : n°13, module « Développement et déploiement d'applications intelligentes ».
**Auteur** : Adam Chouikh.
**Statut du document** : version remise pour évaluation.
**Date des mesures** : 2026-11-07.


## Objectif

Le TP5 ajoute une interface locale qui permet de lancer les scénarios de l'agent et de
consulter leur rapport sans passer par `curl.exe`. Elle s'appuie uniquement sur l'API
FastAPI du TP3 : l'interface ne lance pas Playwright directement et ne modifie pas
`sentiment-app`.

Les quatre écrans vérifiés sont :

1. l'accueil avec l'état de l'API et le choix des scénarios ;
2. un run en cours avec son statut ;
3. le rapport terminé avec le tableau des scénarios et les anomalies ;
4. le message affiché lorsque l'API de l'agent est injoignable.

## Composants

### Client HTTP

`ui/client.py` utilise seulement la bibliothèque standard (`urllib.request`) et expose :

- `sante(base_url)` pour `GET /health` ;
- `lancer_run(base_url, cible, scenarios)` pour `POST /runs` ;
- `lire_run(base_url, identifiant)` pour `GET /runs/{id}` ;
- `ErreurClient`, qui transforme les erreurs HTTP, réseau et JSON en message lisible.

Les identifiants de run sont encodés avant d'être placés dans l'URL.

### Interface

`ui/app.py` contient les fonctions pures `statut_lisible`, `lignes_resultats`,
`resume_rapport` et `message_api_injoignable`, puis la fonction Streamlit `main()`.

L'interface propose :

- une URL d'API modifiable dans la barre latérale, avec
  `AGENT_QA_API_URL` comme valeur par défaut ;
- le contrôle de santé et la liste des cibles autorisées ;
- une liste de scénarios `S1` à `S6`, tous sélectionnés par défaut ;
- le lancement du run et l'affichage de son identifiant ;
- un bouton de rafraîchissement tant que le run est en attente ou en cours ;
- le tableau des résultats, les compteurs conformes/anomalies et un dépliant par anomalie ;
- un message explicite avec la commande de démarrage si l'API est injoignable.

Le tableau utilise `width="stretch"` ; l'ancien paramètre `use_container_width` n'est plus
utilisé et l'avertissement de dépréciation Streamlit a disparu.

## Démarrage local

Dans l'application cible, démarrer l'API et la page Streamlit :

```powershell
.venv\Scripts\python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
.venv\Scripts\python -m streamlit run ui/app.py --server.address 127.0.0.1 --server.port 8501
```

Dans le dépôt `agent-qa`, démarrer l'API de l'agent puis son interface :

```powershell
.venv\Scripts\python -m uvicorn api.main:app --host 127.0.0.1 --port 8100
.venv\Scripts\python -m streamlit run ui/app.py --server.address 127.0.0.1 --server.port 8502
```

L'interface est ensuite disponible sur `http://127.0.0.1:8502`.

## Tests réels

Commande exécutée :

```powershell
.venv\Scripts\python -m pytest tests\test_client.py tests\test_interface.py -q
```

Sortie réelle :

```text
11 passed in 1.12s
```

Les tests couvrent les URL et méthodes HTTP, l'encodage de l'identifiant, les erreurs
`422`, réseau et JSON invalide, ainsi que les fonctions pures de l'interface.

Suite complète et qualité :

```powershell
.venv\Scripts\python -m pytest --cov=agent --cov=api --cov-report=term-missing -q
.venv\Scripts\ruff check .
.venv\Scripts\mypy agent api ui
```

```text
TOTAL                   1053     87    92%
119 passed, 2 skipped, 1 warning in 56.44s

All checks passed!
Success: no issues found in 17 source files
```

La couverture de `92 %` au TP5 (valeur historique), contre `91,07 %` actuellement, porte sur
`agent/` et `api/`, comme au TP4. Les tests de l'interface sont exécutés, mais `ui/` n'entre pas
dans le calcul de couverture de la CI.

## Captures réelles

Commande exécutée :

```powershell
.venv\Scripts\python.exe "$env:TEMP\opencode\tp5_capture.py"
Get-ChildItem docs\captures\tp5-*.png | Select-Object Name, Length
```

Le script démarre les cinq processus locaux, ouvre les pages avec Chromium headless et
attend les textes attendus avant chaque capture. Sortie réelle :

```text
capture=docs/captures/tp5-accueil.png
capture=docs/captures/tp5-run-en-cours.png
capture=docs/captures/tp5-rapport.png
capture=docs/captures/tp5-api-injoignable.png
```

| Capture | Contenu vérifié | Taille |
|---|---|---:|
| `tp5-accueil.png` | titre, API connectée, cible et scénarios | 63 828 octets |
| `tp5-run-en-cours.png` | run créé et statut « Exécution en cours » | 72 669 octets |
| `tp5-rapport.png` | run terminé, compteurs, tableau et anomalies | 80 055 octets |
| `tp5-api-injoignable.png` | message d'erreur et commande de démarrage | 48 645 octets |

![TP5 : accueil](captures/tp5-accueil.png)

![TP5 : run en cours](captures/tp5-run-en-cours.png)

![TP5 : rapport terminé](captures/tp5-rapport.png)

![TP5 : API injoignable](captures/tp5-api-injoignable.png)

## Run réel observé

Le run `run-0001` lancé depuis l'interface contient six scénarios :

| Scénario | Verdict | Durée | Anomalie |
|---|---|---:|---|
| S1 | conforme | 176 ms | aucune |
| S2 | anomalie | 13 789 ms | lenteur au-delà de 6 000 ms |
| S3 | anomalie | 10 550 ms | lenteur au-delà de 6 000 ms |
| S4 | anomalie | 8 515 ms | lenteur au-delà de 6 000 ms |
| S5 | conforme | 5 371 ms | aucune |
| S6 | conforme | 5 214 ms | aucune |

Résumé : `3/6` scénarios conformes, `3/6` anomalies de lenteur, durée cumulée
`43 615 ms`. Le rapport complet est écrit dans `reports/runs/run-0001.json`.

Ces trois anomalies sont cohérentes avec le seuil UI absolu de `6 000 ms` du TP2 et avec
les `5` faux positifs par run mesurés au TP4. Elles ne sont pas corrigées ni masquées dans
l'interface : l'écran affiche les verdicts bruts de l'agent. Le seuil relatif du TP4 reste
disponible dans le runner, mais il n'est pas activé dans cette démonstration.

## API injoignable

Le quatrième écran est obtenu avec :

```powershell
$env:AGENT_QA_API_URL = "http://127.0.0.1:9"
.venv\Scripts\python -m streamlit run ui/app.py --server.address 127.0.0.1 --server.port 8503
```

L'interface affiche « API injoignable », l'URL testée, la commande
`python -m uvicorn api.main:app --port 8100` et le détail de l'erreur réseau. Aucun run
n'est lancé dans cet état.

## Limites

- L'interface est prévue pour un usage local ; elle n'ajoute ni authentification ni contrôle
  d'accès.
- Les runs et leurs états restent en mémoire dans l'API : un redémarrage les efface.
- Le rafraîchissement est manuel ; il n'y a pas de polling automatique ni de websocket.
- Un seul opérateur est supposé à la fois ; aucun verrou d'interface n'empêche deux
  lancements successifs.
- Les tests automatisés de l'interface utilisent un faux `urlopen` ; les quatre captures
  reposent sur les services locaux réels et sur un script Playwright conservé hors du dépôt.
- Le calcul de couverture de la CI ne porte que sur `agent/` et `api/`, pas sur `ui/`.
- Les captures ne prouvent pas la compatibilité multi-navigateur : seul Chromium headless a
  été utilisé.
