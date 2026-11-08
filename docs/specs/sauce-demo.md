# Specification de cible : Sauce Demo

<!-- L'authentification est fournie par cibles/sauce-demo.json via SAUCE_USER et SAUCE_PASSWORD. -->

- nom: sauce-demo
- type: ui
- base_url: https://www.saucedemo.com/
- ui_url: https://www.saucedemo.com/
- navigation_timeout_ms: 30000
- attente_timeout_ms: 15000
- action_timeout_ms: 5000
- max_duration_ms: 15000

## SD1 - Chargement de l'inventaire Sauce Demo

- etape: attendre_selecteur = @inventaire
- attendu: selecteur_visible = @inventaire
- attendu: nombre_elements = @inventaire = 6
- attendu: url_contient = /inventory.html

## SD2 - Tri read-only de l'inventaire Sauce Demo

- etape: choisir = @tri = za
- etape: attendre_selecteur = @inventaire
- attendu: selecteur_visible = @tri
- attendu: nombre_elements = @inventaire = 6
- attendu: url_contient = /inventory.html
