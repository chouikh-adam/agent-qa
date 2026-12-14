# TP2 — Évaluation de l'agent QA sur des données et des cibles réelles
> Document rédigé avec l'aide d'un assistant IA (OpenCode) et relu par Adam Chouikh.


**Projet** : n°13, module « Développement et déploiement d'applications intelligentes ».
**Auteur** : Adam Chouikh.
**Statut du document** : version remise pour évaluation.
**Date de l'évaluation** : 2026-11-08.


## Objectif

Le TP2 vérifie l'agent sur trois ensembles :

1. **Allociné réel** : 500 avis servent d'entrées à l'API et à l'interface de
   `sentiment-app`. Le contrôle porte sur le contrat de sortie, pas sur l'exactitude du
   modèle.
2. **Sauce Demo réel** : 15 défauts visibles documentés dans le code officiel et vérifiés sur
   le site public, avec quatre comptes fautifs et un compte sain.
3. **The Internet réel** : deux défauts documentés et un contrôle sain.

Le modèle `sentiment-app` reste l'artefact de démonstration `models/sentiment.joblib`. Il
n'est ni modifié, ni réentraîné, ni instrumenté.

Le serveur `tests/fixtures/serveur_fautif.py` et ses pannes synthétiques restent utilisés par
les tests unitaires. Ils ne produisent plus les métriques officielles.

## Données Allociné

| Élément | Valeur réelle |
|---|---|
| Jeu de données | `tblard/allocine` |
| Licence | MIT |
| Fichier source | split `test`, parquet de 20 000 avis |
| Taille du parquet | 7 580 549 octets |
| SHA256 du parquet | `0E313C31E2DB65EAE40072F525EB0BC3567817BAAD70A85F798836B1E5BE5A88` |
| Échantillon officiel | tirage aléatoire à l'exécution, aucun CSV figé |
| Taille de l'échantillon | 500 avis par défaut |
| Composition | 500 avis, 250 négatifs et 250 positifs |
| Graine | `42` par défaut, enregistrée dans chaque rapport |
| Longueur maximale | 2 000 caractères, la limite de l'API |

Le parquet complet est téléchargé à l'exécution dans `data/cache/`, ignoré par Git. Chaque
run enregistre la date et l'heure, l'URL réelle, le code HTTP, le SHA256, la graine et les
versions Playwright/Chromium. La provenance complète, les commits des sites et les citations
sont dans `data/SOURCES.md`.

Les labels Allociné ne sont pas utilisés comme vérité terrain pour calculer une exactitude :
le modèle de démonstration n'a pas été entraîné sur ce jeu et aucune prétention de performance
supervisée n'est faite ici.

## Vérité terrain des cibles

Le fichier `data/verite_terrain.json` contient 17 défauts et 5 contrôles. Chaque défaut
indique la cible, l'utilisateur, le fichier et les lignes du code officiel consulté, le
comportement attendu, la règle de détection et le scénario.

### Défauts documentés

| ID | Cible et utilisateur | Source officielle | Défaut vérifié | Détection observée |
|---|---|---|---|---|
| D01 | Sauce, `problem_user` | `src/pages/Inventory.jsx:116-119` | Images produit remplacées par `sl-404` | Au moins une image contient `sl-404` |
| D02 | Sauce, `problem_user` | `src/pages/Inventory.jsx:47-50` | Tri Z-A sans effet | L'ordre des noms ne change pas |
| D03 | Sauce, `problem_user` | `src/components/InventoryListItem.jsx:34-38` | Ajout impossible pour l'identifiant impair | Le badge reste absent ou à zéro après l'ajout du produit 1 |
| D04 | Sauce, `problem_user` | `src/components/InventoryListItem.jsx:58-62` | Retrait sans effet pour l'identifiant pair | Badge à 1 et bouton Remove encore présent dans l'inventaire |
| D05 | Sauce, `problem_user` | `src/pages/CheckOutStepOne.jsx:26-28` | Le nom écrase le prénom au checkout | First Name vaut le nom et Last Name est vide |
| D06 | Sauce, `problem_user` | `src/components/InventoryListItem.jsx:74-77` | Lien produit décalé vers l'identifiant suivant | Le lien du produit 0 ouvre `id=1` et le nom du produit 1 |
| D07 | Sauce, `error_user` | `src/pages/Inventory.jsx:51-59` | Alerte au tri | Dialogue `Sorting is broken! ...` |
| D08 | Sauce, `error_user` | `src/components/InventoryListItem.jsx:39-43` | Erreur JavaScript à l'ajout impair | `Failed to add item to the cart.` et badge inchangé |
| D09 | Sauce, `error_user` | `src/pages/InventoryItem.jsx:184-205` | Description absente sur la fiche | Aucun élément `inventory-item-desc` |
| D10 | Sauce, `visual_user` | `src/pages/Inventory.jsx:116-119` | Première image remplacée par `sl-404` | Au moins une image contient `sl-404` |
| D11 | Sauce, `visual_user` | `src/pages/Inventory.jsx:122` | Prix aléatoires | Au moins un prix hors du catalogue canonique |
| D12 | Sauce, `visual_user` | `src/pages/Inventory.jsx:123` | Noms alignés à droite | Deux noms portent `align_right` |
| D13 | Sauce, `visual_user` | `src/pages/Inventory.jsx:124` | Bouton du dernier produit désaligné | Un bouton porte `btn_inventory_misaligned` |
| D14 | Sauce, `visual_user` | `src/pages/Cart.jsx:15-17` | Bouton checkout cassé | Le bouton porte `btn_visual_failure` |
| D15 | Sauce, `performance_glitch_user` | `src/pages/Inventory.jsx:34-36` | Inventaire ralenti de cinq secondes | Délai de connexion à l'inventaire supérieur ou égal à 5 000 ms |
| D16 | The Internet | `views/broken_images.erb:10-12` | Deux images cassées | `naturalWidth` égal à zéro sur au moins une image |
| D17 | The Internet | `views/slow.erb:1-7` | `/slow_external` lent ou en erreur | Durée supérieure ou égale à 20 000 ms ou statut supérieur ou égal à 500 |

