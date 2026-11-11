# Fiche de cadrage du projet

**Cours** : Développement et déploiement d’applications intelligentes — Projet d’agent IA
**Travail** : individuel
**Version du document** : 1.0, 2026-11-11

---

## 1. Identification du binôme

|  | Membre 1 | Membre 2 |
| :--- | :--- | :--- |
| Nom | Chouikh | Sans objet — travail individuel |
| Prénom | Adam | Sans objet |
| Adresse courriel | adam.chouikh@emsi-edu.ma | Sans objet |
| Groupe / Section | Groupe 2 | Sans objet |

---

## 2. Projet choisi

- **Numéro du projet** : 13
- **Intitulé du projet** : Agent QA logiciel
- **Type** : ☑ Informatique (1 à 20)  ☐ Industriel (21 à 40)
- **Catégorie** : Génie logiciel / qualité logicielle

---

## 3. Descriptif proposé

### Problème à résoudre

Les vérifications manuelles d’une application web sont lentes et difficiles à reproduire :
il faut lancer les services, saisir des données, comparer les résultats attendus aux résultats
observés, puis refaire les captures après chaque modification. Les scripts ponctuels ne
produisent pas toujours de rapport commun, ne gèrent pas les changements de sélecteurs et ne
distinguent pas clairement une anomalie applicative d’une panne réseau. L’agent QA automatise
ces parcours en lecture seule, compare les observations aux contrats déclarés et produit des
preuves datées et consultables.

### Utilisateurs cibles

L’utilisateur principal est le développeur ou l’étudiant qui doit vérifier une version avant
un dépôt. L’enseignant ou un relecteur peut ensuite consulter le rapport et les captures sans
relancer les scénarios. Aucun utilisateur n’a besoin de connaître Playwright pour lire le
résultat.

### Fonctionnalités principales de l’agent

1. Rejouer des scénarios API et UI déclaratifs sur plusieurs cibles autorisées.
2. Détecter les erreurs HTTP, anomalies de contenu, lenteurs et images cassées.
3. Produire des rapports JSON, Markdown et HTML avec captures et historique.
4. Explorer un site autorisé en respectant `robots.txt`, les limites et la lecture seule.

### Périmètre retenu pour le cours

| Inclus dans le projet | Exclu du projet (hors périmètre) |
| :--- | :--- |
| Scénarios déclaratifs, CLI, API FastAPI et interface Streamlit | Modification ou correction automatique des applications cibles |
| Cibles Sauce Demo, The Internet et `sentiment-app` en lecture seule | Authentification à des services privés non fournis |
| Dataset public Allociné, échantillon stratifié et traçabilité des sources | Entraînement ou réentraînement d’un modèle de sentiment |
| Rapports JSON/Markdown/HTML, captures, historique et métriques | Génération de rapports par un modèle de langage |
| Explorateur de sites avec limites de pages et de profondeur | Contournement de `robots.txt`, de TLS ou des protections des sites |
| Tests automatisés, couverture, CI et paquet installable | Déploiement cloud multi-utilisateur et conteneurisation Docker |

---

## 4. Dataset

