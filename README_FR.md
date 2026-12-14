# Scientific AI Engine

**Version 0.5.0 — Intégration de l'intelligence locale**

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

La version actuelle associe un moteur scientifique déterministe
à un modèle de langage local qualifié, un RAG scientifique
et un pilotage des instruments sous autorisation explicite.
Elle ne fournit pas une autonomie scientifique sans restriction.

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

## Capacités scientifiques modulaires

La V0.3.0 introduit cinq modules enregistrés,
15 tâches enregistrées et neuf tâches orchestrables.

| Module | Tâches enregistrées |
|---|---:|
| Calcul quantique | 4 |
| Calcul mathématique | 7 |
| Analyse de données scientifiques | 2 |
| Infrastructure de calcul | 1 |
| Mémoire scientifique | 1 |

Instruments scientifiques intégrés :

- NumPy : calcul matriciel et statistiques.
- SciPy : systèmes linéaires, intégration numérique et régression.
- SymPy : calcul symbolique polynomial exact.
- Qiskit Aer : simulation quantique CPU et GPU.

Les workflows permettent l'exécution ordonnée,
la transmission des résultats validés, l'arrêt sur erreur,
les empreintes déterministes et l'archivage SQLite.

## Architecture

| Composant | Fonction |
|---|---|
| Scientific Engine | Coordination des taches |
| Module Registry | Capacités scientifiques enregistrées |
| Module Runtime | Liaisons d'exécution scientifique |
| Workflow Compiler | Validation structurelle |
| Workflow Executor | Exécution et transmission des résultats |
| Workflow CLI | Interface JSON contrôlée |
| Mathematical Computing | Calcul numérique et symbolique |
| Data Analysis | Statistiques et régression |
| Workflow Memory | Rapports globaux et liens scientifiques |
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
| Knowledge Memory | Persistance documentaire scientifique |
| Knowledge Retriever | Recherche lexicale déterministe |
| Source Bundle | Contrat des collections |
| Knowledge Importer | Importations documentaires atomiques |
| Scientific Context | Association des tâches aux références |
| Contextual Scientific Engine | Calculs avec contexte documentaire |

## Architecture de l'intelligence locale

| Composant | Fonction |
|---|---|
| Inference Policy | Qualification des ressources du modèle |
| Local LLM Interface | Génération structurée et bornée |
| Scientific RAG | Recherche documentaire et références |
| Tool Proposal Contract | Propositions scientifiques immuables |
| Controlled Scientific Tools | Autorisation explicite à usage unique |

Runtime de référence : Ollama 0.17.7.

Modèle : qwen3:4b-instruct-2507-q4_K_M.

Six tâches scientifiques peuvent être proposées par le LLM.
L'interface computationnelle directe est conservée.

Consulter la [documentation V0.5.0](docs/RELEASE_V0.5.0_FR.md).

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

## Interface des tâches modulaires

Consulter les capacités enregistrées :

    python main.py --list-modules

Produit matriciel :

    python main.py matrix_multiply --inputs '{"a":[[1,2]],"b":[[3],[4]]}'

Système linéaire :

    python main.py linear_solve --inputs '{"a":[[2,1],[1,3]],"b":[4,7]}'

Intégration polynomiale exacte :

    python main.py symbolic_integrate --inputs '{"coefficients":[0,0,1]}'

Statistiques descriptives :

    python main.py descriptive_statistics --inputs '{"values":[98,100,102]}'

Régression linéaire :

    python main.py linear_regression --inputs '{"x":[0,1,2,3,4],"y":[1,3,4,7,10]}'

## Workflows scientifiques

Compiler sans déclencher de calcul :

    python main.py --workflow examples/workflows/scientific_dataflow.json --plan

Exécuter et archiver un workflow :

    python main.py --workflow examples/workflows/scientific_dataflow.json

Un workflow comprend entre une et huit étapes.

La taille du fichier JSON est limitée à 128 Kio.
Les entrées individuelles sont limitées à 64 Kio.

Les références permettent de transmettre les résultats
validés des étapes précédentes aux étapes suivantes.

La planification n'instancie pas le moteur et ne crée
aucune base scientifique.