Les sources officielles consultées sont Sauce Demo au commit
`d5cd655fa8a974f4ddb6fde2868586e0084211d2` (MIT) et The Internet au commit
`4c99244dfbfb89adc39ff01301784e5e92c709bb` (Apache-2.0 et MIT).

### Contrôles sains

| ID | Cible | Vérification |
|---|---|---|
| C01 | Sauce Demo, `standard_user` | Six produits, images normales, tri Z-A effectif, ajout du produit Bike Light effectif |
| C02 | Sauce Demo, `standard_user` | Article dans le panier, bouton checkout normal, prénom et nom conservés, sous-total à 9,99 $ |
| C03 | The Internet | Accueil en HTTP 200, titre `The Internet`, message d'accueil présent |
| C04 | `sentiment-app` API | 500 réponses valides, label autorisé, score dans `[0, 1]`, abstention cohérente avec le seuil 0,60 (scénario `A1`) |
| C05 | `sentiment-app` UI | Un avis Allociné accepté, verdict autorisé et confiance cohérente (scénario `A2`) |

## Méthode

```powershell
.venv\Scripts\python scripts\telecharger_donnees.py
.venv\Scripts\python scripts\evaluer_agent.py --graine 42 --taille 500
```

Le script :

1. télécharge le parquet Allociné dans `data/cache/` ou réutilise le cache, puis tire
   l'échantillon avec la graine demandée ;
2. lance l'API et Streamlit de `sentiment-app` sur deux ports libres ;
3. exécute trois évaluations complètes consécutives ;
4. exécute les 17 défauts et les 3 contrôles externes avec Playwright ;
5. exécute le contrat API sur 500 avis et le contrat UI sur le premier avis ;
6. écrit un rapport par run, le dernier rapport dans `reports/evaluation.json` et
   l'historique dans `reports/metrics.json` ;
7. capture l'interface Allociné dans `docs/captures/tp2-allocs-ui.png` au run 1 ;
8. arrête les deux processus dans un bloc `finally`.

Les sites externes sont utilisés en lecture seule. Aucun compte réel, aucune commande
destructive et aucune modification de code ne sont effectués. Si une cible est indisponible,
le résultat porte `teste: false` et est exclu du dénominateur ; il n'est pas remplacé par une
panne synthétique.

## Définitions des métriques

| Métrique | Calcul | Seuil inchangé |
|---|---|---:|
| `detections` / `total_pannes` | Défauts documentés non conformes / défauts réellement testés | ≥ 90 % |
| `faux_positifs` / `total_scenarios_sains` | Contrôles sains non conformes / contrôles réellement testés | ≤ 10 % |
| `duree_totale_ms` | Somme des 5 contrôles sains d'un run | ≤ 120 000 ms |
| `duree_evaluation_ms` | Durée du run complet, défauts et contrôles compris | Reportée, hors seuil des contrôles |
| `p95_ms` | 95e centile des durées des 5 contrôles | ≤ 25 000 ms |
| `duree_moyenne_ms` | `duree_totale_ms / 5` | Information |
| `duree_moyenne_toutes_executions_ms` | Moyenne des durées des 5 contrôles | Information |

