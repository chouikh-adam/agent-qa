# Livrable 3 — Maquette globale

**Rédacteur** : Adam Chouikh
**Relecteur** : Enseignant — validation demandée
**Fichiers** : `docs/semaine1/3-maquette.md` + `docs/semaine1/img/`

## 3.1 Schéma d’architecture

```mermaid
flowchart LR
    U[Utilisateur] --> UI[Interface Streamlit]
    U --> CLI[CLI agent-qa]
    UI --> API[API FastAPI]
    CLI --> O[Orchestrateur]
    API --> O
    O --> S[Scénarios JSON validés]
    O --> P[Playwright]
    O --> H[Requêtes HTTP]
    P --> C[Cibles autorisées]
    H --> C
    O --> D[Dataset Allociné et vérité terrain]
    O --> R[Rapports JSON / Markdown / HTML]
    O --> G[Captures PNG]
    R --> M[Historique et métriques]
```

Le parcours d’une requête est : `Utilisateur → UI ou CLI → orchestrateur → Playwright/HTTP →
cible → comparaison attendu/observé → rapport + capture`.

## 3.2 Légende du schéma

| Composant | Fonctionnalité servie |
| :--- | :--- |
| Interface Streamlit et CLI | F1, F3 |
| API FastAPI | F1 |
| Orchestrateur | F1, F2, F3 |
| Scénarios JSON validés | F1 |
| Playwright et requêtes HTTP | F1 |
| Dataset Allociné et vérité terrain | F1, F2 |
| Rapports, captures et historique | F2, F3 |

## 3.3 Maquette des écrans

| Écran | Image | Fonctionnalités affichées | Action principale |
| :--- | :--- | :--- | :--- |
| 1. Accueil de l’agent | `img/01-accueil.png` | F1, F3 | Choisir une cible et lancer les scénarios |
| 2. Rapport d’exécution | `img/02-rapport.png` | F2, F3 | Lire les verdicts, durées et anomalies |
| 3. Exploration d’un site | `img/03-exploration.png` | Extension hors MVP | Saisir une URL, une profondeur et une limite |

Les images sont des captures réelles de l’interface Streamlit livrée, pas des maquettes
théoriques.

## 3.4 Parcours utilisateur

1. L’utilisateur ouvre l’accueil et choisit `sentiment-app`, `sauce-demo` ou `the-internet`.
2. Il sélectionne les scénarios et lance l’exécution.
3. L’agent affiche l’avancement, le verdict et la durée de chaque scénario.
4. L’utilisateur ouvre le rapport et vérifie les anomalies et les captures.
5. Si nécessaire, il lance une exploration bornée depuis l’écran dédié.

## Critères d’acceptation

- [x] Chaque composant du livrable 1 apparaît dans le schéma.
- [x] Le parcours d’une requête se suit de bout en bout.
- [x] Chaque fonctionnalité du MVP est visible sur au moins un écran.
- [x] Le schéma Mermaid est valide et les images sont présentes.
- [x] Le travail étant individuel, la mention « équipe de 4 » ne s’applique pas.