| Élément | Réponse |
| :--- | :--- |
| Nom du fichier CSV joint ou lien | Aucun CSV figé n’est versionné. Source : [tblard/allocine](https://huggingface.co/datasets/tblard/allocine), fichier `allocine/test-00000-of-00001.parquet`. |
| Source (site, organisme, génération propre) | Jeu public `tblard/allocine`, cité par Théo Blard ; téléchargement à l’exécution avec contrôle HTTP, taille et SHA256. |
| Taille approximative (lignes, colonnes, Mo) | 20 000 avis, 2 colonnes principales, fichier Parquet de 7 580 549 octets. Échantillon officiel : 500 avis. |
| Licence ou conditions d’utilisation | Licence MIT. |
| Format des données (CSV, JSON, PDF, logs, images) | Parquet pour la source ; JSON pour `data/verite_terrain.json` et les rapports ; PNG pour les captures. |

### Description des colonnes ou champs principaux

| Colonne / Champ | Type | Description | Exemple de valeur |
| :--- | :--- | :--- | :--- |
| `review` | chaîne de caractères | Avis de spectateur en français, d’au plus 2 000 caractères | `Livraison rapide, produit conforme, très satisfait` |
| `label` | entier | Sentiment binaire du jeu Allociné : `0` négatif, `1` positif | `1` |
| `split` | chaîne de caractères | Partition utilisée ; le projet utilise le split `test` | `test` |
| `echantillon` | dérivé | Tirage stratifié de 500 avis, 250 négatifs et 250 positifs, graine `42` | `500 avis, graine 42` |

### Si les données sont générées ou simulées, décrivez la méthode

Les données ne sont pas simulées. Le fichier source complet est téléchargé à l’exécution,
vérifié par SHA256 puis conservé dans un cache ignoré par Git. Un échantillon aléatoire
stratifié et équilibré de 500 avis est tiré avec la graine `42` ; la graine, l’URL, le code
HTTP, la taille, le SHA256 et les versions du navigateur sont enregistrés dans les rapports.
Un CSV peut être produit avec l’option `--csv` uniquement comme document d’exemple, jamais
pour les métriques officielles. Les avis Allociné servent d’entrées réalistes pour tester le
contrat API/UI ; leurs labels ne servent pas de vérité terrain pour l’exactitude du modèle de
`sentiment-app`.

---

## 5. Proposition de maquette

### 5.1 Interface et flux d’interaction

**Type d’interface** : ☑ Application web  ☑ Interface en ligne de commande  ☑ API
☐ Chatbot  ☐ Tableau de bord  ☐ Autre

| Écran / Étape | Ce que l’utilisateur fait (entrée) | Ce que l’agent renvoie (sortie) |
| :--- | :--- | :--- |
| 1. Lancer une évaluation | Choisit une cible et des scénarios dans Streamlit, ou lance `agent-qa run` | Identifiant du run, statut, tableau des résultats et anomalies |
| 2. Explorer un site | Saisit une URL autorisée, une profondeur et un nombre maximal de pages | Pages visitées, anomalies, ressources ignorées, captures et rapports |
| 3. Consulter un rapport | Ouvre l’historique ou le fichier JSON/Markdown/HTML | Rapport daté, preuves, durées, captures et codes de sortie |

**Lien ou fichier de la maquette** : captures réelles de l’interface dans
[`docs/captures/tp5-accueil.png`](docs/captures/tp5-accueil.png),
[`docs/captures/tp5-run-en-cours.png`](docs/captures/tp5-run-en-cours.png),
[`docs/captures/tp5-rapport.png`](docs/captures/tp5-rapport.png) et
[`docs/captures/explo-formulaire.png`](docs/captures/explo-formulaire.png). Ces images
montrent l’interface Streamlit réelle, pas une maquette Figma.

### 5.2 Schéma d’architecture de l’agent

```mermaid
flowchart TD
    U[Utilisateur] --> CLI[CLI agent-qa]
    U --> UI[Interface Streamlit]
    UI --> API[API FastAPI]
    CLI --> O[Orchestrateur de scénarios]
    API --> O
    O --> S[Scénarios JSON validés]
    O --> P[Playwright / HTTP]
    P --> C[Cibles autorisées]
    O --> D[Données Allociné et vérité terrain]
    O --> R[Rapports JSON / Markdown / HTML]
    O --> G[Captures PNG]
    R --> H[Historique et métriques]
```

### Explication du schéma

L’utilisateur passe par la CLI, l’interface Streamlit ou l’API FastAPI. L’orchestrateur charge
des scénarios JSON validés par schéma, exécute les actions avec Playwright ou des requêtes
HTTP, puis normalise les observations. Les cibles sont limitées par une liste blanche, le
respect de `robots.txt` et un mode lecture seule. Le dataset Allociné et
`data/verite_terrain.json` servent de références pour les contrats et l’évaluation. Les
résultats sont écrits dans des rapports JSON, Markdown et HTML, avec captures PNG et
historique. Le schéma ne contient volontairement ni LLM ni base vectorielle : la version
livrée est un agent déterministe, ce qui rend les verdicts reproductibles et les coûts
d’exécution nuls hors temps machine.

---

## 6. Technologies et outils

### 6.1 Développement

| Catégorie | Outil ou technologie choisi | Justification du choix |
| :--- | :--- | :--- |
| Langage de programmation | Python 3.12 | Écosystème mature pour Playwright, FastAPI, les tests et le packaging. |
| Framework d’agents | Orchestrateur maison, sans LangChain/CrewAI/AutoGen | Les scénarios sont déterministes ; un framework LLM ajouterait de la complexité sans besoin métier. |
| Modèle LLM | Aucun | Le projet ne dépend d’aucun appel LLM : pas de coût par requête, pas d’hallucination et résultats reproductibles. |
| Base vectorielle | Aucune | Pas de RAG ni de recherche sémantique ; les données sont des scénarios JSON et un dataset tabulaire. |
| Bibliothèques principales | Playwright, FastAPI, Streamlit, jsonschema, pyarrow | Navigation réelle, API, interface, validation des scénarios et lecture du Parquet Allociné. |
| Outils de test | pytest, pytest-cov, Hypothesis, ruff, mypy, pre-commit | Tests unitaires et d’intégration, couverture, propriétés, qualité statique et contrôles avant commit. |
| Gestion de version | Git et GitHub | Historique, branches, tags `v1.0.0`, `v1.1.0`, `v1.1.1` et CI sur chaque push. |

### 6.2 Déploiement

| Catégorie | Outil ou technologie choisi | Justification du choix |
| :--- | :--- | :--- |
| Conteneurisation | Aucune dans cette version | L’exécution cible est locale avec Playwright et `sentiment-app` ; Docker n’est pas nécessaire pour la démonstration demandée. |
| Hébergement | Poste local Windows et dépôt GitHub | Les services FastAPI/Streamlit et les navigateurs sont déjà disponibles localement ; aucun cloud n’est requis. |
| CI/CD | GitHub Actions | Vérifie à chaque push l’environnement, `ruff`, `mypy`, les tests et la couverture minimale de 90 %. |
| Monitoring et journalisation | Rapports JSON/Markdown/HTML, historique `reports/metrics.json` et codes de sortie | Traçabilité suffisante pour un outil de QA local, sans service APM externe. |
| Gestion des secrets et clés API | Variables d’environnement, aucun secret versionné | Les identifiants Sauce Demo sont lus dans `SAUCE_USER` et `SAUCE_PASSWORD` ; les rapports ne les exposent pas. |
| Exposition de l’application | CLI, API FastAPI sur `127.0.0.1:8100`, interface Streamlit sur `127.0.0.1:8502` | Accès local contrôlé, sans exposition publique ni dépendance à un hébergeur. |

---

## 7. Répartition des tâches et calendrier

| Étape | Responsable | Date de début | Date de fin | Livrable |
| :--- | :--- | :--- | :--- | :--- |
| Cadrage et choix des données | Adam (solo) | 2026-11-04 | 2026-11-06 | `docs/cadrage.md` et cette fiche |
| Préparation du dataset | Adam (solo) | 2026-11-06 | 2026-11-08 | Téléchargement vérifié, échantillon 500, `data/SOURCES.md` |
| Développement du cœur de l’agent | Adam (solo) | 2026-11-06 | 2026-11-08 | Scénarios, runner, rapports et captures |
| Intégration des outils et de la mémoire | Adam (solo) | 2026-11-08 | 2026-11-09 | Replis de sélecteurs, historique, métriques et explorateur |
| Interface utilisateur | Adam (solo) | 2026-11-07 | 2026-11-09 | Streamlit, API FastAPI et captures |
| Tests et évaluation | Adam (solo) | 2026-11-06 | 2026-11-11 | 222 tests passés, couverture 91,07 %, évaluation 17/17 |
| Conteneurisation et déploiement | Adam (solo) | 2026-11-08 | 2026-11-11 | Roue installable, CI GitHub Actions ; Docker exclu |
| Documentation et présentation | Adam (solo) | 2026-11-08 | 2026-11-11 | README, journal, guides et fiche de cadrage |

Le travail est individuel : toutes les tâches sont réalisées par Adam Chouikh. Les dates
correspondent à l’historique Git et au journal du dépôt.

---

## 8. Questionnaire de cadrage

### Compréhension du besoin

**Q1. Quel problème concret votre agent résout-il, et comment ce problème est-il traité
aujourd’hui sans agent IA ?**

L’agent résout le problème de la vérification répétitive et peu traçable d’applications web.
Aujourd’hui, la vérification se fait manuellement : lancer l’API et Streamlit, saisir des avis,
comparer les verdicts, refaire les captures et vérifier quelques pages publiques. Cette méthode
dépend de la mémoire de l’opérateur, produit peu de preuves et devient difficile à reproduire
après un changement de sélecteur ou de version. L’agent transforme ces contrôles en scénarios
explicites, les rejoue avec Playwright et écrit un rapport daté avec les valeurs observées.

**Q2. Qui est l’utilisateur final de votre agent, et comment interagit-il avec lui au
quotidien ?**

L’utilisateur final est un développeur ou un étudiant qui doit valider une version avant un
dépôt. Il lance la CLI pour une vérification rapide, ouvre l’interface Streamlit pour choisir
des scénarios et suivre un run, puis consulte le rapport JSON, Markdown ou HTML. L’enseignant
ou un relecteur peut lire le même rapport et les captures sans installer Playwright ni
connaître le code. L’interaction reste locale et en lecture seule.

**Q3. Quelle valeur ajoutée apporte l’agent par rapport à une solution classique (script,
règles fixes, recherche manuelle) ?**

Un script ponctuel sait exécuter une action, mais il ne fournit pas de contrat commun, de
rapport multi-format, de captures, d’historique ni de gestion des sélecteurs qui changent.
L’agent ajoute des scénarios déclaratifs validés, des replis de sélecteurs, une classification
des anomalies, des limites de pages et une exploration respectueuse de `robots.txt`. Il rend
les résultats comparables entre versions et distingue une anomalie applicative d’une
indisponibilité réseau. La valeur vient donc de la répétabilité et de la preuve, pas d’un
modèle de langage.

### Raisonnement et comportement de l’agent

**Q4. Quelles sont les entrées de l’agent et quelles sorties produit-il ? Donnez un exemple
complet d’interaction.**

Les entrées sont une cible autorisée, des scénarios JSON, une URL, une profondeur, un nombre
maximal de pages, un timeout et, pour Sauce Demo, des identifiants fournis par variables
d’environnement. Les sorties sont un rapport JSON, une version Markdown, une version HTML, des
captures PNG et un code de sortie. Exemple : l’utilisateur lance
`agent-qa run --cible sentiment-app --api-url http://127.0.0.1:8000 --ui-url http://127.0.0.1:8501`.
L’agent exécute S1 à S6, vérifie le contrat API/UI, puis renvoie les verdicts, les durées, les
anomalies et les captures. Pour un site, `agent-qa explorer ... --max-pages 5` renvoie les
pages visitées, les anomalies et les ressources ignorées.

**Q5. Quelles décisions l’agent prend-il de façon autonome, et quels outils externes
appelle-t-il pour y parvenir (recherche, base de données, exécution de code, API) ?**

L’agent décide de l’ordre de visite, du respect de la profondeur et du nombre maximal de pages,
de l’application de `robots.txt`, du choix d’un sélecteur de repli, de la classification d’une
observation en anomalie et de la poursuite après une erreur de navigation. Il peut aussi
ignorer un lien de téléchargement et continuer l’exploration. Ses outils sont Playwright pour
le navigateur, les requêtes HTTP pour l’API, `jsonschema` pour valider les scénarios, le
système de fichiers pour les rapports et les captures, et `pyarrow` pour lire le Parquet
Allociné. Il n’appelle ni LLM ni moteur de recherche externe.

**Q6. Quel type de mémoire votre agent utilise-t-il (contexte de conversation, mémoire à long
terme, base vectorielle) et pourquoi ?**

L’agent n’utilise pas de mémoire conversationnelle ni de base vectorielle, car chaque run doit
être reproductible à partir de ses entrées. Sa mémoire à long terme est constituée par les
rapports et l’historique `reports/metrics.json`, qui conservent les runs, les durées et les
verdicts pour comparaison. Cette mémoire est volontairement fichière et inspectable : elle
suffit pour suivre une régression sans ajouter de dépendance à une base de données.

### Données

**Q7. Décrivez la qualité de vos données : valeurs manquantes, bruit, déséquilibre, biais
potentiels. Quelles étapes de préparation sont prévues ?**

Le jeu Allociné contient 20 000 avis de test, avec 10 408 avis négatifs et 9 592 avis positifs ;
l’échantillon officiel est stratifié à 250 négatifs et 250 positifs pour éviter un déséquilibre
de classe. Les textes sont en français, issus du domaine du cinéma, et font au plus 2 000
caractères. Aucune correction manuelle du texte n’est appliquée : le fichier est vérifié par
SHA256, la longueur et le label sont contrôlés, puis l’échantillon est tiré avec une graine
fixe. Le biais principal est le décalage entre des avis de cinéma et les avis produits pour
`sentiment-app` ; les labels Allociné ne sont donc pas utilisés comme vérité terrain de
l’application.

**Q8. Quelles sont les limites de votre dataset, et comment ces limites influencent-elles les
résultats attendus de l’agent ?**

Le dataset ne représente pas tous les domaines ni tous les styles d’écriture, et il ne contient
pas de vérité terrain pour le modèle de `sentiment-app`. Les sites publics peuvent changer ou
être indisponibles. Le défaut `D17` (`slow_external`) a été détecté lors de l’évaluation
API/UI (`31 353 ms`), mais il n’a pas été rencontré lors des runs d’exploration à 20 et
100 pages. En conséquence, l’agent ne revendique pas un taux de précision global : il
mesure la détection des défauts documentés, les faux positifs sur des contrôles sains et la
reproductibilité. Les résultats dépendent aussi du réseau, du certificat TLS et de la version
du navigateur, qui sont enregistrés dans les rapports.

### Architecture et choix techniques

**Q9. Justifiez le choix de votre framework d’agents et de votre modèle LLM. Quelles
alternatives avez-vous écartées et pourquoi ?**

Il n’y a ni framework d’agents ni modèle LLM dans la version livrée. L’orchestrateur est un
module Python qui charge des scénarios déclaratifs et applique des contrats vérifiables. Les
alternatives LangChain, CrewAI ou AutoGen ont été écartées parce qu’elles ajouteraient une
dépendance, un coût d’appels et une variabilité inutiles pour des tests QA. Un LLM pourrait
aider à générer ou expliquer des scénarios, mais il ne serait pas la source de vérité du
verdict. Le choix assumé est donc un agent déterministe, testable et reproductible.

**Q10. Comment votre architecture gère-t-elle les erreurs (outil indisponible, réponse du LLM
incohérente, données manquantes) ?**

Chaque page est analysée dans un `try/except` : une erreur de navigation est enregistrée dans
`erreurs_navigation`, un téléchargement dans `ressources_non_explorees`, et l’exploration
continue. Si le navigateur ou une ressource essentielle devient indisponible, l’agent écrit un
rapport partiel avec `interruption`, la CLI retourne `1` et l’API marque l’exploration
`echoue`. Les sélecteurs disposent de replis et les timeouts sont explicites. Il n’y a pas de
réponse LLM à vérifier, puisque le projet n’en utilise pas ; les données manquantes sont
signalées dans le rapport plutôt que remplacées par une valeur inventée.

### Déploiement

**Q11. Décrivez l’environnement de déploiement cible. Comment un utilisateur accède-t-il à
l’agent une fois déployé ?**

L’environnement cible est un poste Windows avec Python 3.12, Chromium installé par Playwright
et les dépendances du projet. L’utilisateur accède à l’agent par la commande `agent-qa`, par
l’API FastAPI locale sur `127.0.0.1:8100` ou par Streamlit sur `127.0.0.1:8502`. Le paquet est
installable depuis une roue Python et la CI GitHub Actions vérifie la qualité. Il n’y a pas de
déploiement cloud ni d’URL publique dans cette version.

**Q12. Quels sont les coûts d’exploitation attendus (appels au LLM, hébergement, stockage) et
comment comptez-vous les maîtriser ? Que se passe-t-il si le nombre d’utilisateurs augmente ?**

Les coûts d’appels LLM sont nuls, car aucun LLM n’est utilisé. Les coûts se limitent au temps
machine, au stockage des rapports et des captures, et à l’hébergement local. Ils sont maîtrisés
par les limites de pages, de profondeur et de délai, par l’échantillon de 500 avis et par un
cache pour le dataset. Si le nombre d’utilisateurs augmente, l’exécution locale ne suffira pas :
il faudrait ajouter une file de tâches, un serveur dédié et éventuellement une
conteneurisation. Cette évolution est hors périmètre de la version actuelle.

### Évaluation

**Q13. Quelles métriques utiliserez-vous pour évaluer votre agent (exactitude, pertinence des
réponses, temps de réponse, taux de résolution) et quel est votre critère de réussite ?**

Les métriques principales sont le taux de détection des 17 défauts documentés, le taux de faux
positifs sur 5 contrôles sains, la durée des contrôles sains et la reproductibilité sur trois
runs. Les résultats de référence sont 17/17 défauts détectés, 0/5 faux positifs et une durée
des contrôles sains sous 120 secondes. La qualité logicielle est suivie par 222 tests passés,
5 tests réseau ignorés et une couverture de 91,07 %. Le critère de réussite est de conserver
au moins 90 % de détection, au plus 10 % de faux positifs et des verdicts identiques sur trois
exécutions consécutives.

**Q14. Quels tests prévoyez-vous (tests unitaires, scénarios de bout en bout, jeu de questions
de référence) et comment seront-ils automatisés ?**

Les tests comprennent des tests unitaires sur les sélecteurs, les checks, les rapports et la
CLI, des tests d’intégration sur l’API et l’interface, des tests Playwright de bout en bout sur
des serveurs locaux et des tests réseau optionnels. Un jeu de 17 défauts documentés et de 5
contrôles sains sert de référence d’évaluation. L’ensemble est lancé par `pytest`, avec
couverture et seuil de 90 %, puis `ruff`, `mypy` et `pre-commit`. GitHub Actions rejoue ces
contrôles à chaque push.

### Risques

**Q15. Identifiez les principaux risques de votre projet (hallucinations, sécurité, fuite de
données, éthique, dépendance aux API externes) et décrivez les mesures prévues pour chacun.**

Le risque d’hallucination est absent de la version actuelle, car aucun LLM ne produit de
verdict. Le risque principal est le faux positif lié à une lenteur réseau ou à un sélecteur
modifié ; il est limité par des timeouts explicites, des replis, des contrôles sains et une
lecture humaine des anomalies. Les sites externes peuvent devenir indisponibles ou changer :
les résultats sont datés, les ressources ignorées sont listées et un rapport partiel est
conservé. Les secrets Sauce Demo restent dans des variables d’environnement et ne sont pas
écrits dans les rapports. Les données Allociné sont publiques et sous licence MIT ; aucun
contenu personnel n’est ajouté. Enfin, l’outil travaille en lecture seule, respecte
`robots.txt` et limite les domaines autorisés.

---

## 9. Liste de vérification avant de remettre

- [x] Le fichier est nommé selon la convention adaptée au travail individuel :
  `Chouikh_Projet13.md`
- [x] Les informations du membre et le groupe sont renseignés
- [x] Le numéro et l’intitulé du projet correspondent au cadrage du dépôt : projet 13,
  « Agent QA logiciel »
- [x] Le descriptif précise le périmètre inclus et exclu
- [x] Le dataset est fourni par un lien fonctionnel, avec description des colonnes
- [x] Les captures d’interface et le schéma d’architecture sont inclus
- [x] Les deux tableaux de technologies sont remplis avec justifications
- [x] La répartition des tâches et le calendrier sont complétés
- [x] Les 15 questions ont reçu une réponse détaillée
- [ ] Le document sera relu par Adam avant remise