Les seuils de `agent/config.py` n'ont pas été modifiés. La durée complète inclut les défauts
intentionnellement lents (D15, D17) et les 500 appels Allociné ; elle est donc supérieure au
seuil des contrôles et documentée séparément. Le p95 des cinq contrôles du run 1 est
`5 345 ms`, sous le seuil de `25 000 ms`.

## Résultats des trois runs finaux

| Run | Détection | Faux positifs | Durée des contrôles | Moyenne des contrôles | p95 | Durée complète | Critères |
|---|---:|---:|---:|---:|---:|---:|---|
| 1 | 17/17 (100 %) | 0/5 (0 %) | 21 294 ms | 4 258 ms | 5 345 ms | 84 148 ms | Tous OK |
| 2 | 17/17 (100 %) | 0/5 (0 %) | 18 561 ms | 3 712 ms | 5 910 ms | 79 655 ms | Tous OK |
| 3 | 17/17 (100 %) | 0/5 (0 %) | 17 652 ms | 3 530 ms | 5 766 ms | 78 908 ms | Tous OK |

Résumé de `reports/metrics.json` :

```text
nombre_runs             : 3
detection               : min 17, médiane 17, max 17
taux_detection          : min 1.0, médiane 1.0, max 1.0
faux_positifs           : min 0, médiane 0, max 0
taux_faux_positifs      : min 0.0, médiane 0.0, max 0.0
duree_totale_ms         : min 17 652, médiane 18 561, max 21 294
```

La variabilité est réelle : la durée totale des contrôles varie de `17 652` à `21 294 ms`
(étendue `3 642 ms`, soit `19,6 %` de la médiane), la moyenne par scénario de `3 530` à
`4 258 ms` et le p95 de `5 345` à `5 910 ms`. La durée complète de l'évaluation varie de
`78 908` à `84 148 ms` (étendue `5 240 ms`, `6,6 %` de la médiane).

Les trois runs produisent les mêmes verdicts : les 17 défauts sont détectés et les 5
contrôles sont conformes. Aucun résultat synthétique n'est inclus dans ce fichier.

### Détail du run 1

| ID | Durée | Résultat | Preuve observée |
|---|---:|---|---|
| D01 | 4 656 ms | Détecté | Images `sl-404` dans l'inventaire |
| D02 | 5 074 ms | Détecté | Le tri Z-A ne change pas l'ordre |
| D03 | 5 716 ms | Détecté | Le produit impair n'est pas ajouté |
| D04 | 6 797 ms | Détecté | Remove pair sans effet dans la liste |
| D06 | 7 570 ms | Détecté | Lien du produit 0 décalé vers le produit 1 |
| D05 | 3 031 ms | Détecté | Champs du checkout écrasés |
| D07 | 2 423 ms | Détecté | Alerte au tri |
| D08 | 3 069 ms | Détecté | Erreur JavaScript à l'ajout impair |
| D09 | 4 109 ms | Détecté | Aucune description sur la fiche produit |
| D10 | 1 840 ms | Détecté | Première image `sl-404` |
| D11 | 1 840 ms | Détecté | Prix hors catalogue |
| D12 | 1 840 ms | Détecté | Deux noms alignés à droite |
| D13 | 1 840 ms | Détecté | Bouton désaligné |
| D14 | 2 153 ms | Détecté | Classe `btn_visual_failure` sur checkout |
| D15 | 5 107 ms | Détecté | Inventaire ralenti, connexion à 5 107 ms |
| D16 | 4 864 ms | Détecté | Deux images avec `naturalWidth` égal à zéro |
| D17 | 31 353 ms | Détecté | `/slow_external` répond 503 après 31 353 ms |

Les durées de D10 à D13 sont identiques car les quatre vérifications partagent la même page
d'inventaire `visual_user` et sont mesurées depuis le début du groupe. Ce n'est pas une
duplication de résultat. L'ordre D06 puis D05 est celui du rapport réel, pas une numérotation
continue.

### Contrôles du run 1

| ID | Durée | Résultat | Détail |
|---|---:|---|---|
| C01 | 3 269 ms | Conforme | Badge à 1, tri Z-A effectif |
| C02 | 2 296 ms | Conforme | Prénom et nom conservés, sous-total 9,99 $ |
| C03 | 5 345 ms | Conforme | HTTP 200, titre `The Internet` |
| A1 (C04) | 5 226 ms | Conforme | 500/500 réponses API valides |
| A2 (C05) | 5 158 ms | Conforme | Verdict `INDETERMINE`, confiance 59 % |

## Contrat Allociné

Les 500 avis du run 1 donnent :

