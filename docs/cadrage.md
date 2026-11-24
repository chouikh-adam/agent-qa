# Cadrage — Agent QA logiciel

**Projet** : n°13, module « Développement et déploiement d'applications intelligentes ».
**Auteur** : Adam Chouikh.
**Application cible** : `sentiment-app` (API FastAPI + interface Streamlit), utilisée en lecture seule, complétée au TP2 par les sites publics Sauce Demo et The Internet.
**Statut du document** : brouillon à relire par Adam, mis à jour après l'évaluation réelle du TP2.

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

Le TP2 ajoute deux cibles externes en lecture seule : Sauce Demo (`https://www.saucedemo.com/`) et The Internet (`https://the-internet.herokuapp.com/`). Les avis Allociné sont utilisés comme entrées réalistes pour `sentiment-app`, pas comme vérité terrain d'exactitude. Les sources, commits, licences et empreintes sont dans `data/SOURCES.md` et `data/verite_terrain.json`.

### Approche retenue

> **Brouillon à relire par Adam.**

- [x] Agent piloté par scénarios, Playwright pour l'interface et requêtes HTTP pour l'API
- [ ] Agent fondé sur un modèle de langage
- [ ] Agent fondé sur un modèle de vision seul
- [ ] Tests manuels assistés

### Justification

> **Brouillon à relire par Adam.**

L'approche est vérifiable : chaque scénario a une action et un résultat attendu explicites. Elle ne demande aucune donnée étiquetée pour entraîner un modèle et son coût par exécution est nul, hors temps machine. Playwright permet de reproduire le parcours d'un utilisateur réel, y compris les captures d'écran.

> **Brouillon à relire par Adam.** Trois critères du cadrage justifient l'approche retenue : la vérifiabilité (action et résultat attendu explicites pour chaque scénario), le coût par exécution (nul hors temps machine) et la reproductibilité (les mêmes scénarios sont rejoués par la CLI et les trois runs d'évaluation donnent les mêmes verdicts).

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

Ces valeurs attendues reprennent le comportement documenté de `sentiment-app` ; elles ont été confrontées à une exécution réelle au TP2. Un scénario est déclaré conforme uniquement si le texte, le verdict et la tolérance de score sont respectés.

L'évaluation principale du TP2 ne se limite plus à des pannes injectées : elle vérifie 17 défauts documentés dans le code officiel de Sauce Demo et de The Internet, et 5 contrôles sains. Les 500 avis Allociné servent au contrat API/UI de `sentiment-app`. Le serveur fautif local reste réservé aux tests unitaires et ne produit pas les métriques officielles.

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

### Taux de détection des défauts documentés

> **Brouillon à relire par Adam.**

Le jeu d'évaluation officiel du TP2 contient 17 défauts visibles, documentés dans le code officiel de Sauce Demo et de The Internet et vérifiés sur les sites publics : images cassées, tri inactif, ajout ou retrait sans effet, checkout écrasé, lien décalé, alertes JavaScript, description absente, prix et alignements anormaux, bouton checkout cassé, inventaire ralenti, endpoint lent en erreur. Les fichiers et lignes de référence sont dans `data/verite_terrain.json`. Le seuil cible est d'au moins 90 % des défauts réellement testés détectés. Un défaut indisponible n'entre pas au dénominateur et est signalé séparément.

> **Brouillon à relire par Adam.** Résultat obtenu — évaluation, échantillon de 3 runs : `17/17`, `17/17`, `17/17` défauts détectés sur 17 documentés (`reports/metrics.json`) ; atteint. Résultat obtenu — exploration The Internet : `D16` détecté dans le run de référence à 20 pages (4 anomalies classées `(b)`) ; `D17` non détecté par l'explorateur au run à 100 pages ; cause : l'URL `/slow_external` n'apparaît dans aucun lien découvert dans `reports/explo/the-internet-max100/exploration.json` ; non atteint pour `D17` en exploration.

### Taux de faux positifs

> **Brouillon à relire par Adam.**

Cinq contrôles sains sont rejoués à chaque run, soit 15 exécutions sur trois runs : inventaire et tri Sauce Demo, panier et checkout Sauce Demo, accueil The Internet, contrat API sur 500 avis Allociné et contrat UI sur un avis Allociné. Le seuil cible est un taux de faux positifs inférieur ou égal à 10 %. Un faux positif est une anomalie signalée alors que le contrôle sain et la cible sont conformes.

> **Brouillon à relire par Adam.** Résultat obtenu — échantillon de 3 runs, 5 contrôles sains par run : `0/5`, `0/5`, `0/5` contrôles signalés à tort, soit `0/15` sur 15 exécutions (`reports/metrics.json`) ; atteint.

### Durée d'exécution

> **Brouillon à relire par Adam.**

La durée de référence est la somme des cinq contrôles sains d'un run, captures comprises. Le seuil cible est de 120 secondes au maximum pour ces contrôles, avec un 95e centile inférieur ou égal à 25 secondes. Le seuil indicatif de 20 secondes par contrôle n'est pas automatisé et un dépassement est reporté dans les limites. La durée de l'évaluation complète, qui inclut les 17 défauts et l'endpoint volontairement lent, est mesurée et reportée séparément ; elle n'entre pas dans le seuil de 120 secondes. Les temps de démarrage de `sentiment-app` sont mesurés séparément.

> **Brouillon à relire par Adam.** Résultat obtenu — échantillon de 3 runs (`reports/metrics.json`) : durée des cinq contrôles `21 294 / 18 561 / 17 652 ms` (médiane `18 561 ms`, maximum `21 294 ms` ≤ `120 000 ms`) et p95 `5 345 / 5 910 / 5 766 ms` (maximum `5 910 ms` ≤ `25 000 ms`) ; atteint. Durée complète reportée séparément : `84 148 / 79 655 / 78 908 ms`.

### Seuils d'acceptation

> **Brouillon à relire par Adam.**

La livraison est acceptée si le taux de détection est supérieur ou égal à 90 %, le taux de faux positifs inférieur ou égal à 10 % et la durée des contrôles sains inférieure ou égale à 120 secondes. Trois exécutions consécutives doivent donner les mêmes verdicts sur les défauts et les contrôles. Un seul échec de reproductibilité bloque l'acceptation.

> **Brouillon à relire par Adam.** Résultat obtenu — échantillon de 3 runs consécutifs : `17/17` défauts et `0/5` faux positifs identiques à chaque run (`reports/metrics.json`) ; atteint pour les verdicts d'évaluation. Un échec intermittent de deadline Hypothesis dans la suite pytest a été observé sous charge puis corrigé sans modifier les seuils applicatifs ; l'écart est documenté dans `docs/journal.md` et les deux exécutions finales sont enregistrées au bloc P12.

### Méthode de mesure

> **Brouillon à relire par Adam.**

Le script `scripts/evaluer_agent.py` (TP2) lance `sentiment-app`, exécute les 17 défauts et les 5 contrôles contre les cibles réelles, puis calcule les indicateurs. Il écrit `reports/evaluation_run_1.json` à `reports/evaluation_run_3.json`, `reports/evaluation.json` et `reports/metrics.json` avec l'historique des runs et un résumé min/médiane/max. Les valeurs sont reportées dans le journal uniquement après une exécution réelle. Le serveur `tests/fixtures/serveur_fautif.py` reste utilisé par les tests unitaires, pas par les métriques officielles.
