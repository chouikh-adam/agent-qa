# TP3 : API de l'agent QA
> Document rédigé avec l'aide d'un assistant IA (OpenCode) et relu par Adam Chouikh.



L'API est implementee avec FastAPI dans `api/main.py` et `api/schemas.py`. Elle expose trois
routes :

- `GET /health` : etat de l'API, version et cibles autorisees ;
- `POST /runs` : creation d'une execution en tache de fond ;
- `GET /runs/{id}` : etat et rapport d'une execution conservee en memoire.

La liste blanche est construite dans `api.main.creer_app`. Par defaut, une seule cible est
autorisee : `sentiment-app`, avec ses URL API/UI et le dossier `scenarios/` du depot. Une
cible inconnue est refusee en `422`. Les scenarios demandes sont aussi verifies : un
identifiant inconnu est refuse en `422`. Un run absent est refuse en `404`.

L'execution utilise `agent.runner.executer_scenario`. Le rapport est ecrit dans
`reports/runs/<id>.json` et renvoye dans l'etat du run. Les executions sont numerotees
`run-0001`, `run-0002`, etc., et restent disponibles tant que le processus de l'API tourne.

## Verification reelle

Les deux API ont ete lancees sur `127.0.0.1:8000` (cible) et `127.0.0.1:8100` (agent), puis
les commandes suivantes ont ete executees.

```powershell
curl.exe -s -w "`nHTTP %{http_code}`n" "http://127.0.0.1:8100/health"
curl.exe -s -w "`nHTTP %{http_code}`n" -X POST -H "Content-Type: application/json" -d '{\"cible\":\"sentiment-app\",\"scenarios\":[\"S1\"]}' "http://127.0.0.1:8100/runs"
curl.exe -s -w "`nHTTP %{http_code}`n" "http://127.0.0.1:8100/runs/run-0001"
```

Sortie reelle de `GET /health` :

```json
{"status":"ok","version":"0.1.0","cibles":["sentiment-app"],"horodatage":"2026-11-06T20:22:16+00:00"}
HTTP 200
```

Sortie reelle de `POST /runs` :

```json
{"id":"run-0001","cible":"sentiment-app","statut":"en_attente","scenarios":["S1"],"cree_le":"2026-11-06T20:22:16+00:00","demarre_le":null,"termine_le":null,"erreur":null,"rapport":null}
HTTP 202
```

Sortie reelle de `GET /runs/run-0001` apres trois secondes :

```json
{"id":"run-0001","cible":"sentiment-app","statut":"termine","scenarios":["S1"],"cree_le":"2026-11-06T20:22:16+00:00","demarre_le":"2026-11-06T20:22:16+00:00","termine_le":"2026-11-06T20:22:16+00:00","erreur":null,"rapport":{"genere_le":"2026-11-06T20:22:16+00:00","resultats":[{"id":"S1","nom":"Sante de l'API","type":"api","conforme":true,"duree_ms":101,"capture":null,"anomalies":[],"details":{"etapes":1,"statut":200,"corps":"{\"status\":\"OK\",\"model\":\"tfidf-logreg (TP2, models/sentiment.joblib)\"}","json":{"status":"OK","model":"tfidf-logreg (TP2, models/sentiment.joblib)"},"duree_ms":101}}]}}
HTTP 200
```

Le scenario `S1` est conforme en `101 ms`, sans anomalie.

## Captures

La documentation interactive a ete ouverte avec Playwright et capturee :

```text
docs/captures/tp3-api-docs.png   41 973 octets
```

![TP3 : documentation FastAPI](captures/tp3-api-docs.png)

## Tests et qualite

```powershell
.venv\Scripts\python -m pytest tests\test_api.py -q
.venv\Scripts\ruff check .
.venv\Scripts\mypy agent api
.venv\Scripts\python -m pytest -q
```

Sorties reelles :

```text
9 passed, 1 warning in 11.02s
All checks passed!
Success: no issues found in 12 source files
74 passed, 2 skipped, 1 warning in 41.08s
```

`tests/test_api.py` couvre la sante, la liste blanche, les erreurs `422`/`404`, le lancement
en tache de fond, le rapport en memoire, le JSON mal forme, un champ inconnu, un scenario
inconnu, un echec d'executeur et la serialisation d'une anomalie.

## Limites

- L'etat et les rapports sont uniquement en memoire ; un redemarrage de l'API les perd.
- L'API ne gere ni authentification ni limitation de debit : elle est prevue pour un usage
  local.
- La cible `sentiment-app` doit etre demarree separement pour les scenarios qui interrogent
  son API ou son interface.
- Le lancement en tache de fond repose sur `BackgroundTasks` de FastAPI ; plusieurs runs
  simultanes ne sont pas ordonnances.