```text
total                 : 500
valides               : 500
invalides             : 0
INDETERMINE           : 394
NEGATIVE              : 26
POSITIVE              : 80
abstentions           : 394
seuil                 : 0.60
```

Toutes les réponses respectent le label autorisé, le score dans `[0, 1]` et la cohérence de
l'abstention. Le modèle de démonstration abstient sur 394 avis sur 500 (`78,8 %`), ce qui
montre une faible couverture de ce vocabulaire, mais ce n'est pas une mesure d'exactitude.

L'interface accepte le premier avis réel de l'échantillon et affiche
`Je ne sais pas : à faire vérifier par un humain` avec `59 %`. La capture est
`docs/captures/tp2-allocs-ui.png` (41 855 octets).

## Reproductibilité et incidents de mise au point

Le premier passage complet a révélé deux fragilités de synchronisation, corrigées avant les
trois runs finaux :

- D15 mesurait la fin de `wait_for_url` et non l'apparition des produits ; la mesure a été
  déplacée sur la visibilité du premier élément `[data-test="inventory-item"]`. Trois essais
  après correction ont donné 5 146, 5 113 et 5 153 ms, tous détectés.
- Un run intermédiaire a manqué D10 parce que la connexion rendait la main avant le rendu de
  l'inventaire. `_login()` attend désormais le premier `[data-test="inventory-item"]` visible.
  Cinq essais consécutifs du groupe V1 après correction ont détecté D10 à D13.

Les trois runs finaux sont stables. Les runs intermédiaires ne sont pas dans
`reports/metrics.json`.

## Critères

| Critère | Seuil | Run 1 | Run 2 | Run 3 |
|---|---:|---:|---:|---:|
| Taux de détection | ≥ 90 % | 100 % OK | 100 % OK | 100 % OK |
| Taux de faux positifs | ≤ 10 % | 0 % OK | 0 % OK | 0 % OK |
| Durée des contrôles | ≤ 120 000 ms | 21 294 ms OK | 18 561 ms OK | 17 652 ms OK |
| 95e centile | ≤ 25 000 ms | 5 345 ms OK | 5 910 ms OK | 5 766 ms OK |
| Reproductibilité | 3 runs, mêmes verdicts | Référence | Identique | Identique |

## Captures

| Fichier | Contenu | Taille |
|---|---|---:|
| `docs/captures/tp2-allocs-ui.png` | Contrat UI Allociné, run 1 | 41 855 octets |

Les captures TP1 et les anciennes captures du TP2 synthétique restent dans
`docs/captures/` pour l'historique du journal ; elles ne sont pas utilisées dans les métriques
officielles ci-dessus.

## Limites

- **Défauts choisis** : les 17 défauts sont documentés et vérifiés, mais ils ne couvrent pas
  tout le code de Sauce Demo ni de The Internet. Le taux de détection mesure ce jeu précis,
  pas une robustesse générale.
- **Sites publics externes** : une indisponibilité, un changement de version ou une panne du
  réseau peut rendre un défaut ou un contrôle non testé. Ces cas sont exclus du dénominateur
  et signalés, mais ils réduisent la couverture.
- **Un seul environnement** : un seul Chromium headless, une seule machine, trois runs. Pas de
  charge, de concurrence, de mobile, de multi-navigateur ni de test d'accessibilité.
- **Défauts visuels** : D10 à D14 dépendent du rendu HTML et des classes CSS ; ils peuvent
  évoluer si le site change.
- **Défauts temporels** : D15 et D17 dépendent de la charge et du réseau. D17 inclut
  volontairement un délai d'environ 30 secondes et un statut 503.
- **Allociné sans vérité terrain** : les 500 avis servent au contrat, pas à l'exactitude. Le
  taux d'abstention de `78,8 %` n'est pas un score de qualité du modèle.
- **Durée complète** : les runs complets durent `78 908` à `84 148 ms` à cause de D17 et des
  500 appels Allociné. Le seuil de 120 secondes porte uniquement sur les 5 contrôles sains.
- **Démo locale séparée** : sous la charge de la machine, la démonstration générique
  `sentiment-app` du journal P6 mesure cinq scénarios UI entre `10 071` et `16 433 ms`, au-delà
  du seuil absolu de `6 000 ms`. Ces valeurs ne sont pas comptées dans les métriques TP2
  ci-dessus ; aucun seuil n'a été relevé.
- **Métriques non synthétiques** : le serveur fautif local reste testé unitairement, mais ses
  résultats ne sont pas comptés dans les métriques officielles.

## Usage d'outils d'IA

Ce document a été préparé avec l'aide d'OpenCode à partir des sorties réelles, puis relu et
adapté par Adam Chouikh.
