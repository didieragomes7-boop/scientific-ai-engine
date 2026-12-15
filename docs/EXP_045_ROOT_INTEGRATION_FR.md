# EXP 045 — Intégration de ROOT

## Objectif

Intégrer ROOT 6.40.04 au Scientific AI Engine
pour l'analyse des données de détecteurs et leur persistance.

## Architecture

- Environnement PyROOT isolé.
- Tâche enregistrée : root_detector_analysis.
- Entrées CSV Geant4 validées par SHA256.
- Histogrammes TH1D des dépôts énergétiques.
- Stockage événementiel TTree.
- Production et relecture native des fichiers TFile.
- Validation statistique indépendante en Python.
- Vérification indépendante des classes d'histogrammes.
- Archivage scientifique dans SQLite.

## Qualification opérationnelle

| Indicateur | Résultat |
|---|---:|
| Tests permanents réussis | 761 |
| Nouveaux tests permanents | 15 |
| Exécutions ROOT | 4 |
| Instances d'événements analysées | 2200 |
| Fichiers ROOT vérifiés | 4 |
| Maximum qualifié par analyse | 1000 |
| Nouveaux événements Geant4 | 100 |
| Événements PYTHIA de régression | 10 |
| Événements MadGraph de régression | 100 |
| Archives SQLite vérifiées | 7 |
| Exécution Geant4 directe | 18,298262 s |
| Exécution ROOT directe | 1,241600 s |

Les histogrammes historiques et les analyses répétées
ont été reproduits. Les quatre instruments HEP ont
réussi leur qualification opérationnelle.

## Interopérabilité scientifique

Le programme de qualification exécute Geant4 puis
transmet les données validées à ROOT via Scientific AI Engine.

Le transfert préserve le nombre d'événements et
l'empreinte SHA256 de la source.
Les deux résultats scientifiques sont archivés séparément.

## Périmètre et limitations

L'adaptateur ROOT qualifié accepte les données CSV locales
de détecteur contenant entre 100 et 1000 événements.

Les analyses répétées ne représentent pas de nouveaux
événements physiques générés.

Les fichiers ROOT et CSV complets restent dans le laboratoire.
La relecture native ROOT est effectuée par le worker.

Les cas limites aux frontières des histogrammes,
les tests de dépassement de délai, la comparaison
expérimentale, la chaîne HEP complète et le pilotage
par le LLM restent à qualifier.

Le catalogue V1.0.0 par défaut reste inchangé.
L'activation explicite fournit six modules et dix-neuf tâches.

## Preuves

[Rapport de qualification](../results/exp_045_root_qualification.json)

Prochaine expérience : EXP 046 — CERN Open Data.
