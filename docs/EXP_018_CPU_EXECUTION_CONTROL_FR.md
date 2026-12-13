# EXP 018 — Contrôle des ressources CPU

Scientific AI Engine
Version de développement : 0.2.0
Date de validation : 13 décembre 2026

[English version](EXP_018_CPU_EXECUTION_CONTROL.md)

## Objectif

Permettre la configuration explicite des ressources CPU
et déterminer si les profils historiques apportent un
gain mesurable dans le moteur scientifique opérationnel.

## EXP 018-A — Implémentation

- Limite configurable du nombre de threads CPU.
- Vérification de la capacité CPU disponible.
- Isolation des configurations dans le cache.
- Intégration dans ScientificEngine.
- Paramètre terminal : --cpu-threads.
- Six nouveaux tests logiciels permanents.

Exemple :

    python main.py ghz --device CPU --qubits 20 \
        --shots 4096 --cpu-threads 6

L'exécution a satisfait la validation scientifique avec
4096 tirs et une corrélation GHZ parfaite en base Z.

Le nombre de threads représente une limite maximale,
et non une garantie d'utilisation simultanée.

## EXP 018-B — Benchmark 006

Circuits GHZ, double précision, 4096 tirs.

| Qubits | Threads | Natif ms | Configure ms | Acceleration |
|---:|---:|---:|---:|---:|
| 12 | 4 | 77.209 | 69.910 | 1.1044 |
| 15 | 4 | 72.489 | 68.419 | 1.0595 |
| 18 | 6 | 75.535 | 77.090 | 0.9798 |
| 20 | 6 | 101.014 | 105.427 | 0.9581 |

- Exécutions totales : 264.
- Exécutions chronométrées : 240.
- Tirs simulés : 1 081 344.
- Validation scientifique : PASS.
- Vérification de l'empreinte système : PASS.
- Configurations candidates : 1/4.

Les quatre configurations explicites ont présenté
une variabilité temporelle plus faible durant ce benchmark.

## EXP 018-C — Benchmark 007

Confirmation de la configuration GHZ 12 qubits dans
deux processus Python distincts.

| Indicateur | Session 43 | Session 44 |
|---|---:|---:|
| Accélération globale | 1.1124 | 1.0968 |
| Accélération globale appariée | 1.0801 | 1.0690 |
| Accélération interne | 0.9887 | 0.9953 |
| Accélération interne appariée | 1.0025 | 0.9836 |
| Victoires globales | 25/30 | 26/30 |
| Victoires internes | 15/30 | 12/30 |

- Exécutions totales : 132.
- Exécutions chronométrées : 120.
- Tirs simulés : 540 672.
- Sessions qualifiées : 0/2.

Décision : ABSTAIN_KEEP_CPU_DEFAULT.

## Résultats consolidés

- Tests logiciels permanents : 129/129.
- Nouveaux tests permanents : 6.
- Exécutions des benchmarks : 396.
- Exécutions chronométrées : 360.
- Tirs simulés totaux : 1 622 016.
- Tirs simulés chronométrés : 1 474 560.
- Régressions logicielles détectées : 0.

## Décision architecturale

Le contrôle explicite des threads CPU reste disponible.

L'optimisation automatique des threads CPU n'est pas
activée, les gains mesurés ne satisfaisant pas les
critères des deux sessions de confirmation.

La sélection adaptative CPU/GPU existante est préservée.

## Limites

Le mode configuré modifie plusieurs paramètres de
parallélisation Aer, pas uniquement le nombre de threads.

Le temps global inclut les écritures SQLite temporaires.
Le gain observé ne peut pas être attribué exclusivement
aux calculs CPU.

Les mesures concernent une seule machine sur une
période expérimentale limitée.

La graine fixe du simulateur permet les comparaisons
temporelles, mais pas des expériences quantiques
statistiquement indépendantes.

La corrélation en base Z ne constitue pas une
certification complète de l'état quantique.

## Preuves expérimentales

- results/benchmark_006.json
- results/benchmark_007.json

## Conclusion

L'EXP 018 ajoute le contrôle opérationnel du CPU
tout en préservant une politique d'abstention fondée
sur les preuves expérimentales.

Le projet reste en développement vers la V1.0.
