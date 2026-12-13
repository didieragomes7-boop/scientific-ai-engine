# EXP 019 — Planification des charges scientifiques

Scientific AI Engine
Version de développement : 0.2.0
Date de validation : 13 décembre 2026

[English version](EXP_019_WORKLOAD_PLANNING.md)

## Objectif

Introduire l'estimation des charges scientifiques et
la planification préalable aux simulations quantiques.

## EXP 019-A — Planificateur

- Mode de planification accessible avec --plan.
- Evaluation de la faisabilité mémoire CPU/GPU.
- Sélection fondée sur les preuves en mode AUTO.
- Vérification statistique préalable.
- Aucune simulation quantique pendant la planification.
- Aucun enregistrement d'exécution pendant la planification.
- Huit nouveaux tests permanents.

Exemple :

    python main.py ghz --device AUTO \
        --qubits 20 --shots 4096 --plan

## EXP 019-B — Estimateur des charges

Le module indépendant WorkloadEstimator fournit :

- Dimension de l'espace d'états.
- Besoins théoriques en mémoire statevector.
- Nombre maximal de résultats de mesure distincts.
- Nombre logique de bits mesurés avant agrégation.
- Contraintes d'échantillonnage statistique.
- Suggestions de correction du nombre de tirs.
- Estimation des budgets mémoire CPU et GPU.
- Nombre maximal théorique de qubits selon le budget.
- Dix nouveaux tests permanents.

Pour une superposition uniforme, notre méthode
statistique actuelle impose :

    tirs_minimaux = 5 * 2**qubits

Avec la limite actuelle d'un million de tirs, ce
critère peut être satisfait jusqu'à 17 qubits.

## EXP 019-C — Validation opérationnelle

Deux nouveaux tests de cycle de vie vérifient :

- La réévaluation des ressources avant l'exécution.
- Le basculement AUTO après une perte simulée du GPU.

Résultats opérationnels réels :

| Charge | Tirs | Planification | Execution |
|---|---:|---|---|
| GHZ 20 AUTO | 4096 | Acceptée | GPU PASS |
| GHZ 20 CPU | 4096 | Acceptée | CPU PASS |
| Superposition 12 | 4096 | Refusée | Non exécutée |
| Superposition 12 | 20480 | Acceptée | CPU PASS |
| Superposition 20 | 1000000 | Refusée | Non exécutée |

L'exécution CPU explicite utilise une limite de six
threads.

La correction de la superposition à 12 qubits a été
appliquée explicitement par le script expérimental.

## Résultats consolidés

| Phase | Nouveaux tests | Total |
|---|---:|---:|
| Référence EXP 018 | - | 129 |
| EXP 019-A | 8 | 137 |
| EXP 019-B | 10 | 147 |
| EXP 019-C | 2 | 149 |

- Tests logiciels permanents : 149/149.
- Nouveaux tests permanents : 20.
- Plans opérationnels : 5.
- Plans acceptés : 3.
- Refus attendus : 2.
- Simulations quantiques réelles : 3.
- Validation scientifique : 3/3.
- Tirs simulés : 28 672.
- Ecritures dans l'historique pendant la planification : 0.
- Enregistrements temporaires d'exécution : 3.
- Vérification de l'empreinte système : PASS.
- Régressions logicielles détectées : 0.

## Reproductibilité

    python -m unittest discover -s tests -v

Validation opérationnelle :

    python -m benchmarks.exp_019_operational_validation

Le script refuse d'écraser un rapport expérimental
existant. Préserver le rapport archivé avant une
nouvelle exécution dans une copie de travail distincte.

## Preuves expérimentales

    results/exp_019_operational_validation.json

SHA-256 :

    e2a2c0d46054b09c05d19b85ed8ad870825078c3a5b86cbc3ff486a25211e1ac

## Limites

La planification ne réserve pas les ressources et
ne garantit ni l'exécution ni la validation scientifique.

Les estimations mémoire concernent le statevector seul
et excluent les allocations supplémentaires du simulateur.

Le moteur conserve ses limites de 20 qubits et
d'un million de tirs par exécution.

Les corrections sont proposées, mais ne sont pas
automatiquement appliquées par le moteur de production.

L'exécution directe reste possible sans planification.
Le contrôle statistique préalable n'est pas obligatoire
pour lancer une exécution directe.

La planification ne crée aucun enregistrement
d'exécution, mais peut initialiser les bases SQLite.

La validation opérationnelle couvre les charges
étudiées, et non toutes les charges scientifiques.

## Conclusion

L'EXP 019 établit une chaîne opérationnelle de
planification et d'exécution, préparant la future
orchestration des workflows scientifiques.

Le projet reste en développement vers la V1.0.
