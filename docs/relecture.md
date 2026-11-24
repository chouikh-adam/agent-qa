# Aide à la relecture — marques restantes

102 marques de relecture sont conservées dans les fichiers suivants. Aucune n'a été retirée ni modifiée ; cette page ne fait que les recenser, par priorité.

| Fichier : ligne | Section | À vérifier | Source du fait |
|---|---|---|---|
| `docs/cadrage.md:8` | Cadrage — Agent QA logiciel | Statut global du document | `docs/cadrage.md:1-6` |
| `docs/cadrage.md:12` | Fiche 1 — Problème, utilisateurs et application cible | Ensemble de la fiche 1 | `docs/cadrage.md:10-60` |
| `docs/cadrage.md:16` | Problème | Formulation du problème | `docs/cadrage.md:14-18` |
| `docs/cadrage.md:22` | Utilisateurs | Utilisateur principal et relecteur | `docs/cadrage.md:20-24` |
| `docs/cadrage.md:28` | Application cible | URL, dépôt cible et modèle | `agent/config.py`, `docs/cadrage.md:26-32` |
| `docs/cadrage.md:36` | Approche retenue | Une seule approche cochée | `docs/cadrage.md:34-41` |
| `docs/cadrage.md:45` | Justification | Justification initiale | `docs/cadrage.md:43-47` |
| `docs/cadrage.md:49` | Justification | Trois critères cités : vérifiabilité, coût, reproductibilité | `reports/metrics.json`, `docs/cadrage.md:47-49` |
| `docs/cadrage.md:53` | Périmètre | Périmètre TP1 puis TP2 à TP6 | `docs/cadrage.md:49-53` |
| `docs/cadrage.md:59` | Risques | Risques et absence de seuil modifié | `agent/config.py`, `docs/cadrage.md:55-59` |
| `docs/cadrage.md:65` | Fiche 2 — Scénarios, données d'entrée et de sortie | Ensemble de la fiche 2 | `docs/cadrage.md:61-100` |
| `docs/cadrage.md:69` | Scénarios | Les six scénarios S1 à S6 | `cibles/sentiment-app/scenarios/*.json` |
| `docs/cadrage.md:80` | Scénarios | Valeurs attendues confrontées à une exécution réelle | `cibles/sentiment-app/scenarios/*.json`, `data/verite_terrain.json` |
| `docs/cadrage.md:88` | Données d'entrée | Avis, espaces et fichier CSV | `data/SOURCES.md`, `cibles/sentiment-app/scenarios/` |
| `docs/cadrage.md:94` | Données de sortie | Rapports JSON, Markdown et captures | `agent/report.py`, `reports/` |
| `docs/cadrage.md:100` | Critères d'acceptation | Définition d'une anomalie détectée | `agent/scenarios.py`, `tests/test_limites.py` |
| `docs/cadrage.md:106` | Fiche 3 — Critères de réussite mesurables | Ensemble des critères mesurables | `docs/cadrage.md:102-142` |
| `docs/cadrage.md:110` | Taux de détection des défauts documentés | Définition et seuil du taux de détection | `data/verite_terrain.json` |
| `docs/cadrage.md:114` | Taux de détection des défauts documentés | 17/17 sur 3 runs ; D16 détecté, D17 non détecté en exploration | `reports/metrics.json`, `reports/explo/the-internet-max100/exploration.json` |
| `docs/cadrage.md:118` | Taux de faux positifs | Définition et seuil du taux de faux positifs | `reports/metrics.json` |
| `docs/cadrage.md:122` | Taux de faux positifs | 0/15 faux positifs sur 3 runs × 5 contrôles | `reports/metrics.json` |
| `docs/cadrage.md:126` | Durée d'exécution | Seuils 120 s et p95 25 s | `agent/config.py`, `docs/cadrage.md:118-122` |
| `docs/cadrage.md:130` | Durée d'exécution | Durées 21 294 / 18 561 / 17 652 ms et p95 5 345 / 5 910 / 5 766 ms | `reports/metrics.json` |
| `docs/cadrage.md:134` | Seuils d'acceptation | Conditions d'acceptation inchangées | `docs/cadrage.md:124-128` |
| `docs/cadrage.md:138` | Seuils d'acceptation | 3 runs identiques et écart Hypothesis documenté | `reports/metrics.json`, `docs/journal.md` bloc P12 |
| `docs/cadrage.md:142` | Méthode de mesure | Script et fichiers de métriques | `scripts/evaluer_agent.py`, `reports/metrics.json` |
| `docs/journal.md:9` | Journal de bord (travail individuel) — TP1 à TP6 | Statut individuel et période couverte | `docs/journal.md:1-9` |
| `docs/journal.md:57` | T0 — Structure initiale du dépôt | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc T0 du journal |
| `docs/journal.md:93` | T1 — Python, pip et navigateur Playwright | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc T1 du journal |
| `docs/journal.md:103` | T2 — Les trois fiches de cadrage | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc T2 du journal |
| `docs/journal.md:116` | T2 — Les trois fiches de cadrage | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc T2 du journal |
| `docs/journal.md:139` | T3 — Environnement Python et cible | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc T3 du journal |
| `docs/journal.md:168` | T4 — Smoke test réel et capture Streamlit | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc T4 du journal, `docs/captures/tp1-smoke.png` |
| `docs/journal.md:192` | T5 — Qualité statique | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc T5 du journal |
| `docs/journal.md:215` | T6 — Suite complète | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc T6 du journal |
| `docs/journal.md:250` | T7 — Diagnostic du poste | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc T7 du journal |
| `docs/journal.md:275` | T8 — Contrat des six scénarios | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc T8 du journal |
| `docs/journal.md:298` | T9 — Comparaisons et rapport | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc T9 du journal |
| `docs/journal.md:330` | T10 — Téléchargement et échantillon Allociné | Taille, SHA256, 500 avis et provenance | Bloc T10 du journal, `data/SOURCES.md` |
| `docs/journal.md:399` | T11 — Évaluation réelle sur Allociné, Sauce Demo et The Internet | 17/17, 0/5, durées et captures | Bloc T11 du journal, `reports/evaluation_run_*.json` |
| `docs/journal.md:441` | T12 — Qualité statique et suite complète | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc T12 du journal |
| `docs/journal.md:450` | Bilan du TP2 | Chiffres finaux du TP2 et anciennes valeurs historiques | `reports/metrics.json` |
| `docs/journal.md:482` | T13 — Tests de l'API | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc T13 du journal |
| `docs/journal.md:519` | T14 — Appels reels avec curl.exe | HTTP 200/202/200 et S1 en 101 ms | Bloc T14 du journal |
| `docs/journal.md:545` | T15 — Capture Playwright de /docs | Capture réelle de 41 973 octets | Bloc T15 du journal, `docs/captures/tp3-api-docs.png` |
| `docs/journal.md:572` | T16 — Qualite statique et suite complete | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc T16 du journal |
| `docs/journal.md:599` | T17 - Tests de limites et d'intégration | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc T17 du journal |
| `docs/journal.md:623` | T18 - Couverture | Couverture TP4 92 % et valeur actuelle 91,07 % | Bloc T18 du journal, `pytest -q --cov` |
| `docs/journal.md:653` | T19 - Évaluation 3 runs absolus et 3 runs relatifs | Faux positifs absolus/relatifs et durées | Bloc T19 du journal, `reports/tp4_*_run_*.json` |
| `docs/journal.md:684` | T20 - Qualité statique et pre-commit | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc T20 du journal |
| `docs/journal.md:711` | T21 - Tests du client et des fonctions de l'interface | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc T21 du journal |
| `docs/journal.md:746` | T22 - Capture réelle des quatre écrans | Quatre captures non vides | Bloc T22 du journal, `docs/captures/tp5-*.png` |
| `docs/journal.md:781` | T23 - Rapport réel produit par l'interface | Six scénarios et verdicts bruts | Bloc T23 du journal, `reports/runs/run-0001.json` |
| `docs/journal.md:818` | T24 - Suite complète, qualité et pre-commit | Couverture TP5 92 % et valeur actuelle 91,07 % | Bloc T24 du journal, `pytest -q --cov` |
| `docs/journal.md:846` | T25 - Version de la commande `agent-qa` | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc T25 du journal |
| `docs/journal.md:870` | T26 - Tests de la CLI | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc T26 du journal |
| `docs/journal.md:897` | T27 - Construction de la roue et de l'archive source | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc T27 du journal |
| `docs/journal.md:927` | T28 - Installation de la roue dans un environnement neuf | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc T28 du journal |
| `docs/journal.md:953` | T29 - Exécution réelle de S1 depuis la roue | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc T29 du journal |
| `docs/journal.md:977` | T30 - Serveur démarré depuis la roue | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc T30 du journal |
| `docs/journal.md:1011` | T31 - Dossier livrable, droits et archive ZIP | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc T31 du journal |
| `docs/journal.md:1051` | T32 - Contrôle final et tag `v0.6.0` | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc T32 du journal, `git tag -l` |
| `docs/journal.md:1089` | P2 - Données Allociné téléchargées à l'exécution | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc P2 du journal |
| `docs/journal.md:1132` | P3 - Générateur de scénarios depuis une spécification Markdown | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc P3 du journal |
| `docs/journal.md:1167` | P4 - Replis de sélecteurs et avertissements d'interface modifiée | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc P4 du journal |
| `docs/journal.md:1202` | P5 - Rapports Markdown/HTML, historique et métriques | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc P5 du journal |
| `docs/journal.md:1264` | P6 - Évaluation réelle, variabilité et démonstration des trois cibles | 17/17, 0/5, durées et 500 avis | Bloc P6 du journal, `reports/metrics.json` |
| `docs/journal.md:1284` | P6 - Évaluation réelle, variabilité et démonstration des trois cibles | Démo historique 1/6 et démo actuelle 3/6 | `reports/demo/sentiment-app.json` |
| `docs/journal.md:1321` | P7 - Documentation générique et guide de démonstration | Commande, Attendu, Obtenu, case, Commentaire, capture | Bloc P7 du journal |
| `docs/journal.md:1374` | P8 - Couverture, version `1.0.0` et livraison | Couverture 91,61 % historique et version 1.0.0 | Bloc P8 du journal, `pyproject.toml` |
| `docs/journal.md:1435` | P9 - Explorateur de sites et validations réelles | 20 pages/19 anomalies et HTTPS UITestingPlayground | Bloc P9 du journal, `reports/explo/` |
| `docs/journal.md:1502` | P10 - Documentation, version `1.1.0` et livraison | Version 1.1.0 et hashes historiques | Bloc P10 du journal, `git show v1.1.0` |
| `docs/journal.md:1561` | P11 - Robustesse des téléchargements et version `1.1.1` | Case repassée à vide pour D17 | `reports/explo/the-internet-max100/exploration.json` |
| `docs/journal.md:1567` | P11 - Robustesse des téléchargements et version `1.1.1` | Correctif du lien de téléchargement | `tests/test_explorateur_local.py:118`, `git show cc2fea8` |
| `docs/journal.md:1575` | P11 - Robustesse des téléchargements et version `1.1.1` | Deux runs The Internet conservés côte à côte | `reports/explo/the-internet/exploration.json`, `reports/explo/the-internet-max100/exploration.json` |
| `docs/journal.md:1588` | P11 - Robustesse des téléchargements et version `1.1.1` | Classement des 19 anomalies et D17 absent | `reports/explo/the-internet/exploration.json`, `data/verite_terrain.json` |
| `docs/journal.md:1595` | P11 - Robustesse des téléchargements et version `1.1.1` | Limites constatées, charge machine et CI | `docs/journal.md` section « Difficultés rencontrées » |
| `docs/journal.md:1623` | Bilan du TP1 | 20 passed, ruff et mypy | Bloc TP1 du journal |
| `docs/journal.md:1627` | Bilan du TP3 | API, capture et suite complète | Blocs T13 à T16 du journal |
| `docs/journal.md:1631` | Bilan du TP4 | Couverture TP4 et séries absolue/relatives | Blocs T17 à T20 du journal |
| `docs/journal.md:1635` | Bilan du TP5 | Captures, run interface et suite complète | Blocs T21 à T24 du journal |
| `docs/journal.md:1639` | Bilan du TP6 | 17/17, 0/5, démo 3/6 et suite complète | `reports/metrics.json`, `reports/demo/sentiment-app.json` |
| `docs/journal.md:1643` | Contrôle de conformité du journal et des chiffres | 43 cases, 1 case vide, 13 images, écarts corrigés | `docs/journal.md`, `git status --short` |
| `README.md:14` | agent-qa | Présentation générale et version livrée | `pyproject.toml`, `git status --short` |
| `README.md:94` | Résultats et limites de l'exploration | Runs 20 pages et 100 pages | `reports/explo/the-internet/exploration.json`, `reports/explo/the-internet-max100/exploration.json` |
| `README.md:107` | Résultats et limites de l'exploration | Correctif du lien de téléchargement | `tests/test_explorateur_local.py:118`, `git show cc2fea8` |
| `README.md:129` | Résultats et limites de l'exploration | Limites constatées et D17 | `docs/explorateur.md:236-246` |
| `README.md:239` | Qualité | Résultats pytest, ruff, mypy et pre-commit | `pytest -q --cov`, `ruff check .`, `mypy agent api ui`, `pre-commit run --all-files` |
| `docs/explorateur.md:3` | Explorateur de sites | Périmètre et garde-fous de l'outil | `agent/explorateur.py` |
| `docs/explorateur.md:111` | The Internet | Résultats réels des deux runs | `reports/explo/the-internet/exploration.json`, `reports/explo/the-internet-max100/exploration.json` |
| `docs/explorateur.md:134` | Run complémentaire, limite relevée, 100 pages | 100 pages, 55 anomalies, 311 242 ms | `reports/explo/the-internet-max100/exploration.json` |
| `docs/explorateur.md:169` | Classement des 19 anomalies du run de référence | Classement (a)/(b)/(c) et D16 | `reports/explo/the-internet/exploration.json`, `data/verite_terrain.json` |
| `docs/explorateur.md:191` | Défaut corrigé | Erreur « Download is starting » et correctif | `tests/test_explorateur_local.py:118`, `git show cc2fea8` |
| `docs/explorateur.md:236` | Limites | Limites de l'exploration et tests sous charge | `docs/explorateur.md:223-246`, `reports/explo/` |
| `docs/ajouter-une-cible.md:3` | Ajouter une cible | Procédure en cinq étapes | `docs/ajouter-une-cible.md`, `cibles/*.json` |
| `docs/demo.md:3` | Démonstration des trois cibles | Commandes, rapports et captures de démonstration | `reports/demo/`, `docs/captures/demo-*.png` |
| `docs/specs/README.md:3` | Spécifications de cibles | Format des spécifications et seuils | `schemas/scenario.schema.json`, `cibles/*/specs/*.md` |
| `docs/tp2-evaluation.md:8` | TP2 — Évaluation de l'agent QA | 17/17, 0/5, durées et 500 avis | `reports/metrics.json`, `reports/evaluation_run_*.json` |
| `docs/tp3-api.md:3` | TP3 : API de l'agent QA | Routes réelles et capture /docs | `api/main.py`, `docs/captures/tp3-api-docs.png` |
| `docs/tp4-qualite.md:8` | TP4 : tests approfondis, couverture et seuil de lenteur relatif | Couverture TP4 et faux positifs absolus/relatifs | `reports/tp4_absolu_run_*.json`, `reports/tp4_relatif_run_*.json` |
| `docs/tp5-interface.md:8` | TP5 : interface Streamlit de l'agent QA | Captures et rapport réel de l'interface | `docs/captures/tp5-*.png`, `reports/runs/run-0001.json` |
| `docs/tp6-livraison.md:8` | TP6 : packaging, commande `agent-qa` et livrable | Historique TP6, version actuelle et livrable | `pyproject.toml`, `dist/`, `C:\Users\user\Desktop\livrable-agent-qa\` |
