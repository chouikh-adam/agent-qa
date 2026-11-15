# Échantillon Allociné

Fichier : `allocine_100.csv`

- Source : [`tblard/allocine`](https://huggingface.co/datasets/tblard/allocine), split `test`.
- Producteur : jeu public cité par Théo Blard.
- Licence : MIT.
- Échantillon : 100 avis réels, tirage stratifié équilibré 50 négatifs / 50 positifs, graine `42`.
- Colonnes : `review` (texte français), `label` (`0` négatif, `1` positif).
- Taille : `48 771` octets.
- SHA256 : `F47488F0F4ADEB597A7F4DBC5CED7664765ECBF1D0322A91F979FA34C7BCDBEC`.
- Aucune valeur manquante et aucun doublon de texte dans cet échantillon.
- Les avis servent d’entrées de test pour le contrat API/UI ; leurs labels ne sont pas la vérité terrain du modèle de `sentiment-app`.

Le fichier complet n’est pas versionné. Il est téléchargé depuis HuggingFace dans `data/cache/` et vérifié par SHA256. La provenance complète est dans `data/SOURCES.md`.
