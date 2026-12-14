# EXP 043 — Intégration de MadGraph5

## Objectif

Intégrer MadGraph5_aMC@NLO 3.8.1 au Scientific AI Engine
avec exécution isolée et validation des événements LHE.

## Architecture

- Module commun de physique des particules.
- Instruments PYTHIA et MadGraph.
- Tâche enregistrée : madgraph_ee_collision.
- Diffusion électron-positron au premier ordre.
- État final dimuon à 100 GeV dans le centre de masse.
- Exécution contrôlée par sous-processus.
- Lecture LHE, identification des particules et conservation.
- Archivage scientifique dans SQLite.

## Qualification opérationnelle

| Indicateur | Résultat |
|---|---:|
| Tests permanents réussis | 729 |
| Nouveaux tests permanents | 15 |
| Événements MadGraph générés | 300 |
| Événements PYTHIA de régression | 10 |
| Archives SQLite vérifiées | 4 |
| Section efficace de référence | 51,2417 pb |
| Incertitude numérique de référence | 0,1913412 pb |
| Section efficace avec graine alternative | 51,3983 pb |

Les résumés historiques et les résultats à graine identique
ont été reproduits. La variation avec une autre graine
a été vérifiée.

## Périmètre et limitations

La configuration qualifiée génère 100 événements par
exécution à 100 GeV, au premier ordre du Modèle standard,
avec les paramètres de sélection MadGraph retenus.

Les fichiers LHE complets restent dans le laboratoire local.
Le rapport contient leurs empreintes et des données extraites.

Le transfert MadGraph vers PYTHIA, les tests de dépassement
de délai, la comparaison expérimentale et le pilotage
par le LLM restent à qualifier.

Le catalogue V1.0.0 par défaut reste inchangé.
L'activation combinée fournit six modules et dix-sept tâches.

## Preuves

[Rapport de qualification](../results/exp_043_madgraph_qualification.json)

Prochaine expérience : EXP 044 — Intégration de Geant4.
