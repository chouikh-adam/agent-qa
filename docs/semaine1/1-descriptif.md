# Livrable 1 — Descriptif du projet

**Rédacteur** : Adam Chouikh
**Relecteur** : Enseignant — validation demandée
**Fichier** : `docs/semaine1/1-descriptif.md`

## 1.1 Contexte et problème

Les vérifications manuelles d’une application web sont lentes et difficiles à reproduire :
il faut lancer les services, saisir des données, comparer les résultats attendus aux résultats
observés, puis refaire les captures après chaque modification. Les scripts ponctuels ne
produisent pas toujours de rapport commun et ne distinguent pas clairement une anomalie
applicative d’une panne réseau. L’agent QA automatise ces parcours en lecture seule et
conserve les preuves de chaque exécution.

## 1.2 Objectif

Automatiser la vérification d’applications web par des scénarios utilisateurs rejouables avec
Playwright et des contrats API, puis produire un verdict, des captures et un rapport exploitable.

## 1.3 Utilisateurs cibles et scénario d’usage principal

L’utilisateur principal est le développeur ou l’étudiant qui veut vérifier une version avant un
dépôt. L’enseignant ou un relecteur consulte ensuite le rapport sans relancer les scénarios.

1. L’utilisateur démarre la cible et l’agent.
2. Il choisit une cible et un ou plusieurs scénarios dans l’interface ou la CLI.
3. L’agent exécute les actions et compare les observations aux attendus.
4. L’utilisateur suit le verdict, la durée et les anomalies.
5. Il ouvre le rapport JSON, Markdown ou HTML et les captures.

## 1.4 Fonctionnalités du MVP

| N° | Fonctionnalité | Ce que l’utilisateur voit ou obtient | Priorité |
| :--- | :--- | :--- | :--- |
| F1 | Exécuter des scénarios UI et API | Un verdict par scénario, avec durée et valeurs observées | Indispensable |
| F2 | Détecter et classer les anomalies | Une liste typée : erreur HTTP, page cassée, élément absent, contenu inattendu, lenteur | Indispensable |
| F3 | Produire des rapports et des captures | Rapports JSON, Markdown et HTML, captures PNG et historique | Indispensable |

Trois fonctionnalités correspondent à la fourchette haute du format binôme. Le travail est
individuel ; aucune fonctionnalité supplémentaire n’est nécessaire pour le MVP.

## 1.5 Services et composants techniques

| Service ou composant | Rôle dans le projet | Technologie choisie | Pourquoi ce choix |
| :--- | :--- | :--- | :--- |
| Modèle (LLM ou ML) | Aucun verdict généré par un modèle | Aucun | Résultats déterministes, pas d’hallucination et aucun coût d’appel |
| Recherche ou mémoire | Historique des runs et rapports | Système de fichiers, JSON | Traçabilité suffisante sans base vectorielle |
| Outils appelés par l’agent | Navigation, requêtes API, validation, lecture du dataset | Playwright, HTTP, `jsonschema`, `pyarrow` | Outils standards, testables et reproductibles |
| API | Lancer et suivre les runs et explorations | FastAPI | API typée, documentation interactive automatique |
| Interface | Choisir une cible, lancer un run, lire un rapport | Streamlit | Interface Python rapide à maintenir |
| Conteneur et intégration continue | Vérifier la qualité à chaque push | Pas de Docker ; GitHub Actions | Pas de besoin de conteneur pour une exécution locale ; CI reproductible |

## 1.6 Hors périmètre

- Modification ou correction automatique des applications cibles.
- Entraînement ou réentraînement d’un modèle de sentiment.
- Génération de rapports par un LLM.
- Authentification à des services privés non fournis.
- Déploiement cloud multi-utilisateur et conteneurisation Docker.
- Tests visuels, d’accessibilité, de charge, de sécurité et multi-navigateur.
- Contournement de `robots.txt`, de TLS ou des protections des sites.

## 1.7 Écart avec la fiche du catalogue

Le catalogue propose Selenium ou Playwright : le projet choisit **Playwright** pour couvrir
l’interface et les captures. Il n’ajoute aucun LLM, conformément à la colonne « Non » de la
fiche. Le projet ajoute un explorateur de sites autorisés, une API FastAPI et une interface
Streamlit ; il retire Selenium et Docker, hors besoin pour le MVP.

## Critères d’acceptation

- [x] Le problème et l’utilisateur sont compréhensibles sans le catalogue.
- [x] Le nombre de fonctionnalités est adapté au format binôme (3).
- [x] Chaque fonctionnalité est démontrable.
- [x] Chaque composant technique a une justification.
- [x] Le hors périmètre est rempli.
