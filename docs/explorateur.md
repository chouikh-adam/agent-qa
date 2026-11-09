# Explorateur de sites

> **Brouillon à relire par Adam.** Cette fonction complète les scénarios déclaratifs : elle
> parcourt un site autorisé en lecture seule, détecte les anomalies visibles et écrit un rapport
> JSON, Markdown et HTML avec une capture par page.

## Périmètre et garde-fous

- Domaines autorisés par défaut : `the-internet.herokuapp.com`, `uitestingplayground.com`,
  `saucedemo.com`, `localhost` et `127.0.0.1`.
- Les domaines déclarés dans `cibles/*.json` sont aussi acceptés. Aucun autre domaine ne peut
  être exploré.
- L'exploration reste sur l'origine de départ : les liens externes sont ignorés.
- Les fichiers `robots.txt` sont lus et les pages interdites sont refusées.
- Aucun formulaire n'est soumis, aucun identifiant n'est utilisé, aucun téléchargement n'est
  déclenché.
- Le délai par défaut entre deux pages est de `1 s` ; il ne peut pas être négatif.
- Les erreurs de ressources tierces sont conservées à part et ne gonflent pas le compteur
  d'anomalies.

La vérification de propriété utilise d'abord la liste blanche. Pour un autre domaine, elle
exige l'un des deux mécanismes suivants :

```powershell
.venv\Scripts\agent-qa.exe jeton exemple.test
```

Puis, sur le domaine :

- `https://exemple.test/.well-known/agent-qa.txt` contenant le jeton, ou
- `<meta name="agent-qa-verification" content="le-jeton">` sur la page d'accueil.

Les jetons sont stockés par défaut dans `%LOCALAPPDATA%\agent-qa\jetons.json`. Le chemin peut
être surchargé par `AGENT_QA_JETONS_FILE`. Le jeton n'est jamais recopié dans un rapport.

## Ligne de commande

```powershell
.venv\Scripts\agent-qa.exe explorer https://the-internet.herokuapp.com/ `
  --profondeur 2 `
  --max-pages 20 `
  --timeout-ms 30000 `
  --delai 1 `
  --max-liens-par-page 5 `
  --sortie reports\explo\the-internet
```

| Option | Défaut | Rôle |
|---|---:|---|
| `--profondeur` | `2` | Profondeur maximale depuis la page de départ |
| `--max-pages` | `20` | Nombre maximal de pages visitées |
| `--timeout-ms` | `30000` | Délai maximal par navigation |
| `--delai` | `1` | Pause minimale entre deux pages, en secondes |
| `--max-liens-par-page` | `5` | Nombre maximal de liens vérifiés par page |
| `--sortie` | `reports/explo` | Dossier du rapport |
| `--captures-dir` | `<sortie>/captures` | Dossier des captures PNG |
| `--affiche` | désactivé | Ouvre Chromium en mode visible |

Le rapport est écrit dans `<sortie>/exploration.json`, `exploration.md` et `exploration.html`.
Les captures sont référencées en chemins relatifs dans les deux rapports lisibles.

## API

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8100/explorations `
  -ContentType 'application/json' `
  -Body '{"url":"https://the-internet.herokuapp.com/","profondeur":2,"max_pages":20,"timeout_ms":30000,"captures":true}'
```

La route répond `202 Accepted` avec un identifiant de la forme `explo-0001`. L'état se lit
ensuite avec :

```powershell
Invoke-RestMethod http://127.0.0.1:8100/explorations/explo-0001
```

Valeurs de `statut` : `en_attente`, `en_cours`, `termine`, `echoue`. L'URL doit être
`http` ou `https`, sans identifiants intégrés. Les bornes sont `profondeur` de `0` à `3`,
`max_pages` de `1` à `50` et `timeout_ms` de `1000` à `120000`.

## Interface Streamlit

L'onglet « Explorer un site » permet de saisir une URL, de choisir la profondeur, le nombre de
pages, le timeout et les captures. L'interface affiche ensuite les pages visitées, les
catégories d'anomalies, les détails et les captures locales. Aucun run n'est lancé
implicitement.

```powershell
.venv\Scripts\python -m uvicorn api.main:app --host 127.0.0.1 --port 8100
.venv\Scripts\python -m streamlit run ui/app.py --server.address 127.0.0.1 --server.port 8502
```

## Anomalies détectées

- `erreur_http` : statut de page ou de ressource en échec, requête en échec, lien mort.
- `page_cassee` : erreur JavaScript ou erreur console non liée au chargement d'une ressource.
- `element_absent` : image cassée.
- `contenu_inattendu` : image sans `alt`, titre de page absent.
- `lenteur` : chargement au-delà du seuil `UI_LATENCY_THRESHOLD_MS` (6 000 ms).

Les ressources tierces en échec sont listées séparément dans
`details.ressources_tierces_echouees`, avec les messages console génériques de chargement dans
`details.erreurs_console_ressources`. Elles restent visibles dans le rapport mais ne sont pas
comptées comme anomalies du site exploré.

## Résultats réels du 2026-11-09

### The Internet

```text
Pages visitées : 20
Anomalies : 19
Durée : 60 144 ms
Captures : 20
```

| Catégorie | Nombre |
|---|---:|
| `contenu_inattendu` | 6 |
| `element_absent` | 2 |
| `erreur_http` | 10 |
| `lenteur` | 1 |

Anomalies notables : accueil chargé en `6 621 ms` (seuil `6 000 ms`), images `asdf.jpg` et
`hjkl.jpg` en `404`, images sans `alt`, pages `basic_auth` et `digest_auth` en `401`, titres
absents, et quatre liens morts sur `disappearing_elements` (`/about/`, `/contact-us/`,
`/portfolio/`, `/gallery/`). La première exécution comptait `309` anomalies, dont `143`
requêtes Optimizely tierces et `147` erreurs console génériques ; le filtrage a ramené le
compte à `19` sans modifier les seuils ni masquer les ressources tierces.

### UITestingPlayground

```text
Pages visitées : 20
Anomalies : 0
Durée : 68 078 ms
Captures : 20
```

L'URL HTTPS échoue depuis cet environnement avec
`net::ERR_CERT_COMMON_NAME_INVALID` : le certificat présenté ne correspond pas au nom d'hôte
demandé. `urllib` signale `Hostname mismatch` et `curl` signale `SEC_E_WRONG_PRINCIPAL`.
L'exploration a donc été exécutée sur `http://uitestingplayground.com/`, qui répond `200`.
Aucun contournement TLS n'est activé dans l'outil et aucun échec n'est masqué.

### sentiment-app

```text
Pages visitées : 1
Anomalies : 0
Durée : 5 355 ms
Captures : 1
```

L'application locale est démarrée selon `docs/demo.md`, explorée en lecture seule sur
`http://127.0.0.1:8501/`, puis arrêtée. Le rapport ne contient ni formulaire soumis ni
modification de l'application.

## Limites

- Une exploration ne remplace pas les scénarios métier : elle observe les pages accessibles
  par liens, pas les parcours authentifiés ni les actions dynamiques.
- Le nombre de pages, la profondeur et le délai sont des bornes ; `pages_non_explorees` indique
  ce qui n'a pas été visité.
- Les résultats dépendent du réseau, du certificat TLS, de la disponibilité des tiers et du
  rendu du navigateur au moment de l'exécution.
- Les captures peuvent contenir des données affichées publiquement par le site ; aucun
  identifiant ni jeton n'est injecté par l'explorateur.
