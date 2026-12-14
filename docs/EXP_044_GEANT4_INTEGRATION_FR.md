# EXP 044 — Intégration de Geant4

## Objectif

Intégrer Geant4 11.4.3 au Scientific AI Engine
pour le transport de particules et la simulation de détecteurs.

## Architecture

- Application native C++.
- Adaptateur d'exécution Python.
- Compilation CMake dans un environnement Geant4 isolé.
- Liste physique FTFP_BERT.
- Muons négatifs de 1 GeV d'énergie cinétique.
- Couche de silicium de 1 mm d'épaisseur.
- Mesure des dépôts énergétiques et comptage des pas.
- Relecture CSV et vérification d'intégrité SHA256.
- Archivage scientifique dans SQLite.
- Tâche enregistrée : geant4_silicon_detector.

## Qualification opérationnelle

| Indicateur | Résultat |
|---|---:|
| Tests permanents réussis | 746 |
| Nouveaux tests permanents | 17 |
| Événements Geant4 générés | 1300 |
| Maximum qualifié par exécution | 1000 |
| Événements PYTHIA de régression | 10 |
| Événements MadGraph de régression | 100 |
| Archives SQLite vérifiées | 6 |
| Dépôt moyen pour 100 événements | 0,346165762 MeV |
| Dépôt moyen pour 1000 événements | 0,358965800 MeV |
| Temps pour 1000 événements | 16,843916 s |

Les données CSV historiques et les résultats à graine
identique ont été reproduits exactement.
La reproduction des premiers événements et la variation
avec une autre graine ont été vérifiées.

## Périmètre et limitations

La configuration qualifiée utilise une géométrie
fixe en silicium et une source monoénergétique de muons.

L'application native est recompilée à chaque exécution.
Les temps mesurés incluent compilation et initialisation.

Les fichiers CSV complets restent dans le laboratoire local.

La calibration expérimentale, la réponse électronique,
le transfert d'événements entre instruments, les tests
de dépassement de délai et le pilotage par le LLM
restent à qualifier.

Le catalogue V1.0.0 par défaut reste inchangé.
L'activation HEP explicite fournit six modules et dix-huit tâches.

## Preuves

[Rapport de qualification](../results/exp_044_geant4_qualification.json)

Prochaine expérience : EXP 045 — Intégration de ROOT.
