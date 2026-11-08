# Spécifications de cibles

> **Brouillon à relire par Adam.** Les fichiers de ce dossier décrivent des scénarios dans un
> langage de règles lisible. `agent-qa generer` les transforme sans modèle de langage : chaque
> ligne reconnue produit toujours la même étape ou le même attendu.

Exemple :

```powershell
agent-qa generer --spec docs/specs/the-internet.md --sortie scenarios_the_internet/
```

Les dossiers `scenarios_*/` sont des sorties locales ignorees par Git. Les scenarios
officiels d'une cible restent dans `cibles/<nom>/scenarios/`.

## Format

- Les lignes de prose et les commentaires `<!-- ... -->` sont ignorés.
- L'en-tête contient des couples `- clé: valeur` avant le premier scénario.
- Un scénario commence par `## ID - Nom`.
- Les étapes utilisent `- etape: commande arguments`.
- Les attendus utilisent `- attendu: type arguments`.
- Toute ligne inconnue provoque une erreur explicite ; rien n'est deviné.
- Les scénarios sont validés par `schemas/scenario.schema.json` avant toute écriture.

## En-tête

| Clé | Rôle | Défaut |
|---|---|---|
| `nom` | Nom de la cible | absent |
| `type` | Type par défaut des scénarios (`ui` ou `api`) | `ui` |
| `base_url` | URL de base | vide |
| `api_url` | URL de l'API | vide |
| `ui_url` | URL de l'interface | vide |
| `navigation_timeout_ms` | Délai des navigations et requêtes | `30000` |
| `attente_timeout_ms` | Délai des attentes de texte ou de sélecteur | `15000` |
| `action_timeout_ms` | Délai des actions | `5000` |
| `max_duration_ms` | Seuil de durée par scénario | `15000` |

## Étapes

| Ligne | Effet |
|---|---|
| `- etape: goto /chemin` | Navigation UI, URL jointe à `ui_url` puis `base_url` |
| `- etape: attendre_texte = texte` | Attente d'un texte visible |
| `- etape: attendre_selecteur = @nom` | Attente d'un sélecteur |
| `- etape: remplir = @champ = valeur` | Saisie dans un champ |
| `- etape: cliquer = @bouton` | Clic sur un élément |
| `- etape: choisir = @liste = valeur` | Sélection dans une liste |
| `- etape: televerser = @champ = chemin` | Téléversement d'un fichier |
| `- etape: get /chemin` | Requête GET, URL jointe à `api_url` |
| `- etape: post /chemin json={...}` | Requête POST avec un corps JSON |

Les sélecteurs `@nom` sont résolus par la cible (`cibles/<nom>.json`), avec les replis du
cœur générique. Les sélecteurs CSS, `id=`, `data-testid=`, `aria=`, `role=` et `text=` sont
aussi acceptés.

## Attendus

| Ligne | Effet |
|---|---|
| `- attendu: statut = 200` | Statut HTTP attendu |
| `- attendu: json_valide` | Corps JSON valide |
| `- attendu: json_champ = champ = valeur` | Champ JSON égal à une valeur JSON |
| `- attendu: json_champ = champ ~ extrait` | Champ JSON contenant un extrait |
| `- attendu: texte_visible = texte` | Texte présent dans la page |
| `- attendu: score = 0..100` | Pourcentage de confiance dans l'intervalle |
| `- attendu: selecteur_visible = @nom` | Élément visible |
| `- attendu: nombre_elements = @nom >= 2` | Nombre minimal d'éléments |
| `- attendu: nombre_elements = @nom = 6` | Nombre exact d'éléments |
| `- attendu: url_contient = /chemin` | Fragment d'URL présent |
| `- attendu: texte_selecteur_contient = @nom = texte` | Texte contenu dans un élément |

Le générateur ne remplit jamais un attendu manquant, ne modifie pas les seuils et n'invente
aucune donnée.
