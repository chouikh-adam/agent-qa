# TP4 : tests approfondis, couverture et seuil de lenteur relatif
> Document rédigé avec l'aide d'un assistant IA (OpenCode) et relu par Adam Chouikh.


**Projet** : n°13, module « Développement et déploiement d'applications intelligentes ».
**Auteur** : Adam Chouikh.
**Statut du document** : version remise pour évaluation.
**Date des mesures** : 2026-11-06.


## Objectif

Le TP4 vérifie trois points :

1. les cas limites du runner et la validation des scénarios ;
2. la couverture des paquets `agent/` et `api/` ;
3. l'effet d'un seuil de lenteur relatif à une référence saine, comparé au seuil absolu.

L'application cible, ses scénarios et ses seuils n'ont pas été modifiés pour améliorer les
résultats. Les deux séries utilisent les six scénarios réels `S1` à `S6` du dépôt.

## Tests de limites et d'intégration

Commande exécutée :

```powershell
.venv\Scripts\python -m pytest tests\test_limites.py tests\test_integration.py -q
```

Sortie réelle :

```text
19 passed, 1 warning in 24.06s
```

Les tests couvrent notamment :

- une cible API injoignable, un JSON mal formé, un HTTP 500 et un timeout UI ;
- la validation Hypothesis des identifiants, noms, durées et listes d'étapes ;
- le calcul du seuil absolu, du seuil relatif, du facteur et du repli sans référence ;
- l'application effective du seuil relatif par `executer_scenario` ;
- le parcours complet API → runner → rapport JSON avec un serveur local de test.

## Couverture

Commande exécutée :

```powershell
.venv\Scripts\python -m pytest --cov=agent --cov=api --cov-report=term-missing -q
```

Sortie réelle :

```text
Name                   Stmts   Miss  Cover   Missing
----------------------------------------------------
agent\__init__.py          1      0   100%
agent\app_locale.py      112      3    97%   94, 154, 194
agent\browser.py          46      8    83%   20-22, 30-34
agent\calibration.py      37      8    78%   19, 28, 39, 42-46
agent\checks.py           65      2    97%   63, 88
agent\cibles.py          331      2    99%   449-450
agent\config.py           38      5    87%   31, 37-38, 44-45
agent\latence.py          18      0   100%
agent\report.py           62      7    89%   53, 55, 103-104, 106, 118, 167
agent\runner.py          161     50    69%   56, 64-67, 73, 77, 137-144, 177-235
agent\scenarios.py        80      0   100%
api\main.py               77      2    97%   131-132
api\schemas.py            25      0   100%
----------------------------------------------------
TOTAL                   1053     87    92%

108 passed, 2 skipped, 1 warning in 76.23s (0:01:16)
```

La couverture totale est de `92 %` (valeur historique au TP4), au-dessus du seuil demandé de
`90 %`. La valeur actuelle est de `91,07 %`. Les deux tests réseau restent ignorés sans
`TP2_RESEAU=1`.

## Seuil relatif

Le seuil est calculé dans `agent/latence.py` :

- mode absolu : `API_LATENCY_THRESHOLD_MS = 2000` et `UI_LATENCY_THRESHOLD_MS = 6000` ;
- mode relatif : `seuil = référence saine × facteur`, avec un facteur de `3.0` ;
- si la référence est absente ou nulle, le seuil absolu est conservé ;
- `max_duration_ms` du scénario reste une borne supérieure : le seuil effectif est le
  minimum entre le seuil calculé et cette borne.

La référence est le **maximum de cinq mesures** sur l'application saine. Ce choix évite de
sous-estimer la latence normale à cause d'une mesure isolée trop rapide. Le facteur n'a pas
été modifié après les mesures.

Calibration réelle :

| Série | Référence API | Référence UI | Facteur | Seuil API | Seuil UI |
|---|---:|---:|---:|---:|---:|
| Absolu | 13 ms | 9 039 ms | 3,0 | 2 000 ms | 6 000 ms |
| Relatif | 11 ms | 9 554 ms | 3,0 | 33 ms | 20 000 ms |

En mode relatif, le calcul UI donne `9 554 × 3 = 28 662 ms`, ramené à `20 000 ms` par
`max_duration_ms`. Le seuil API relatif est `11 × 3 = 33 ms`.

