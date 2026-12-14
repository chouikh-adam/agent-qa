# Ajouter une cible
> Document rédigé avec l'aide d'un assistant IA (OpenCode) et relu par Adam Chouikh.


Ce guide décrit la procédure utilisée pour les trois cibles
livrées. Il ne crée aucune cible ni aucun secret à votre place.

Une cible est une application décrite par un fichier JSON dans `cibles/` et par un dossier de
scénarios. Le moteur ne connaît aucune application en dur : il résout les sélecteurs nommés,
ouvre les URL, exécute les actions et compare le résultat aux attendus.

## Étape 1 : déclarer la cible

Créer `cibles/<nom>.json`, avec un nom en minuscules, chiffres et tirets
(`^[a-z0-9][a-z0-9-]*$`). Le nom doit être identique au nom du fichier.

Exemple minimal pour un site public sans authentification :

```json
{
  "nom": "exemple-public",
  "description": "Site de démonstration en lecture seule.",
  "base_url": "https://example.com/",
  "api_url": null,
  "ui_url": "https://example.com/",
  "ignore_https_errors": false,
  "scenarios_dir": "exemple-public/scenarios",
  "seuils": {
    "api_ms": 2000,
    "ui_ms": 15000,
    "navigation_ms": 30000,
    "action_ms": 5000,
    "lot_ms": 60000
  },
  "selecteurs": {
    "titre": ["h1", "css=h1"]
  }
}
```

Le schéma complet est `schemas/cible.schema.json`. `scenarios_dir` est relatif au dossier du
fichier de cible. Une cible peut aussi être placée dans `cibles/<nom>/cible.json` ; le dossier
des scénarios peut alors être `scenarios`.

Champs utiles :

| Champ | Usage |
|---|---|
| `base_url` | URL principale, utilisable via `{base_url}` dans les scénarios |
| `api_url` | URL de l'API, utilisable via `{api_url}` |
| `ui_url` | URL de l'interface, utilisable via `{ui_url}` |
| `dossier_cible` | Dossier local de l'application, si nécessaire |
| `ignore_https_errors` | À réserver aux environnements de test maîtrisés |
| `seuils` | Seuils absolus de durée, en millisecondes |
| `selecteurs` | Sélecteurs nommés, chacun avec une liste de replis |
| `authentification` | Formulaire de connexion et variables d'environnement |
| `vocabulaire_erreur` | Textes qui signalent une erreur applicative |

## Étape 2 : créer les scénarios

Créer `cibles/<nom>/scenarios/`. Chaque fichier `.json` contient un scénario validé par
`schemas/scenario.schema.json`. Les fichiers sont exécutés dans l'ordre alphabétique et les
identifiants doivent être uniques.

Exemple UI :

```json
{
  "id": "EX1",
  "nom": "Chargement de la page d'accueil",
  "type": "ui",
  "etapes": [
    {"action": "goto", "url": "{base_url}", "timeout_ms": 30000},
    {"action": "attendre_selecteur", "selecteur": "@titre", "timeout_ms": 15000}
  ],
  "attendus": [
    {"type": "selecteur_visible", "selecteur": "@titre"},
    {"type": "texte_selecteur_contient", "selecteur": "@titre", "texte": "Example Domain"},
    {"type": "url_contient", "texte": "example.com"}
  ],
  "max_duration_ms": 15000
}
```

Exemple API :

```json
{
  "id": "EX2",
  "nom": "Santé de l'API",
  "type": "api",
  "etapes": [
    {"action": "get", "url": "{api_url}/health"}
  ],
  "attendus": [
    {"type": "status", "valeur": 200},
    {"type": "json_valide"},
    {"type": "json_champ", "champ": "status", "valeur": "OK"}
  ],
  "max_duration_ms": 2000
}
```

Actions disponibles : `get`, `post`, `goto`, `remplir`, `cliquer`, `choisir`,
`attendre_texte`, `attendre_selecteur`, `televerser`.

