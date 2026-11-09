# Sources des données et des cibles

Date de consultation : 2026-11-06. Exploration des sites : 2026-11-09.

Dernier téléchargement vérifié : 2026-11-08, HTTP 200, 7 580 549 octets,
SHA256 `0E313C31E2DB65EAE40072F525EB0BC3567817BAAD70A85F798836B1E5BE5A88`.

## Avis Allociné

- Jeu de données : `tblard/allocine`
- Page : https://huggingface.co/datasets/tblard/allocine
- Fichier utilisé : split `test`, `allocine/test-00000-of-00001.parquet`
- URL du fichier : https://huggingface.co/datasets/tblard/allocine/resolve/main/allocine/test-00000-of-00001.parquet
- Licence : MIT
- Création : 2022-03-02 ; dernière modification : 2024-01-09
- Taille du fichier : 7 580 549 octets
- SHA256 du fichier : `0E313C31E2DB65EAE40072F525EB0BC3567817BAAD70A85F798836B1E5BE5A88`
- Contenu : 20 000 avis de test ; `review` (texte français) et `label` (0 = négatif, 1 = positif)
- Distribution : 10 408 avis négatifs, 9 592 avis positifs
- Tous les avis du fichier font au plus 2 000 caractères, la limite d'entrée de l'API.
- Le fichier complet est téléchargé à l'exécution dans `data/cache/`, ignoré par Git.
- L'échantillon officiel est tiré à chaque exécution par `agent.donnees.charger_jeu` :
  - 500 avis par défaut, tirage stratifié aléatoire équilibré (250 négatifs, 250 positifs) ;
  - graine `42` par défaut, surchargeable avec `--graine`, enregistrée dans le rapport ;
  - aucune métrique officielle ne dépend d'un CSV figé versionné.
- Métadonnées enregistrées à chaque run : date et heure, URL réelle du fichier, code HTTP,
  SHA256, taille, graine, versions Playwright et Chromium, URL et version de la cible.
- Commande de préchargement : `python scripts/telecharger_donnees.py`
- `scripts/evaluer_agent.py --graine 42 --taille 500` télécharge ou réutilise le cache,
  puis enregistre l'échantillon et ses métadonnées dans chaque rapport.
- Un CSV d'exemple peut être produit avec `--csv`, uniquement comme documentation,
  jamais pour les métriques officielles.

Citation :

> Théophile Blard, French sentiment analysis with BERT, (2020), GitHub repository,
> https://github.com/TheophileBlard/french-sentiment-analysis-with-bert

## Sauce Demo

- Site évalué : https://www.saucedemo.com/
- Dépôt officiel : https://github.com/saucelabs/sample-app-web
- Commit consulté : `d5cd655fa8a974f4ddb6fde2868586e0084211d2` (2026-11-05)
- Licence : MIT
- Source clonée localement pendant l'analyse dans un dossier temporaire, hors dépôt.

## The Internet

- Site évalué : https://the-internet.herokuapp.com/
- Dépôt officiel : https://github.com/saucelabs/the-internet
- Commit consulté : `4c99244dfbfb89adc39ff01301784e5e92c709bb` (2026-11-06)
- Licences : Apache License 2.0 (`LICENSE`) et MIT (`license.txt`)
- Source clonée localement pendant l'analyse dans un dossier temporaire, hors dépôt.

## UITestingPlayground

- Site évalué : `http://uitestingplayground.com/` (l'URL HTTPS échoue depuis l'environnement
  de validation avec un certificat dont le nom ne correspond pas à l'hôte)
- Dépôt officiel : https://github.com/inflectra/ui-test-automation-playground
- Commit consulté : `81d21f70b810a22af512f7098e4d792861e4eac7` (2026-06-26)
- Licence : Apache License 2.0
- Page de ressources : `http://uitestingplayground.com/resources`

## Application de sentiment

- Dépôt cible : `C:\Users\user\Desktop\dev_ia\Tp1\Tp1\sentiment-app (2)\sentiment-app`
- Modèle : artefact de démonstration `models/sentiment.joblib`
- Métadonnées : `models/metrics.json`, `source: demo`, 232 exemples d'entraînement, 58 de test
- L'application n'est pas modifiée et n'est pas réentraînée pendant cette évaluation.
- Les avis Allociné servent d'entrées réalistes ; les labels Allociné ne servent pas de vérité
  terrain pour mesurer l'exactitude du modèle de démonstration.
