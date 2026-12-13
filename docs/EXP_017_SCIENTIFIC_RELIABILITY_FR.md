# EXP 017 — Fiabilité scientifique

## Projet

Scientific AI Engine
Version de développement : 0.2.0
Date de validation : 13 décembre 2026

[English version](EXP_017_SCIENTIFIC_RELIABILITY.md)

## Objectif

Renforcer la fiabilité de la chaîne de traitement des
connaissances expérimentales par des tests logiciels
permanents et spécifiques.

## EXP 017-A — Importation des profils

12 tests spécifiques :

- Importation des profils vérifiés et historiques.
- Importations idempotentes.
- Vérification de la provenance des benchmarks.
- Vérification des empreintes système.
- Refus des versions de profils incompatibles.
- Cohérence des configurations.
- Refus des types de qubits invalides.
- Recherche exacte des connaissances.
- Annulation des transactions après insertion partielle.

Le test transactionnel confirme qu'une erreur SQLite
provoquée pendant une insertion ne laisse aucune
connaissance partiellement importée.

## EXP 017-B — Contrôle des connaissances

15 tests spécifiques :

- CompatibilityGuard : 4 tests.
- AdmissibilityGuard : 11 tests.

Conditions validées :

- Compatibilité exacte des empreintes système.
- Empreintes manquantes ou incompatibles.
- Seuils de performance CPU et GPU.
- Coefficient de variation maximal.
- Types numériques invalides, NaN et infinis.
- Plages statistiques invalides.
- Profils historiques ou inadmissibles.
- Preuves expérimentales absentes ou modifiées.
- Recommandations de périphériques incohérentes.

## EXP 017-C — Validation des preuves

15 tests spécifiques couvrant les 12 contrôles :

1. Empreinte du benchmark.
2. Empreinte système.
3. Configuration.
4. Nombre de mesures.
5. Statistiques CPU de la source.
6. Statistiques CPU du profil.
7. Statistiques GPU de la source.
8. Statistiques GPU du profil.
9. Accélération médiane.
10. Accélération appariée.
11. Victoires appariées CPU/GPU.
12. Nombre de threads CPU.

Les scénarios complémentaires couvrent les preuves
ambiguës, les mesures temporelles invalides, les
fichiers illisibles et les calculs statistiques
indépendants.

## Résultats

| Phase | Nouveaux tests | Total |
|---|---:|---:|
| Référence EXP 016 | - | 81 |
| EXP 017-A | 12 | 93 |
| EXP 017-B | 15 | 108 |
| EXP 017-C | 15 | 123 |

- Nouveaux tests permanents : 42.
- Suite de non-régression : 123/123.
- Dernière durée observée : 1,715 seconde.
- Régressions détectées : 0.
- Compilation Python : PASS.
- Modifications du moteur pendant A-C : 0.

## Reproductibilité

Depuis la racine du dépôt, activer un environnement
Python compatible, puis exécuter :

    python -m unittest discover -s tests -v

Fichiers de tests spécifiques :

    tests/test_profile_importer.py
    tests/test_knowledge_guards.py
    tests/test_evidence_validator.py

Les tests utilisent des bases temporaires et des
copies des benchmarks expérimentaux.

## Limites

La réussite des tests démontre les comportements
étudiés, et non une validation exhaustive ou formelle.

Le validateur compare les empreintes système déclarées,
mais ne recalcule pas indépendamment chaque empreinte
à partir de sa configuration.

La vérification SHA-256 ne constitue pas une
authentification cryptographique de l'origine
des données expérimentales.

Le validateur reste lié au format de benchmark pris
en charge.

Les exécutions concurrentes, les installations
indépendantes et les charges scientifiques plus
diversifiées nécessitent des validations supplémentaires.

## Conclusion

L'EXP 017 renforce la fiabilité de la chaîne de traitement
des connaissances expérimentales sans modifier le moteur
de production.

Le projet reste en développement vers sa version 1.0.
