# Explorateur de sites
> Document rédigé avec l'aide d'un assistant IA (OpenCode) et relu par Adam Chouikh.


Cette fonction complète les scénarios déclaratifs : elle
parcourt un site autorisé en lecture seule, vérifie des critères choisis par l'utilisateur,
détecte les anomalies visibles et écrit un rapport JSON, Markdown, HTML et PDF.

## Périmètre et garde-fous

- Les domaines de démonstration et ceux déclarés dans `cibles/*.json` sont acceptés directement.
- Un autre domaine public peut être testé après preuve de contrôle du domaine.
- L'exploration reste sur l'origine de départ : les liens externes sont ignorés.
- Les fichiers `robots.txt` sont lus et les pages interdites sont refusées.
- Aucun formulaire n'est soumis, aucun identifiant n'est utilisé. Les liens de téléchargement
  sont reconnus comme « ressource téléchargeable, non explorée » et aucun fichier n'est
  enregistré.
- Les critères personnalisés sont limités à « titre contient », « texte contient » et
  « URL contient », sur la page de départ. Aucun script ni action fourni par l'utilisateur
  n'est exécuté.
- Le délai par défaut entre deux pages est de `1 s` ; il ne peut pas être négatif.
- Les erreurs de ressources tierces sont conservées à part et ne gonflent pas le compteur
  d'anomalies.

La vérification de propriété utilise d'abord la liste blanche. Pour un autre domaine, elle
exige l'un des deux mécanismes suivants :

```powershell
.venv\Scripts\agent-qa.exe jeton exemple.test
```

Dans l'interface Streamlit, « Obtenir le jeton de vérification » affiche le jeton et l'adresse
du fichier à publier. En ligne de commande, le même jeton peut être obtenu avec :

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

Le rapport est écrit dans `<sortie>/exploration.json`, `exploration.md`,
`exploration.html` et `exploration.pdf`. Les captures sont référencées en chemins relatifs
dans les rapports lisibles.

Les critères personnalisés sont actuellement proposés dans l'interface Streamlit. Saisissez
une condition par ligne, par exemple :

```text
titre contient: Boutique
texte contient: Bienvenue
url contient: /accueil
```

Le rapport signale une anomalie si une condition n'est pas satisfaite.

## API

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8100/explorations `
  -ContentType 'application/json' `
  -Body '{"url":"https://the-internet.herokuapp.com/","profondeur":0,"max_pages":1,"timeout_ms":30000,"captures":false,"attendus":[{"type":"texte_contient","valeur":"Welcome to the-internet"}]}'
```

Pour obtenir un jeton de propriété dans l'API :

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8100/verification `
  -ContentType 'application/json' `
  -Body '{"url":"https://www.exemple.fr/"}'
```

Cette route renvoie le domaine, l'adresse du fichier et le jeton à y publier. Une fois la
preuve installée, la requête `POST /explorations` répond `202 Accepted` avec un identifiant
de la forme `explo-0001`. L'état se lit ensuite avec :

```powershell
Invoke-RestMethod http://127.0.0.1:8100/explorations/explo-0001
```

Valeurs de `statut` : `en_attente`, `en_cours`, `termine`, `echoue`. L'URL doit être
`http` ou `https`, sans identifiants intégrés. Les bornes sont `profondeur` de `0` à `3`,
`max_pages` de `1` à `50` et `timeout_ms` de `1000` à `120000`.

## Interface Streamlit

L'onglet « Explorer un site » permet de saisir une URL publique, les conditions attendues, la
profondeur, le nombre de pages, le timeout et le choix des captures. Pour un domaine non
préconfiguré, générez puis publiez le jeton de propriété avant de lancer le test. L'interface
affiche ensuite les pages visitées, les critères réussis ou échoués, les anomalies et les
captures locales. Aucun run n'est lancé implicitement.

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

## Résultats réels

### The Internet

Les résultats ci-dessous distinguent les comportements
voulus par le site, les anomalies couvertes par la vérité terrain et les constats non
expliqués. Aucun taux de précision n'est calculé : la vérité terrain ne couvre que `D16` et
`D17`.

#### Run de référence, 20 pages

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

#### Run complémentaire, limite relevée, 100 pages

Ce second run porte la limite à `100` pages. Il est
complémentaire et ne remplace pas le run de référence à `20` pages.

```text
Statut : terminee
Pages visitées : 100
Anomalies : 55
Durée : 311 242 ms
Captures : 100
Ressources non explorées : 39
Pages non explorées : 18
Erreurs de navigation : 0
Code de sortie : 0
```

