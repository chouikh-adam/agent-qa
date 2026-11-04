# Cadrage — Agent QA logiciel

**Projet** : n°13, module « Développement et déploiement d'applications intelligentes ».
**Auteur** : Adam Chouikh.
**Application cible** : `sentiment-app` (API FastAPI + interface Streamlit), utilisée en lecture seule.
**Statut du document** : brouillon à relire par Adam.

> **Brouillon à relire par Adam.**

## Fiche 1 — Problème, utilisateurs et application cible

> **Brouillon à relire par Adam.**

### Problème

> **Brouillon à relire par Adam.**

Les vérifications manuelles de `sentiment-app` sont lentes et difficiles à reproduire : il faut lancer l'API, lancer Streamlit, saisir des avis, comparer les verdicts et refaire les captures à chaque modification. L'agent QA automatise ce parcours, compare le résultat observé à l'attendu et produit un rapport daté avec captures d'écran.

### Utilisateurs

> **Brouillon à relire par Adam.**

L'utilisateur principal est Adam Chouikh, développeur et étudiant, qui veut vérifier une version de l'application avant un dépôt. L'enseignant ou un relecteur peut ensuite consulter le rapport sans relancer les scénarios. Aucun utilisateur n'a besoin de connaître Playwright pour lire le résultat.

### Application cible

> **Brouillon à relire par Adam.**

`sentiment-app` est servie localement par deux processus : `uvicorn api.main:app --reload` sur `http://127.0.0.1:8000` et `streamlit run ui/app.py` sur `http://localhost:8501`. Le dépôt cible est `C:\Users\user\Desktop\dev_ia\Tp1\Tp1\sentiment-app (2)\sentiment-app` et ne doit jamais être modifié. Le modèle attendu est `models\sentiment.joblib` et l'API expose `/health` et `/predict`.

### Approche retenue

> **Brouillon à relire par Adam.**

- [x] Agent piloté par scénarios, Playwright pour l'interface et requêtes HTTP pour l'API
- [ ] Agent fondé sur un modèle de langage
- [ ] Agent fondé sur un modèle de vision seul
- [ ] Tests manuels assistés

### Justification

> **Brouillon à relire par Adam.**

L'approche est vérifiable : chaque scénario a une action et un résultat attendu explicites. Elle ne demande aucune donnée étiquetée pour entraîner un modèle et son coût par exécution est nul, hors temps machine. Playwright permet de reproduire le parcours d'un utilisateur réel, y compris les captures d'écran.

### Périmètre

> **Brouillon à relire par Adam.**

Le périmètre du TP1 couvre l'environnement, le cadrage, trois tests de structure et un smoke test réel sur la page Streamlit. Les scénarios complets, l'évaluation chiffrée, l'API de l'agent, l'interface Streamlit de l'agent et le packaging sont prévus aux TP2 à TP6. La modification de `sentiment-app` est hors périmètre.

### Risques

> **Brouillon à relire par Adam.**

Le principal risque est de produire un faux positif si la page met du temps à s'afficher ou si un sélecteur change. Les tests utilisent des attentes explicites et un délai maximal, et le rapport distingue une anomalie certaine d'une lenteur. Un autre risque est de lancer les scénarios contre une mauvaise version de l'application : le rapport enregistre l'URL, la date et le nom du modèle.

## Fiche 2 — Scénarios, données d'entrée et de sortie

> **Brouillon à relire par Adam.**

### Scénarios

> **Brouillon à relire par Adam.**

| Identifiant | Scénario | Action | Résultat attendu |
|---|---|---|---|
| S1 | Santé API | `GET /health` | HTTP 200, `status` = `OK`, modèle `tfidf-logreg (TP2, models/sentiment.joblib)` |
| S2 | Avis positif | Saisir « Livraison rapide, produit conforme, très satisfait » puis cliquer sur « Analyser » | « Avis positif », environ 78 % (score 0,777) |
| S3 | Avis négatif | Saisir « Produit cassé et service injoignable, à fuir » puis cliquer sur « Analyser » | « Avis négatif », environ 75 % (score 0,7465) |
| S4 | Abstention | Saisir « xqzvb wlkptr grombu » puis cliquer sur « Analyser » | « Je ne sais pas : à faire vérifier par un humain », environ 52 % (score 0,5162) |
| S5 | Texte refusé | Saisir trois espaces puis cliquer sur « Analyser » | « Texte refusé : vide, fait d'espaces, ou de plus de 2000 caractères. » |
| S6 | Lot CSV | Charger `data/avis_exemple.csv` dans l'onglet « Un fichier d'avis » | Tableau de 6 avis, résumé `{'INDETERMINE': 1, 'NEGATIVE': 2, 'POSITIVE': 3}` |

