# Livrable 2 — Dataset

**Rédacteur** : Adam Chouikh
**Relecteur** : Enseignant — validation demandée
**Fichiers** : `docs/semaine1/2-dataset.md` + `data/sample/`

## 2.1 Description

| Rubrique | Réponse |
| :--- | :--- |
| Nom et source (lien) | `tblard/allocine` — [page HuggingFace](https://huggingface.co/datasets/tblard/allocine), fichier `allocine/test-00000-of-00001.parquet` |
| Producteur ou propriétaire | Jeu public cité par Théo Blard, construit à partir d’avis Allociné |
| Volume | 20 000 avis de test ; Parquet de 7 580 549 octets ; échantillon versionné de 100 avis (48 771 octets) |
| Format et structure | Parquet pour la source ; CSV pour l’échantillon ; colonnes `review` (texte) et `label` (`0` négatif, `1` positif) |
| Langue et période couverte | Français ; dates de publication des avis non fournies par le jeu |
| Licence et droits d’usage | Licence MIT |
| Données personnelles ou sensibles | Aucun identifiant direct dans les colonnes utilisées ; avis publics. Aucune réidentification tentée |
| Emplacement des données complètes | HuggingFace ; copie locale dans `data/cache/`, ignorée par Git |

L’échantillon versionné est [`data/sample/allocine_100.csv`](../../data/sample/allocine_100.csv).
Il contient 50 avis négatifs et 50 avis positifs, tirés avec la graine `42`.

## 2.2 Qualité constatée sur l’échantillon

- 100 lignes, aucune valeur manquante, aucun doublon de texte.
- Longueur des avis : minimum 37 caractères, maximum 1 872, moyenne 467,4.
- Distribution équilibrée : 50 négatifs et 50 positifs.
- La distribution complète est déséquilibrée (10 408 négatifs, 9 592 positifs) ; le tirage
  stratifié corrige ce déséquilibre dans l’échantillon.
- Les textes sont des opinions subjectives, avec un bruit linguistique naturel. Les labels
  Allociné ne constituent pas la vérité terrain du modèle de `sentiment-app`.

## 2.3 Justification

| Fonctionnalité | Données utilisées | En quoi elles suffisent |
| :--- | :--- | :--- |
| F1 — Scénarios UI/API | 100 avis de l’échantillon, dont le lot CSV | Fournissent des textes réels pour les scénarios de saisie, de lot et de contrat API |
| F2 — Détection d’anomalies | Réponses observées et `data/verite_terrain.json` | Permettent de comparer les contrats attendus aux réponses et de classer les écarts |
| F3 — Rapports et captures | Métadonnées du dataset : URL, SHA256, taille, graine, versions | Rend chaque rapport traçable et reproductible |

## 2.4 Alternative de repli

Si HuggingFace devient inaccessible, l’échantillon versionné
`data/sample/allocine_100.csv` permet encore de démontrer les scénarios et les rapports. On perd
la représentativité des 20 000 avis et l’échantillon officiel de 500 avis, mais le dossier reste
exécutable hors ligne. Un second repli est le fichier de six avis fourni avec `sentiment-app`,
utilisable pour un smoke test minimal.

## 2.5 Jeu de test

Le jeu de test principal contient **22 cas** : 17 défauts documentés et 5 contrôles sains,
décrits dans `data/verite_terrain.json`. Les réponses attendues ont été rédigées par Adam
Chouikh à partir du code officiel de Sauce Demo et de The Internet, puis vérifiées sur les sites
publics. Trois exécutions consécutives doivent donner les mêmes verdicts. Les 500 avis Allociné
servent au contrat API/UI, pas à mesurer l’exactitude du modèle de sentiment.

## Critères d’acceptation

- [x] L’échantillon est dans `data/sample/` et s’ouvre sans erreur.
- [x] La licence MIT autorise l’usage dans un projet de cours.
- [x] Aucune donnée personnelle directe n’est ajoutée.
- [x] Chaque fonctionnalité du MVP est couverte par la justification.
- [x] L’alternative de repli est accessible dans le dépôt.
- [x] Le jeu de test est défini et contient au moins 20 cas.