| Catégorie | Nombre |
|---|---:|
| `contenu_inattendu` | 22 |
| `element_absent` | 2 |
| `erreur_http` | 29 |
| `page_cassee` | 2 |

| Run | Pages | Anomalies | Durée | Captures | Ressources ignorées | Pages non explorées |
|---|---:|---:|---:|---:|---:|---:|
| Référence, 20 pages | 20 | 19 | 60 144 ms | 20 | non mesuré | 62 |
| Run complémentaire, limite relevée | 100 | 55 | 311 242 ms | 100 | 39 | 18 |

Le run à `100` pages a rencontré `39` liens de téléchargement. Ils sont listés dans
`ressources_non_explorees` avec la raison « ressource téléchargeable, non explorée » et ne
produisent aucune anomalie. Aucune erreur de navigation n'a interrompu ce run.

D17 non détecté par l'explorateur au run à 100 pages ; cause : l'URL `https://the-internet.herokuapp.com/slow_external` n'apparaît dans aucun lien découvert (0 occurrence dans `exploration.json`), donc aucune page ni requête correspondante n'a été visitée, avec aucun temps ni code HTTP mesurés pour D17 ; seules `/slow` (450 ms, statut 200) et `/slow_api` (331 ms, statut 200) ont été visitées en profondeur 1, et ni le délai de 30 000 ms, ni la limite de 5 liens par page, ni l'ordre de parcours n'ont écarté une occurrence existante.

#### Classement des 19 anomalies du run de référence

Le classement ci-dessous reprend les `19` anomalies du run
de référence. Les catégories sont `(a)` comportement voulu par le site, `(b)` anomalie
attendue par la vérité terrain et `(c)` anomalie non expliquée.

| Constat | Occurrences | Classement |
|---|---:|---|
| Lenteur de l'accueil (`6 621 ms`) | 1 | `(c)` lenteur réelle non expliquée, probablement liée au réseau |
| `accessibility_issues` : `avatar.jpg` sans `alt` | 1 | `(a)` comportement voulu par le site |
| `basic_auth` : statut `401`, ressource `401`, titre absent | 3 | `(a)` authentification attendue par le site |
| `broken_images` : ressources `asdf.jpg` et `hjkl.jpg` en `404` | 2 | `(b)` couvert par `D16` |
| `broken_images` : images cassées `asdf.jpg` et `hjkl.jpg` | 2 | `(b)` couvert par `D16` |
| `broken_images` : trois images sans `alt` | 3 | `(c)` images réellement sans `alt`, non documentées par la vérité terrain |
| `digest_auth` : statut `401`, ressource `401`, titre absent | 3 | `(a)` authentification attendue par le site |
| `disappearing_elements` : quatre liens morts | 4 | `(a)` liens voulus par la page de démonstration |

Total : `4` anomalies `(b)` liées à `D16`, `11` anomalies `(a)` voulues par le site et `4`
anomalies `(c)` non expliquées, dont `3` images sans `alt` et `1` lenteur. `D16` est détecté
conformément à sa définition. `D17` (`slow_external`) n'apparaît pas dans le run de référence
et n'est pas évalué ici. Aucun taux de précision n'est revendiqué.

#### Défaut corrigé

L'exploration s'arrêtait sur un lien de téléchargement ;
corrigé en v1.1.1. Playwright levait `Page.goto: Download is starting`, la commande sortait
en erreur et aucun rapport complet n'était écrit. Désormais, le lien est noté comme
ressource téléchargeable non explorée, la page suivante est traitée et un rapport partiel
reste écrit si une interruption survient.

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

Limites constatées pendant la validation 1.1.1 :

- Les `401` de `basic_auth` et `digest_auth` ne sont pas distingués d'une vraie erreur HTTP :
  ils restent comptés comme `erreur_http`.
- Les défauts d'interaction de UITestingPlayground ne sont pas détectés, car l'explorateur
  observe des pages et ne rejoue pas des actions.
- `sentiment-app` n'expose qu'une page à l'explorateur Streamlit ; les autres vues ne sont pas
  découvertes par les liens.
- Quatre tests ont échoué une fois sous une charge de `100 %` CPU et `86,5 %` de RAM utilisée
  (deux deadlines Hypothesis, un repli lent et une API indisponible). Ils passent en relance et
  la suite complète est verte ; l'échec n'a pas été reproduit.
- Aucun taux de précision global n'est calculé : la vérité terrain ne couvre que `D16` et
  `D17`, et `D17` n'a pas été observé.
