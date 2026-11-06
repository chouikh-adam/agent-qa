# TP2 — Évaluation de l'agent QA

**Projet** : n°13, module « Développement et déploiement d'applications intelligentes ».
**Auteur** : Adam Chouikh.
**Statut du document** : brouillon à relire par Adam.

> **Brouillon à relire par Adam.**

## Objectif

Le TP2 mesure l'agent sur deux lots : six scénarios nominaux rejoués trois fois contre
`sentiment-app`, puis quinze pannes injectées par un serveur fautif local. Trois évaluations
complètes ont été lancées de suite. Toutes les valeurs de ce document proviennent des
rapports réellement produits ; aucune sortie n'est recopiée d'une exécution antérieure ou
simulée.

Aucun seuil ni aucune vérification de `agent/checks.py` n'a été modifié pour améliorer les
résultats. Le run 3 est moins bon que les runs 1 et 2 et il est reporté tel quel.

## Scénarios nominaux

| ID | Scénario | Type | Attendu |
|---|---|---|---|
| S1 | Santé API | API | HTTP 200, JSON valide, `status` = `OK`, `model` contenant `tfidf` |
| S2 | Avis positif | UI | « Avis positif », score entre 70 % et 90 % |
| S3 | Avis négatif | UI | « Avis négatif », score entre 70 % et 90 % |
| S4 | Abstention | UI | « Je ne sais pas », score entre 45 % et 65 % |
| S5 | Texte refusé | UI | « Texte refusé » |
| S6 | Lot CSV | UI | Résumé contenant `INDETERMINE`, `NEGATIVE` et `POSITIVE` |

Les fichiers sont dans `scenarios/` et suivent le contrat validé par
`agent/scenarios.py` : `id`, `nom`, `type`, `etapes`, `attendus`, `max_duration_ms`.

## Anomalies

L'agent distingue cinq types : `erreur_http`, `page_cassee`, `element_absent`,
`contenu_inattendu` et `lenteur`. Une anomalie porte toujours un message et des détails
lisibles dans `reports/evaluation.json`.

## Pannes injectées

Le serveur `tests/fixtures/serveur_fautif.py` simule les quinze pannes sans modifier
`sentiment-app`. Chaque panne est associée à un scénario et à une cible API ou UI.

| Panne | Scénario | Vérification observée | Type observé |
|---|---|---|---|
| `http_500_health` | S1 | `verifier_statut` + `verifier_champ_json` | `erreur_http` + `contenu_inattendu` |
| `http_500_positive` | S2 | `classer_echec_page` | `erreur_http` |
| `http_500_negative` | S3 | `classer_echec_page` | `erreur_http` |
| `http_500_abstention` | S4 | `classer_echec_page` | `erreur_http` |
| `http_500_lot` | S6 | `classer_echec_page` | `erreur_http` |
| `page_cassee` | S2 | `classer_echec_page` | `page_cassee` |
| `selecteur_absent` | S2 | `classer_echec_page` | `element_absent` |
| `mauvais_label_positive` | S2 | `classer_echec_page` | `contenu_inattendu` |
| `mauvais_label_negative` | S3 | `classer_echec_page` | `contenu_inattendu` |
| `json_invalide_positive` | S2 | `classer_echec_page` | `contenu_inattendu` |
| `score_limite_haut` | S2 | `verifier_score` | `contenu_inattendu` |
| `health_modele_absent` | S1 | `verifier_champ_json` | `contenu_inattendu` |
| `lot_resume_incomplet` | S6 | `verifier_texte` | `contenu_inattendu` |
| `lenteur_api` | S1 | `verifier_duree` (> 2 000 ms) | `lenteur` |
| `lenteur_ui` | S2 | `verifier_duree` (> 6 000 ms) | `lenteur` |

Remarque : `json_invalide_positive` est exécuté sur S2 UI et simule une page
« Réponse invalide » ; ce n'est pas un JSON invalide renvoyé par l'API. Le serveur possède
aussi un chemin POST `/predict` qui renvoie « pas un json », mais le plan actuel ne
l'utilise pas.

## Méthode

```powershell
.venv\Scripts\python scripts\evaluer_agent.py
```

Le script lance l'API et Streamlit depuis le `.venv` de `sentiment-app` sur deux ports
libres, attend leurs endpoints de santé, rejoue les six scénarios trois fois, puis exécute
les quinze pannes. Les captures de la première exécution nominale sont écrites dans
`docs/captures/`. Le rapport détaillé est écrit dans `reports/evaluation.json` et le résumé
versionnable dans `reports/metrics.json`.

