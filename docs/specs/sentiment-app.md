# Specification de cible : sentiment-app

- nom: sentiment-app
- type: ui
- base_url: http://127.0.0.1:8501
- api_url: http://127.0.0.1:8000
- ui_url: http://127.0.0.1:8501
- navigation_timeout_ms: 30000
- attente_timeout_ms: 15000
- action_timeout_ms: 5000
- max_duration_ms: 6000

## S1 - Sante de l'API

- type: api
- max_duration_ms: 2000
- etape: get {api_url}/health
- attendu: statut = 200
- attendu: json_valide
- attendu: json_champ = status = "OK"
- attendu: json_champ = model ~ tfidf

## S2 - Analyse d'un avis positif dans l'interface

- etape: goto /
- etape: attendre_texte = Avis client
- etape: remplir = @champ_avis = Ce film est excellent, je le recommande.
- etape: cliquer = @bouton_analyser
- attendu: score = 0..100
