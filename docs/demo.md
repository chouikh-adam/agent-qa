# Démonstration des trois cibles
> Document rédigé avec l'aide d'un assistant IA (OpenCode) et relu par Adam Chouikh.


Cette procédure exécute de vraies applications et de vrais
sites publics. Les durées et les anomalies observées sont conservées telles quelles.

La démonstration de référence a été exécutée le 2026-11-08. Elle couvre `sentiment-app`,
`sauce-demo` et `the-internet`, avec démarrage de l'application locale sur des ports libres,
captures d'écran et arrêt propre des services.

## Étape 1 : installer l'environnement

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
.venv\Scripts\python -m playwright install chromium
.venv\Scripts\python scripts\check_setup.py
```

L'application locale `sentiment-app` doit déjà disposer de son propre environnement Python.
Son chemin par défaut est surchargeable :

```powershell
$env:SENTIMENT_APP_DIR = "C:\chemin\vers\sentiment-app"
```

## Étape 2 : préparer les identifiants

Le script utilise les variables d'environnement existantes. Pour Sauce Demo, il retombe sur
le compte public de démonstration du site si `SAUCE_USER` et `SAUCE_PASSWORD` sont absents.
Pour utiliser un autre compte :

```powershell
$env:SAUCE_USER = "standard_user"
$env:SAUCE_PASSWORD = "mot-de-passe-de-test"
```

Aucun identifiant n'est écrit dans le dépôt. Mizane reste hors périmètre : la démonstration
ne le lance pas et ne crée pas de cible sans `MIZANE_USER` et `MIZANE_PASSWORD`.

## Étape 3 : lancer le script

```powershell
& .\scripts\demo.ps1
```

Le script :

1. trouve deux ports TCP libres ;
2. démarre l'API FastAPI et l'interface Streamlit de `sentiment-app` ;
3. attend `GET /health` et `GET /_stcore/health` ;
4. exécute les scénarios des trois cibles avec `agent-qa run` ;
5. copie une capture non vide par cible dans `docs/captures/` ;
6. arrête les arbres de processus et vérifie qu'aucun nouveau processus de démonstration ne
   reste actif.

## Étape 4 : lire les sorties

Les rapports sont écrits dans `reports/demo/`, les captures par cible dans
`reports/demo/captures/<cible>/`, et les logs dans `reports/logs/demo-*.log`.

Exécution de référence :

```text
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

Les captures versionnées sont :

| Fichier | Taille |
|---|---:|
| `docs/captures/demo-sentiment-app.png` | 32 005 octets |
| `docs/captures/demo-sauce-demo.png` | 291 154 octets |
| `docs/captures/demo-the-internet.png` | 295 916 octets |

## Étape 5 : interpréter les résultats

- `sauce-demo` et `the-internet` répondent normalement : `2/2` et `3/3`.
- `sentiment-app` donne `1/6` : l'API S1 répond en `134 ms`, mais les cinq scénarios UI
  dépassent le seuil absolu de `6 000 ms` sous la charge de la machine. S2 mesure
  `16 433 ms`, puis S3 à S6 mesurent entre `10 071` et `11 219 ms`.
- Ces lenteurs sont réelles et conservées dans `reports/demo/sentiment-app.json`. Aucun seuil
  n'a été relevé ni masqué.
- Une anomalie réelle sur une cible publique est un résultat, pas un échec du script : le
  rapport et la capture restent disponibles.

Le script retourne `0` lorsque les trois rapports et les trois captures ont été produits,
même si des anomalies ont été détectées. Il retourne `1` si une exécution est impossible, si
une capture manque ou si un processus reste actif.

## Étape 6 : rejouer et vérifier

Pour rejouer :

```powershell
Remove-Item -Recurse -Force reports\demo -ErrorAction SilentlyContinue
& .\scripts\demo.ps1
```

Vérifier ensuite :

```powershell
Get-ChildItem reports\demo -Recurse -File
Get-ChildItem docs\captures\demo-*.png | Select-Object Name,Length
Get-Process python,uvicorn,streamlit,chrome,chromium -ErrorAction SilentlyContinue
```

Les durées varient d'une exécution à l'autre. Comparer les verdicts et les anomalies, pas
seulement les millisecondes. Si Sauce Demo ou The Internet est indisponible, relancer plus
tard et consulter les logs ; ne pas remplacer l'échec par une réponse simulée.
