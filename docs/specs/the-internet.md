# Specification de cible : The Internet

- nom: the-internet
- type: ui
- base_url: https://the-internet.herokuapp.com/
- ui_url: https://the-internet.herokuapp.com/
- navigation_timeout_ms: 30000
- attente_timeout_ms: 15000
- action_timeout_ms: 5000
- max_duration_ms: 15000

## TI1 - Chargement de l'accueil The Internet

- etape: goto /
- etape: attendre_texte = Welcome to the-internet
- attendu: texte_visible = Welcome to the-internet
- attendu: selecteur_visible = @titre_accueil
- attendu: nombre_elements = @liste_exemples >= 10
- attendu: url_contient = the-internet.herokuapp.com

## TI2 - Lecture de la page Broken Images

- etape: goto /broken_images
- etape: attendre_texte = Broken Images
- attendu: texte_visible = Broken Images
- attendu: nombre_elements = @images >= 2

## TI3 - Consultation en lecture seule du menu deroulant

- etape: goto /dropdown
- etape: attendre_texte = Dropdown List
- etape: choisir = css=select = 1
- attendu: texte_visible = Dropdown List
- attendu: selecteur_visible = css=select
- attendu: url_contient = /dropdown
