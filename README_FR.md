# Scientific AI Engine

**Version 0.2.0 — Infrastructure experimentale de calcul scientifique**

Auteur : Didier Alves Gomes

[English version](README.md)

## Presentation

Scientific AI Engine est une infrastructure experimentale
concue pour planifier, executer, valider, mesurer et
enregistrer des experiences computationnelles.

Son objectif a long terme est de reunir les instruments
scientifiques, le raisonnement mathematique, la gestion
des ressources et l'intelligence artificielle dans une
architecture unifiee.

La version actuelle est un moteur scientifique deterministe.
Elle ne dispose pas encore d'un modele de langage integre
ni d'une autonomie scientifique.

## Capacites actuelles

- Simulation quantique CPU et GPU NVIDIA.
- Selection automatique CPU/GPU.
- Evaluation des ressources materielles et memoire.
- Configuration explicite des threads CPU.
- Simulation en simple et double precision.
- Estimation des charges scientifiques.
- Planification sans execution.
- Verification statistique prealable.
- Validation des resultats scientifiques.
- Historique SQLite des experiences.
- Memoire de performance fondee sur les preuves.
- Empreintes materielles et logicielles.
- Extension controlee des capacites de calcul.
- Benchmarks experimentaux reproductibles.

## Architecture

| Composant | Fonction |
|---|---|
| Scientific Engine | Coordination des taches |
| Workload Estimator | Estimation mathematique des charges |
| Execution Planner | Evaluation de la faisabilite |
| Resource Manager | Evaluation des ressources |
| Decision Engine | Selection CPU/GPU |
| Scaling Policy | Extension controlee des capacites |
| Quantum Engine | Simulation Qiskit Aer |
| Scientific Validator | Validation mathematique et statistique |
| Scientific Memory | Persistance des experiences |
| Performance Memory | Connaissances experimentales |
| Evidence Validator | Verification des preuves |
| Compatibility Guard | Verification de la compatibilite |
| Admissibility Guard | Qualification des recommandations |

## Installation

Environnement de reference :

- Python 3.12.3.
- Linux / Ubuntu sous WSL2.
- Intel Core i5-11400F.
- NVIDIA GeForce RTX 3060 Ti, 8 Gio.

### Environnement CPU

    python3.12 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    python -m pip check

### Environnement GPU

Utiliser un environnement Python distinct.

Un pilote NVIDIA et une configuration CUDA compatibles
sont necessaires.

Installer les dependances communes sans la distribution
Qiskit Aer CPU, puis les dependances GPU.

    python3.12 -m venv .venv-gpu
    source .venv-gpu/bin/activate

    (
        set -e
        shared=$(mktemp)
        trap 'rm -f "$shared"' EXIT
        grep -v '^qiskit-aer==' requirements.txt > "$shared"
        python -m pip install -r "$shared" -r requirements-gpu.txt
    )

    python -m pip check

Verifier les peripheriques disponibles :

    python -c 'from qiskit_aer import AerSimulator; print(AerSimulator().available_devices())'

Les distributions Aer CPU et GPU ne doivent pas etre
installees ensemble dans le meme environnement.

Une installation neuve sur d'autres systemes n'a pas
encore ete qualifiee.

## Reconstruction de la memoire de performance

    python -m memory.profile_importer

Les fichiers experimentaux permettent de reconstruire
trois profils et 28 entrees de performance.

Les connaissances historiques sont conservees pour
la tracabilite. Seules les preuves compatibles et
admissibles peuvent orienter les recommandations.

## Utilisation

Evaluation materielle :

    python main.py resource_scan

Simulation Bell :

    python main.py bell_state --device CPU

Rotation quantique :

    python main.py rotation --theta 60 --shots 4096

Execution adaptative :

    python main.py ghz --device AUTO --qubits 20 --shots 4096

Limite explicite des threads CPU :

    python main.py ghz --device CPU --qubits 20 --shots 4096 --cpu-threads 6

Planification scientifique :

    python main.py superposition --qubits 12 --shots 20480 --plan

Planification GHZ etendue :

    python main.py ghz --device AUTO --qubits 26 --shots 4096 --plan

Execution GHZ etendue :

    python main.py ghz --device AUTO --qubits 26 --shots 4096

Historique des experiences :

    python main.py history

## Limites de calcul

La limite de base est de 20 qubits.

Les configurations etendues autorisees sont :

- Circuits GHZ.
- 22, 24 ou 26 qubits.
- Double precision.
- 4096 tirs.
- Configuration CPU native.
- Budgets memoire conservateurs verifies.

La politique memoire etendue exige :

    octets_requis = 3 * octets_statevector + 512 * 1024**2

La reserve memoire de 20 pour cent est conservee.

Le GPU necessite aussi suffisamment de RAM hote.

Cette extension ne constitue pas une capacite generale
de simulation de tous les circuits de 26 qubits.

## Validation scientifique

Experiences prises en charge :

- Etat de Bell.
- Superposition uniforme.
- Etat GHZ.
- Rotation Ry sur un qubit.

La validation statistique actuelle des superpositions
exige cinq observations attendues par resultat :

    tirs_minimaux = 5 * 2**qubits

Avec un million de tirs maximum, ce critere peut etre
satisfait jusqu'a 17 qubits.

Les corrections de parametres sont proposees mais
ne sont pas appliquees automatiquement.

## Validation de la version

| Indicateur | Resultat |
|---|---:|
| Tests logiciels permanents | 162/162 |
| Capacite GHZ maximale validee | 26 qubits |
| Peripheriques testes | CPU et GPU |
| Profils de performance reconstruits | 3 |
| Entrees de performance reconstruites | 28 |
| Simulations validees EXP 020 | 15/15 |
| Tirs simules valides EXP 020 | 61440 |
| Verifications des empreintes des rapports | 6/6 |

La version candidate a ete testee depuis une archive
Git propre, avec reconstruction des bases SQLite.

L'environnement Python valide existant a ete reutilise.

## Tests automatises

    python -m unittest discover -s tests -v

## Documentation experimentale

Les documentations et les preuves experimentales
sont disponibles dans les dossiers docs et results.

Experiences recentes :

- EXP 017 : Fiabilite scientifique.
- EXP 018 : Controle des ressources CPU.
- EXP 019 : Planification scientifique.
- EXP 020 : Extension controlee des capacites.

## Limites

- Logiciel de recherche experimental.
- Aucun modele de langage integre.
- Aucune decouverte scientifique autonome.
- Aucun ordinateur quantique physique valide.
- Performances dependantes du materiel.
- Estimations memoire sans garantie d'allocation.
- Planification sans reservation des ressources.
- Graines fixes ne produisant pas des echantillons independants.
- Correlations en base Z ne certifiant pas l'etat complet.
- Aucun avantage quantique revendique.
- Aucune qualification multiplateforme independante.

## Feuille de route

| Version | Objectif |
|---|---|
| V0.1.0 | Fondations du calcul scientifique |
| V0.2.0 | Ressources, optimisation et planification |
| V0.3.0 | Architecture modulaire multidisciplinaire |
| V0.4.0 | Recherche de connaissances scientifiques |
| V0.5.0 | Integration d'un modele de langage local |
| V1.0 | Prototype scientifique stable et semi-autonome |

La feuille de route reste guidee par les preuves
experimentales et les besoins scientifiques et industriels.

## Methodologie de developpement

Developpement par collaboration humaine-IA avec ChatGPT,
execution locale, verification experimentale, validation
scientifique et developpement logiciel iteratif.
