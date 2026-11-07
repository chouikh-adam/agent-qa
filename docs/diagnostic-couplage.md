# Diagnostic de couplage avant generalisation

> Brouillon a relire par Adam.

| Zone | Couplage observe | Impact |
|---|---|---|
| `agent/config.py` | URLs, dossier et seuils de sentiment-app codes en dur | Toute autre cible herite des memes valeurs |
| `agent/runner.py` | Repli sur `DEFAULT_API_URL`, `DEFAULT_UI_URL`, `SENTIMENT_APP_DIR` | Aucune notion de cible ni d'authentification |
| `agent/cli.py` | Valeurs par defaut sentiment-app | `run` ne peut pas choisir une cible |
| `api/main.py` | Une seule cible autorisee `sentiment-app` | Pas de liste blanche multi-cibles |
| `ui/app.py` | Scenarios `S1` a `S6` codes en dur | L'interface ne suit pas les cibles |
| `agent/checks.py` | `MOTS_RESULTAT` propre au sentiment | Classification non generique |
| `agent/scenarios.py` | Actions et attendus limites au cas initial | Replis et selecteurs nommes impossibles |
| `agent/cibles.py` | URLs, comptes et scenarios Sauce/The Internet codes en dur | Evaluation non reutilisable par le coeur |
| `agent/app_locale.py` | CSV Allocine et libelles sentiment-app | Evaluation locale non generique |
| `scenarios/` | Scenarios globaux non rattaches a une cible | Migration necessaire vers `cibles/<nom>/` |
| `data/allocine_test_500.csv` | Echantillon statique suivi et utilise pour les metriques | Metriques non issues d'un telechargement reel |
| `reports/metrics.json` | Historique de runs deja versionne | Doit rester coherent avec les nouvelles series |