Trois exécutions complètes ont été lancées de suite. Le fichier `reports/metrics.json`
présent dans le dépôt conserve les **trois runs** dans `runs`, avec un bloc `resume`
(min/max de détection et de faux positifs, min/médiane/max de durée totale) et les `seuils`.
Le run 3 est le dernier run terminé et celui qui échoue le critère de faux positifs.

## Résultat des trois runs

| Run | Détection | Faux positifs | Durée totale, 1re rép. | Moyenne 1re rép. | Moyenne 18 exéc. | p95 | Critères |
|---|---:|---:|---:|---:|---:|---:|---|
| 1 | 15/15 (100 %) | 0/18 (0 %) | 14 441 ms | 2 406 ms | 2 238 ms | 3 680 ms | Tous OK |
| 2 | 15/15 (100 %) | 0/18 (0 %) | 13 612 ms | 2 268 ms | 2 472 ms | 3 571 ms | Tous OK |
| 3 | 15/15 (100 %) | 9/18 (50 %) | 33 522 ms | 5 587 ms | 5 570 ms | 10 408 ms | `faux_positifs` : ÉCHEC |

Les verdicts des **pannes** sont identiques sur les trois runs : les quinze pannes sont
détectées avec les mêmes types. Les verdicts des **scénarios nominaux** ne sont pas
identiques : le run 3 signale neuf lenteurs sur S2, S3, S4, S5 et S6, avec des durées de
6 486 à 10 408 ms. Le run 3 échoue donc le critère de faux positifs (50 % > 10 %) et le
critère de reproductibilité.

Cause probable du run 3 : **charge machine** pendant l'exécution. Les neuf durées UI
dépassent le **seuil UI fixe de 6 000 ms** ; aucun seuil ni aucune vérification n'a été
retouché pour corriger ce run.

Une première tentative du run 3 a dépassé 300 s et a été interrompue sans produire de
rapport. Elle n'est pas comptée comme un run complet ; elle est signalée comme un incident
d'exploitation.

Extrait du run 3, conservé dans `reports/metrics.json` (élément `runs[2]`) :

```text
detection                         : 15/15 (100%)
faux positifs                     : 9/18 (50%)
duree totale, 1re repetition      : 33522 ms
duree moyenne, 1re repetition     : 5587 ms
duree moyenne, 18 executions      : 5570 ms
p95                               : 10408 ms
criteres                          : detection OK, faux_positifs ECHEC,
                                    duree_totale OK, p95 OK
```

## Deux moyennes à ne pas confondre

| Champ | Calcul | Effet exact |
|---|---|---|
| `duree_totale_ms` | Somme des six scénarios de la **première répétition** | Sert au critère « durée totale ≤ 120 000 ms ». Run 1 : 14 441 ms, run 2 : 13 612 ms, run 3 : 33 522 ms. |
| `duree_moyenne_ms` | `duree_totale_ms / 6` | Moyenne de la première répétition seulement. Run 1 : 2 406 ms, run 2 : 2 268 ms, run 3 : 5 587 ms. |
| `duree_moyenne_toutes_executions_ms` | Somme des 18 durées / 18 | Mesure la dispersion réelle sur les trois répétitions. Run 1 : 2 238 ms, run 2 : 2 472 ms, run 3 : 5 570 ms. Ne sert pas au critère de durée totale. |
| `p95_ms` | 95e centile des 18 durées | Sert au critère « p95 ≤ 25 000 ms ». Run 1 : 3 680 ms, run 2 : 3 571 ms, run 3 : 10 408 ms. |

Exemple : au run 1, la première répétition est plus lente en moyenne que les 18 exécutions
(2 406 ms contre 2 238 ms). Au run 2, c'est l'inverse (2 268 ms contre 2 472 ms). Ces deux
chiffres ne mesurent donc pas la même chose et ne doivent pas être comparés au même seuil.

## Critères

| Critère | Seuil | Run 1 | Run 2 | Run 3 |
|---|---:|---:|---:|---:|
| Taux de détection | ≥ 90 % | 100 % OK | 100 % OK | 100 % OK |
| Taux de faux positifs | ≤ 10 % | 0 % OK | 0 % OK | 50 % ÉCHEC |
| Durée totale (six scénarios) | ≤ 120 000 ms | 14 441 ms OK | 13 612 ms OK | 33 522 ms OK |
| 95e centile | ≤ 25 000 ms | 3 680 ms OK | 3 571 ms OK | 10 408 ms OK |
| Reproductibilité | 3 runs, mêmes verdicts | Référence | Référence | Non : nominaux différents |