L'exécution retourne un identifiant unique,
une empreinte déterministe du plan, les résultats
individuels et un reçu d'archivage.

Codes de retour :

- 0 : planification ou exécution archivée réussie.
- 1 : échec scientifique ou échec d'archivage.
- 2 : requête CLI ou contrat invalide.

Récupérer un workflow archivé depuis Python :

    from memory.workflow_memory import WorkflowMemory
    archive = WorkflowMemory("memory/scientific_memory.db")
    report = archive.load(run_id)

Utiliser un identifiant retourné par une exécution archivée.
Le schéma d'archivage doit déjà exister.

## Système de connaissances scientifiques

La V0.4.0 introduit une mémoire documentaire scientifique
indépendante et une recherche déterministe.

Capacités :

- Contrats documentaires immuables.
- Métadonnées et contrôles d'intégrité SHA-256.
- Recherche lexicale compatible Unicode.
- Classement déterministe pondéré.
- Filtres de catégories documentaires.
- Collections de résumés scientifiques sélectionnés.
- Politique d'admission des domaines sources.
- Importations atomiques et idempotentes.
- Annulation transactionnelle en cas de conflit.
- Exécution contextualisée de six tâches scientifiques.

La collection initiale contient cinq résumés associés
au CERN, à IBM Quantum Learning, NumPy, SciPy et SymPy.

La recherche a été qualifiée avec 1024 documents
synthétiques courts. Chaque collection est limitée
à 32 documents et 1 Mio.

### Initialiser et utiliser les connaissances

L'exemple Python suivant initialise volontairement
la base documentaire habituelle et importe la collection.
L'importation n'est pas automatique au démarrage.

Le calcul contextualisé enregistre également sa trace
dans la mémoire scientifique habituelle.

    from pathlib import Path

    from knowledge.source_bundle import parse_bundle
    from knowledge.storage import KnowledgeStorage
    from knowledge.importer import KnowledgeImporter
    from knowledge.query import compile_query
    from knowledge.retrieval import KnowledgeRetriever

    bundle = parse_bundle(
        Path(
            "examples/knowledge/scientific_foundation_001.json"
        ).read_bytes()
    )

    storage = KnowledgeStorage()
    receipt = KnowledgeImporter(storage).import_bundle(bundle)

    retriever = KnowledgeRetriever(storage)
    result = retriever.search(
        compile_query({"text": "quantum"})
    )

    from core.engine import ScientificEngine
    from knowledge.context import compile_context
    from knowledge.integration import ContextualScientificEngine

    engine = ContextualScientificEngine(
        ScientificEngine(),
        retriever
    )

    report = engine.execute(
        compile_context({"task": "bell_state"}),
        device="CPU",
        qubits=2,
        shots=4096
    )

Les références fournissent uniquement un contexte.
Elles ne remplacent pas la validation scientifique.

L'interface scientifique habituelle reste disponible
sans contexte documentaire.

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

Expériences quantiques prises en charge :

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

| Indicateur | Résultat |
|---|---:|
| Tests logiciels permanents | 554/554 |
| Nouveaux tests depuis V0.4.0 | 119 |
| Modules enregistrés | 5 |
| Tâches enregistrées | 15 |
| Tâches orchestrables | 9 |
| Instruments scientifiques | 4 |
| Tâches pilotables par le LLM | 6 |
| Documents scientifiques | 5 |
| Inférences réelles de la RC | 15/15 |
| Exécutions scientifiques de la RC | 10/10 |
| Archives scientifiques vérifiées | 10/10 |
| Mesures quantiques simulées | 12288 |
| Capacité GHZ maximale qualifiée | 26 qubits |
| Préservation des mémoires | PASS |
| Préservation des preuves | PASS |

[Documentation V0.5.0](docs/RELEASE_V0.5.0_FR.md)

[Rapport de validation V0.5.0](results/release_v0.5.0_validation.json)

[Rapport historique V0.4.0](results/release_v0.4.0_validation.json)

La qualification utilise une archive Git propre
et l'environnement Python existant.

