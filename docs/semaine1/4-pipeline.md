# Livrable 4 — Pipeline des tâches prévues

**Consolidateur** : Adam Chouikh
**Relecteur** : Enseignant — validation demandée
**Fichier** : `docs/semaine1/4-pipeline.md`

Le pipeline reprend les tâches réellement exécutées. Le projet a été réalisé en avance, du
2026-11-04 au 2026-11-11 ; les dates sont celles de l’historique Git.

## 4.1 Liste des tâches

| ID | Tâche | Fonctionnalité | Responsable | Dépend de | Semaine | Terminée quand ? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| T1 | Créer le dépôt, l’environnement Python et installer Playwright | Transverse | Adam | — | 1 | `check_setup.py` passe et Chromium démarre |
| T2 | Télécharger et vérifier le dataset Allociné | F1, F3 | Adam | T1 | 1 | HTTP 200, taille et SHA256 conformes, échantillon de 500 avis disponible |
| T3 | Définir les schémas de cible et de scénario | F1 | Adam | T1 | 1 | Un scénario invalide est refusé, un scénario valide est accepté |
| T4 | Implémenter le runner API/UI avec Playwright et HTTP | F1 | Adam | T3 | 2 | S1 à S6 s’exécutent et renvoient un verdict |
| T5 | Implémenter les contrôles et la classification des anomalies | F2 | Adam | T4 | 2 | Statut, JSON, texte, score et durée produisent les anomalies attendues |
| T6 | Produire les rapports JSON/Markdown/HTML et les captures | F3 | Adam | T5 | 2 | Un run écrit trois formats, les captures et les durées |
| T7 | Exposer l’API FastAPI et l’interface Streamlit | F1, F3 | Adam | T4 | 3 | Un run peut être lancé et suivi depuis l’interface et l’API |
| T8 | Ajouter les tests, la CI, la couverture et le paquet installable | Transverse | Adam | T6, T7 | 3 | `pytest`, `ruff`, `mypy` et la couverture 90 % passent |
| T9 | Mesurer les 17 défauts et 5 contrôles, documenter et livrer | F2, F3 | Adam | T8 | 4 | Trois runs donnent 17/17, 0/5, et les rapports sont archivés |

## 4.2 Jalons hebdomadaires

| Semaine | Jalon démontrable | Tâches qui y mènent |
| :--- | :--- | :--- |
| 1 | Dépôt, dataset vérifié et premier prototype de scénario | T1, T2, T3 |
| 2 | Runner API/UI, anomalies et rapports | T4, T5, T6 |
| 3 | MVP complet, interface, tests et CI au vert | T7, T8 |
| 4 | Résultats mesurés, documentation et livraison | T9 |

## 4.3 Vue chronologique

```mermaid
gantt
    dateFormat YYYY-MM-DD
    title Pipeline réel du projet
    section Semaine 1
    T1 Dépôt et environnement      :t1, 2026-11-04, 1d
    T2 Dataset Allociné             :t2, 2026-11-05, 1d
    T3 Schémas et scénarios         :t3, 2026-11-06, 2d
    section Semaine 2
    T4 Runner API/UI                :t4, 2026-11-08, 2d
    T5 Contrôles et anomalies       :t5, 2026-11-09, 1d
    T6 Rapports et captures         :t6, 2026-11-09, 1d
    section Semaine 3
    T7 API et interface             :t7, 2026-11-10, 1d
    T8 Tests, CI et paquet          :t8, 2026-11-10, 2d
    section Semaine 4
    T9 Évaluation et documentation  :t9, 2026-11-11, 1d
```

## 4.4 Chemin critique et charge

- **Chemin critique** : T1 → T2 → T3 → T4 → T5 → T6 → T8 → T9. T7 peut être traité en
  parallèle de T5/T6 mais dépend de T4.
- **Charge** : 11 jours de tâches pour un seul responsable. L’écart de charge entre membres
  n’est pas applicable au travail individuel.
- **Risque principal** : la dépendance aux sites publics et à la charge de la machine. Les
  résultats sont datés et les échecs d’infrastructure sont signalés, jamais remplacés par une
  réponse simulée.

## Critères d’acceptation

- [x] Aucune tâche ne dépasse 2 jours.
- [x] Chaque fonctionnalité du MVP a au moins une tâche et un critère de fin vérifiable.
- [x] Le MVP est complet avant la fin de la semaine 3.
- [x] Chaque tâche a un responsable unique ; le travail est individuel.
- [x] Les tâches existent comme issues GitHub dans le dépôt public.