## Ajustement réel

La première exécution du TP2 avait signalé S2 comme `lenteur` à 5 116 ms pour un seuil UI
de 5 000 ms. Le seuil UI avait été porté à 6 000 ms ; `lenteur_ui` restait détectée à
7 680 ms. L'audit a ensuite observé un faux positif transitoire à 6 686 ms, puis le run 3
a produit neuf faux positifs entre 6 486 et 10 408 ms.

Le seuil de 6 000 ms est donc conservé, mais il est le point le plus fragile de
l'évaluation. Aucun seuil n'a été modifié après l'ajout des cinq pannes.

## Captures

| Fichier | Scénario | Taille réelle |
|---|---|---|
| `docs/captures/tp2-t1-avis-positif.png` | S2 | 34 057 octets |
| `docs/captures/tp2-t2-avis-negatif.png` | S3 | 31 923 octets |
| `docs/captures/tp2-t3-abstention.png` | S4 | 36 599 octets |
| `docs/captures/tp2-t4-texte-refuse.png` | S5 | 30 976 octets |
| `docs/captures/tp2-t5-lot-csv.png` | S6 | 69 296 octets |
| `docs/captures/tp2-t6-panne-page-cassee.png` | Panne `page_cassee` | 10 425 octets |

## Limites

- **Échantillon faible** : quinze pannes, dix-huit exécutions nominales, une seule machine,
  un seul navigateur (Chromium headless) et trois runs. Ce n'est pas une couverture
  statistique représentative.
- **Pannes synthétiques** : les pages fautives sont écrites pour contenir les phrases que
  `classer_echec_page` et `MOTS_RESULTAT` recherchent déjà (`Erreur HTTP`,
  `Page temporairement indisponible`, `Réponse invalide`, `Avis positif`, `Avis négatif`).
  Le détecteur connaît donc une partie du vocabulaire des pannes ; le résultat mesure la
  reconnaissance de ce jeu, pas une robustesse à des erreurs imprévues.
- **Pas de vraie panne modèle ou réseau** : le serveur fautif ne simule ni modèle absent,
  ni modèle corrompu, ni coupure réseau, ni timeout DNS, ni dépendance externe lente.
- **Pas de 422/503 réels** : le plan utilise surtout le code 500 ; le serveur possède aussi
  un 404 et un branchement 422 non exercé. Il n'y a pas de validation 422 réelle, de
  surcharge 503, de redirection ou de réponse partielle.
- **Pas de charge ni de concurrence** : les scénarios sont exécutés séquentiellement, sans
  utilisateurs simultanés, sans file d'attente et sans test de montée en charge.
- **Pas de CSV invalide** : le lot S6 utilise un CSV valide ; les fichiers vides, mal
  encodés, trop volumineux ou avec des colonnes manquantes ne sont pas couverts.
- **Pas de cross-browser/mobile** : un seul Chromium headless, une seule taille de fenêtre,
  pas de Firefox, WebKit, Safari, mobile ou responsive.
- **Pas d'accessibilité ni de sécurité** : pas de test clavier, lecteur d'écran, contraste,
  injection, authentification, autorisation ou fuite de données.
- **Redondance de `verifier_statut`** : sur `http_500_health`, le statut 500 est déjà
  détecté par `verifier_statut` et les champs `status`/`model` sont détectés par
  `verifier_champ_json`. Désactiver `verifier_statut` ne fait pas baisser la détection.
- **Seuil UI fragile** : un faux positif transitoire à 6 686 ms a été observé pendant
  l'audit, puis le run 3 a produit neuf faux positifs entre 6 486 et 10 408 ms. Le seuil de
  6 000 ms est sensible à la charge de la machine.
- **Captures partielles** : les captures couvrent cinq scénarios nominaux et la panne
  `page_cassee`, pas les quinze pannes ni les neuf faux positifs du run 3.
- **`json_invalide_positive` est une page UI** : elle ne vérifie pas réellement l'invalidité
  JSON côté API, même si le serveur possède un chemin POST prévu pour cela.
- **`sentiment-app` non instrumentée** : la cible n'est ni modifiée ni instrumentée ; les
  mesures reposent sur le temps mural observé par l'agent.