Une installation neuve et une qualification
multiplateforme indépendante restent à effectuer.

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
- [EXP 021 : Architecture modulaire](docs/EXP_021_MODULE_ARCHITECTURE_FR.md).
- [EXP 022 : Calcul numérique](docs/EXP_022_MATHEMATICAL_COMPUTING_FR.md).
- [EXP 023 : Calcul symbolique](docs/EXP_023_SYMBOLIC_COMPUTING_FR.md).
- [EXP 024 : Analyse de données](docs/EXP_024_SCIENTIFIC_DATA_ANALYSIS_FR.md).
- [EXP 025 : Orchestration scientifique](docs/EXP_025_SCIENTIFIC_WORKFLOW_FR.md).
- [EXP 026 : Intégration des workflows](docs/EXP_026_WORKFLOW_INTEGRATION_FR.md).

- [EXP 027 : Fondations documentaires](docs/EXP_027_KNOWLEDGE_FOUNDATION_FR.md).
- [EXP 028 : Recherche documentaire](docs/EXP_028_KNOWLEDGE_RETRIEVAL_FR.md).
- [EXP 029 : Acquisition des sources](docs/EXP_029_SOURCE_ACQUISITION_FR.md).
- [EXP 030 : Intégration des connaissances](docs/EXP_030_KNOWLEDGE_INTEGRATION_FR.md).

- EXP 031 : Fondations de l'inférence locale.
- [EXP 032 : Interface LLM](docs/EXP_032_LOCAL_LLM_INTERFACE_FR.md).
- [EXP 033 : RAG scientifique](docs/EXP_033_SCIENTIFIC_RAG_FR.md).
- [EXP 034 : Pilotage scientifique](docs/EXP_034_SCIENTIFIC_TOOL_CALLING_FR.md).
- [EXP 035 : Qualification intégrée](docs/EXP_035_LOCAL_INTELLIGENCE_QUALIFICATION_FR.md).

## Limites

- Logiciel de recherche experimental.
- LLM local qualifié sur les demandes de référence testées.
- Intentions générales et fidélité sémantique non certifiées.
- Autorisation explicite nécessaire pour le pilotage LLM.
- Exécution simultanée LLM et GPU non qualifiée.
- Aucune decouverte scientifique autonome.
- Aucun ordinateur quantique physique valide.
- Performances dependantes du materiel.
- Estimations memoire sans garantie d'allocation.
- Planification sans reservation des ressources.
- Graines fixes ne produisant pas des echantillons independants.
- Correlations en base Z ne certifiant pas l'etat complet.
- Aucun avantage quantique revendique.
- Aucune qualification multiplateforme independante.
- Domaines numériques et symboliques limités.
- Workflows déterministes et séquentiels uniquement.
- Tâches quantiques non intégrées aux workflows.
- Planification structurelle sans garantie de réussite.
- Aucune conversion automatique entre types scientifiques.
- Aucune annulation globale des calculs déjà enregistrés.
- Empreintes SHA-256 sans authentification.
- Récupération sans revalidation de tous les calculs liés.
- Aucune commande CLI dédiée à l'historique des workflows.
- Données synthétiques et petit corpus scientifique sélectionné.
- Aucune qualification industrielle.
- Recherche lexicale uniquement, sans embeddings sémantiques.
- Aucune acquisition externe automatique ni authentification des sources.
- Six associations documentaires configurées.
- Les références ne remplacent pas les preuves de validation.
- Les rapports contextualisés ne sont pas automatiquement archivés.
- La mémoire documentaire nécessite une initialisation explicite.

## Feuille de route

| Version | Objectif |
|---|---|
| V0.1.0 | Fondations du calcul scientifique |
| V0.2.0 | Ressources, optimisation et planification |
| V0.3.0 | Architecture modulaire multidisciplinaire |
| V0.4.0 | Système de connaissances scientifiques |
| V0.5.0 | Integration d'un modele de langage local |
| V1.0 | Prototype scientifique stable et semi-autonome |

La feuille de route reste guidee par les preuves
experimentales et les besoins scientifiques et industriels.

## Methodologie de developpement

Developpement par collaboration humaine-IA avec ChatGPT,
execution locale, verification experimentale, validation
scientifique et developpement logiciel iteratif.