## Évaluation réelle 3 + 3

Commande exécutée :

```powershell
.venv\Scripts\python scripts\evaluer_tp4.py
```

Chaque série démarre une instance neuve de `sentiment-app`, calibre la référence, puis
exécute trois runs complets des six scénarios. Les fichiers bruts sont
`reports/tp4_absolu_run_1.json` à `reports/tp4_absolu_run_3.json`,
`reports/tp4_relatif_run_1.json` à `reports/tp4_relatif_run_3.json` et
`reports/tp4_evaluation.json`.

### Série au seuil absolu

| Scénario | Run 1 | Run 2 | Run 3 | Verdicts |
|---|---:|---:|---:|---|
| S1 | 4 ms | 9 ms | 2 ms | conforme, conforme, conforme |
| S2 | 7 400 ms | 8 355 ms | 8 717 ms | lenteur, lenteur, lenteur |
| S3 | 7 186 ms | 9 013 ms | 7 855 ms | lenteur, lenteur, lenteur |
| S4 | 9 207 ms | 7 821 ms | 7 972 ms | lenteur, lenteur, lenteur |
| S5 | 9 122 ms | 7 773 ms | 7 759 ms | lenteur, lenteur, lenteur |
| S6 | 10 015 ms | 7 392 ms | 8 300 ms | lenteur, lenteur, lenteur |

Résumé : `1/6` scénario conforme par run, soit `5` faux positifs sur `6` scénarios sains à
chaque run. Les durées totales sont `42 934`, `40 363` et `40 605 ms`. Le seuil UI absolu de
`6 000 ms` est trop bas pour le rendu réel de Streamlit sur cette machine.

### Série au seuil relatif

| Scénario | Run 1 | Run 2 | Run 3 | Verdicts |
|---|---:|---:|---:|---|
| S1 | 2 ms | 5 ms | 3 ms | conforme, conforme, conforme |
| S2 | 8 223 ms | 7 246 ms | 7 406 ms | conforme, conforme, conforme |
| S3 | 8 188 ms | 7 708 ms | 7 520 ms | conforme, conforme, conforme |
| S4 | 7 798 ms | 7 159 ms | 7 398 ms | conforme, conforme, conforme |
| S5 | 7 532 ms | 7 711 ms | 7 858 ms | conforme, conforme, conforme |
| S6 | 7 227 ms | 7 355 ms | 7 320 ms | conforme, conforme, conforme |

Résumé : `6/6` scénarios conformes sur les trois runs, soit `0` faux positif. Les durées
totales sont `38 970`, `37 184` et `37 505 ms`. Le seuil relatif UI effectif est
`20 000 ms`, sous la borne des scénarios.

## Interprétation

Le seuil absolu produit `15/18` faux positifs sur les scénarios sains
(`5` par run × `3` runs). Le seuil relatif produit `0/18` faux positif. La différence vient
de la référence mesurée sur la même application et dans les mêmes conditions, pas d'une
modification du comportement de l'application ni d'un relèvement arbitraire du seuil.

Le seuil relatif ne doit pas masquer une vraie régression : si l'application saine devient
elle-même lente, la référence augmente et le seuil aussi. Cette limite est explicite.

## Limites

- L'évaluation porte sur les six scénarios locaux `S1` à `S6` ; les 17 défauts externes sont
  couverts par le TP2 et ne sont pas rejoués ici.
- Trois runs par série donnent une indication, pas une mesure statistique robuste.
- Les durées UI varient fortement selon la charge de la machine et le premier rendu
  Streamlit. Les deux séries ont été relancées sur une instance neuve pour limiter ce biais.
- La référence est le maximum de cinq mesures ; elle peut être plus élevée qu'une médiane.
  Le facteur `3.0` et la borne `max_duration_ms` encadrent le résultat.
- Aucun seuil n'a été choisi après lecture des résultats pour forcer la conformité.
- La couverture totale était de `92 %` au TP4 (valeur historique), contre `91,07 %` actuellement ;
  `agent/runner.py` reste à `69 %`, principalement sur les branches UI non exécutées par les tests
  unitaires.