Attendus disponibles : `status`, `json_valide`, `json_champ`, `texte_visible`, `score`,
`selecteur_visible`, `nombre_elements`, `url_contient`, `texte_selecteur_contient`,
`somme_egale`.

## Étape 3 : utiliser les sélecteurs nommés et les replis

Dans un scénario, `"selecteur": "@titre"` référence l'entrée `titre` de la cible. La cible
doit fournir une liste non vide :

```json
"selecteurs": {
  "titre": ["css=[data-test=\"page-title\"]", "h1", "css=.title"]
}
```

Le premier sélecteur qui fonctionne est utilisé. Si le principal manque mais qu'un repli
réussit, le rapport contient un avertissement `interface_modifiee` sans anomalie. Si tous les
replis manquent, le scénario échoue avec une anomalie `element_absent`.

Pour un sélecteur CSS contenant `=`, préférer la forme explicite `css=...` afin d'éviter les
ambiguïtés avec les sélecteurs Playwright.

## Étape 4 : gérer l'authentification et les secrets

L'authentification par formulaire se déclare dans la cible. Les identifiants et mots de passe
ne doivent jamais être écrits dans le JSON, les scénarios, les rapports ou les tests.

```json
"authentification": {
  "url": "/",
  "identifiant": {
    "variable": "EXEMPLE_USER",
    "selecteurs": ["id=user-name", "css=input[name=\"user-name\"]"]
  },
  "mot_de_passe": {
    "variable": "EXEMPLE_PASSWORD",
    "selecteurs": ["id=password", "css=input[name=\"password\"]"]
  },
  "valider": {
    "selecteurs": ["id=login-button", "css=input[type=\"submit\"]"]
  },
  "succes": {
    "url_contient": "/inventory.html",
    "selecteurs": ["css=[data-test=\"inventory-item\"]"]
  }
}
```

Fournir les valeurs uniquement dans l'environnement du processus :

```powershell
$env:EXEMPLE_USER = "utilisateur-de-test"
$env:EXEMPLE_PASSWORD = "mot-de-passe-de-test"
.venv\Scripts\agent-qa.exe run --cible exemple-public
```

Le script `scripts/demo.ps1` restaure les variables après la démonstration. Pour Sauce Demo,
les variables attendues sont `SAUCE_USER` et `SAUCE_PASSWORD`. Le dépôt ne contient aucun
secret réel ; le mot de passe public de démonstration de Sauce Demo est fourni par le site,
pas par le dépôt.

`stockage_session` permet de réutiliser un état de session Playwright si la cible le prévoit.
Il reste optionnel et ne doit pas contenir d'identifiants en clair.

## Étape 5 : valider, tester et documenter

1. Vérifier que la cible est découverte :

```powershell
.venv\Scripts\agent-qa.exe run --liste-cibles
```

2. Exécuter un scénario précis :

```powershell
.venv\Scripts\agent-qa.exe run --cible exemple-public --scenario EX1 `
  --captures-dir reports\captures
```

3. Ajouter un test de non-régression dans `tests/test_targets.py` pour vérifier le chargement
   de la cible, les sélecteurs nommés et les variables d'authentification.
4. Lancer les contrôles qualité :

```powershell
.venv\Scripts\python -m pytest -q
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m mypy agent api ui
```

5. Documenter la cible dans ce guide ou dans `docs/demo.md`, avec sa provenance, ses limites,
   son mode d'authentification et les résultats réels observés.

Si la cible est publique, vérifier les conditions d'utilisation et rester en lecture seule.
Si elle est locale, documenter le chemin de l'application et les services à démarrer. Un
échec réseau doit être rapporté comme tel, sans être remplacé par une réponse synthétique.

## Exemple complet livré

La cible `sauce-demo` montre les cas utiles :

- `cibles/sauce-demo.json` : URL, seuils, sélecteurs nommés et authentification ;
- `cibles/sauce-demo/scenarios/` : chargement de l'inventaire et tri ;
- `tests/test_targets.py` : vérification du sélecteur réel `data-test` ;
- `docs/demo.md` : exécution réelle et interprétation des résultats.