> **Brouillon à relire par Adam.**

Ces valeurs attendues reprennent le comportement documenté de `sentiment-app` ; elles seront confrontées à une exécution réelle au TP2. Un scénario est déclaré conforme uniquement si le texte, le verdict et la tolérance de score sont respectés.

### Données d'entrée

> **Brouillon à relire par Adam.**

Les entrées sont les deux URL locales de l'application, six avis courts en français, trois espaces, et le fichier `sentiment-app\data\avis_exemple.csv` dont la colonne `text` contient six avis. Aucune donnée personnelle n'est utilisée : les textes sont des exemples synthétiques ou publics fournis avec l'application.

### Données de sortie

> **Brouillon à relire par Adam.**

Chaque exécution produit un rapport JSON dans `reports/` avec l'identifiant du scénario, le verdict `conforme`, `anomalie` ou `erreur`, la durée en secondes, les valeurs observées et le chemin de la capture. Un rapport Markdown lisible et les captures PNG sont ajoutés pour le journal ; `docs/captures/` est versionné, `reports/` ne l'est pas.

### Critères d'acceptation

> **Brouillon à relire par Adam.**

Un scénario nominal est accepté si toutes ses assertions passent et si sa durée reste sous le seuil. Une anomalie est acceptée comme détectée si le rapport contient l'identifiant du scénario, le type d'anomalie et une preuve (message, code HTTP ou capture). Un scénario en erreur d'infrastructure (API ou navigateur indisponible) ne doit pas être compté comme une détection.

## Fiche 3 — Critères de réussite mesurables

> **Brouillon à relire par Adam.**

### Taux de détection des pannes injectées

> **Brouillon à relire par Adam.**

Le jeu d'évaluation du TP2 contient dix pannes injectées : cinq erreurs HTTP 500, deux pages cassées ou sélecteurs absents, deux lenteurs supérieures au seuil et un texte inattendu. Le seuil cible est d'au moins 9 pannes détectées sur 10, soit un taux de détection supérieur ou égal à 90 %. Les pannes sont provoquées par un serveur fautif local, sans modifier `sentiment-app`.

### Taux de faux positifs

> **Brouillon à relire par Adam.**

Les six scénarios nominaux sont rejoués trois fois, soit dix-huit exécutions. Le seuil cible est d'au plus un faux positif sur dix-huit exécutions, soit un taux inférieur ou égal à 10 %. Un faux positif est une anomalie signalée alors que le scénario nominal et l'application sont conformes.

### Durée d'exécution

> **Brouillon à relire par Adam.**

La durée est mesurée entre le lancement de l'agent et la fin du dernier scénario, captures comprises. Le seuil cible est de 120 secondes au maximum pour les six scénarios, avec un maximum de 20 secondes par scénario et un 95e centile inférieur ou égal à 25 secondes. Les temps de démarrage de `sentiment-app` sont mesurés séparément.

### Seuils d'acceptation

> **Brouillon à relire par Adam.**

La livraison est acceptée si le taux de détection est supérieur ou égal à 90 %, le taux de faux positifs inférieur ou égal à 10 % et la durée totale inférieure ou égale à 120 secondes. Trois exécutions consécutives doivent donner les mêmes verdicts sur les scénarios nominaux. Un seul échec de reproductibilité bloque l'acceptation.

### Méthode de mesure

> **Brouillon à relire par Adam.**

Le script `scripts/evaluer_agent.py` (TP2) exécute les scénarios nominaux contre `sentiment-app` et les scénarios d'anomalie contre `tests/fixtures/serveur_fautif.py`. Il calcule les trois indicateurs, écrit `reports/evaluation.json` et affiche un tableau récapitulatif. Les valeurs sont reportées dans le journal uniquement après une exécution réelle.
