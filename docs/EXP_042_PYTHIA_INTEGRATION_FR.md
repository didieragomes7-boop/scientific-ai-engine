# EXP 042 — Intégration de PYTHIA 8

## Objectif

Intégrer PYTHIA 8.318 au Scientific AI Engine
au moyen d'un adaptateur scientifique isolé.

## Architecture

- Activation explicite du module de physique des particules.
- Tâche enregistrée : pythia_pp_collision.
- Entrées et sorties JSON contrôlées.
- Exécution isolée dans l'environnement HEP.
- Contrôle de conservation de l'énergie, de l'impulsion
  et de la charge électrique.
- Archivage scientifique dans SQLite.

## Qualification opérationnelle

| Indicateur | Résultat |
|---|---:|
| Tests permanents réussis | 714 |
| Nouveaux tests permanents | 22 |
| Exécutions de qualification | 4 |
| Événements générés | 1300 |
| Maximum qualifié par exécution | 1000 |
| Archives SQLite vérifiées | 4 |
| Temps pour 1000 événements | 3,171129 s |

Les multiplicités de référence et les résumés
d'événements à graine identique ont été reproduits.
La variation avec une autre graine a été vérifiée.

## Périmètre qualifié et limitations

Collisions proton-proton non diffractives à 7 TeV,
avec 1 à 1000 événements par exécution.

La validation porte sur les bilans des états finaux,
sans vérification indépendante de chaque particule
ni validation expérimentale du modèle physique.

Le pilotage par le LLM, les tests de dépassement du
délai d'exécution et la comparaison aux données du CERN
restent à qualifier.

Le catalogue V1.0.0 par défaut reste inchangé.
Le catalogue étendu contient six modules et seize tâches.

## Preuves

[Rapport de qualification](../results/exp_042_pythia_qualification.json)

Prochaine expérience : EXP 043 — Intégration de MadGraph5.
