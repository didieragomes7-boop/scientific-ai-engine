# EXP 026 — Interface et intégration des workflows scientifiques

Scientific AI Engine
Version de développement : 0.3.0

[English version](EXP_026_WORKFLOW_INTEGRATION.md)

## Objectif

Compléter l'architecture des workflows scientifiques
avec une interface terminal, un chargement JSON
contrôlé et une traçabilité persistante des processus.

Préserver les modules scientifiques, les tâches
enregistrées, la validation numérique et l'exécution
quantique existante.

## EXP 026-A — Interface terminal

Composants :

- main.py
- core/workflow_cli.py
- examples/workflows/scientific_dataflow.json
- tests/test_workflow_cli.py

Planification :

    python main.py --workflow examples/workflows/scientific_dataflow.json --plan

Exécution :

    python main.py --workflow examples/workflows/scientific_dataflow.json

La planification compile le workflow sans instancier
ScientificEngine.

Elle ne déclenche aucun calcul scientifique
et ne crée aucune base scientifique.

L'exécution utilise l'orchestrateur existant.

### Contrôles des fichiers JSON

Le chargeur impose :

- Un fichier régulier.
- Une taille maximale brute de 128 Kio.
- Un encodage UTF-8.
- Des clés JSON uniques.
- Le refus des constantes non finies.
- Un objet JSON comme structure racine.

Le compilateur applique ensuite ses contrôles
structurels, numériques et de complexité.

Les options propres aux tâches individuelles
sont incompatibles avec le mode workflow,
notamment les qubits, les tirs, la précision,
le périphérique et les threads CPU.

Les paramètres par défaut des tâches existantes
sont conservés.

### Codes de retour

| Code | Signification |
|---|---|
| 0 | Planification réussie ou exécution réussie et archivée |
| 1 | Echec scientifique ou échec de persistance du workflow |
| 2 | Requête CLI ou contrat de workflow invalide |

Nouveaux tests permanents : 14.
Total des tests permanents : 316.

## EXP 026-B — Intégration de la mémoire scientifique

Composants :

- memory/workflow_memory.py
- core/workflow_executor.py
- main.py
- tests/test_workflow_memory.py

Nouvelle interface Python :

    execute_archived_workflow(engine, specification)

Cette interface exécute le processus et tente
d'archiver son rapport global.

L'interface execute_workflow reste disponible
sans archivage global automatique.

### Architecture de la base SQLite

Deux tables distinctes complètent la base existante.

workflow_runs :

- Identifiant unique d'exécution.
- Identifiant de définition du workflow.
- Empreinte du plan.
- Statut final.
- Rapport global sérialisé.
- Somme de contrôle SHA-256 du rapport.

workflow_run_steps :

- Identifiant d'exécution du workflow.
- Identifiant de l'étape scientifique.
- Identifiant de l'expérience associée.

Les clés étrangères relient les workflows
aux expériences individuelles.

La table experiments existante est préservée.

### Garanties de persistance

L'archive vérifie l'existence des expériences
liées et compare leurs contenus persistés
aux rapports d'exécution.

Le rapport global et ses liens sont insérés
dans une seule transaction SQLite.

Les identifiants d'exécution dupliqués sont refusés.

Les workflows réussis ou échoués peuvent
être archivés.

Les étapes ignorées sans expérience individuelle
ne créent pas de lien.

Un échec d'archivage global n'annule pas les
calculs scientifiques précédemment enregistrés.

Le terminal retourne un code non nul si
l'archivage du workflow échoue.

### Récupération

    from memory.workflow_memory import WorkflowMemory

    archive = WorkflowMemory(
        "memory/scientific_memory.db"
    )

    report = archive.load(run_id)

La récupération utilise SQLite en lecture seule
et contrôle l'empreinte du rapport enregistré.

Le schéma d'archivage doit déjà exister.

Nouveaux tests permanents : 11.
Total des tests permanents : 327.

## EXP 026-C — Qualification opérationnelle

Protocole :

    benchmarks/exp_026_operational_validation.py

Le protocole utilise de véritables sous-processus
CLI dans une copie temporaire isolée des sources.

L'environnement Python existant est réutilisé.

Les bases scientifiques de production ne sont
pas copiées dans cet espace de qualification.

### Résultats observés

| Contrôle | Résultat |
|---|---:|
| Workflows CLI réussis | 2/2 |
| Etapes des workflows réussis | 6/6 |
| Workflows en échec contrôlé | 2/2 |
| Requêtes CLI invalides refusées | 2/2 |
| Rapports globaux archivés | 4/4 |
| Liens vers les expériences vérifiés | 9/9 |
| Contenus persistés vérifiés | 9/9 |
| Intégrité SQLite | PASS |
| Erreurs de clés étrangères | 0 |
| Expériences temporaires | 10 |
| Mémoire scientifique réelle préservée | PASS |
| Reproductibilité de l'empreinte du plan | PASS |
| Identifiants d'exécution distincts | PASS |
| Planification et catalogue en lecture seule | PASS |
| Intégrité des preuves antérieures | PASS |
| Vérification de l'empreinte système | PASS |

### Cohérence scientifique inter-instruments

Le workflow de référence relie un calcul matriciel
NumPy, une régression SciPy et une analyse
statistique NumPy.

| Indicateur | Résultat observé |
|---|---:|
| Pente | 2.2 |
| R carré | environ 0.968 |
| Moyenne des résidus | 0 |
| Variance d'échantillon | 0.4 |
| Variance de population | 0.32 |
| RMSE au carré | 0.32 |

### Non-régression quantique

- Tâche scientifique : GHZ.
- Qubits : 26.
- Tirs : 4096.
- Périphérique : GPU.
- Validation : PASS.

L'exécution quantique reste indépendante du
contrat actuel des workflows mathématiques.

## Validation logicielle

| Phase | Tests ajoutés | Total |
|---|---:|---:|
| Référence EXP 025 | - | 302 |
| EXP 026-A | 14 | 316 |
| EXP 026-B | 11 | 327 |
| EXP 026-C | 0 | 327 |

Total des nouveaux tests permanents : 25.

Les 327 tests permanents ont réussi.
La vérification des dépendances Python a réussi.

## Etat de l'architecture

- Modules enregistrés : 5.
- Tâches enregistrées : 15.
- Tâches orchestrables : 9.
- Instruments : NumPy, SciPy, SymPy et Qiskit Aer.
- Interface de workflow : Python et terminal.
- Mémoire des workflows : SQLite.
- Nouvelles dépendances externes : aucune.

## Preuves expérimentales

    results/exp_026_operational_validation.json

SHA-256 :

    f04b453dc8d1fb1bce065ea23534e5529190d8e38a4bb6cea3b4b29fb6da9686

## Reproductibilité

    python -m unittest discover -s tests -q
    python -m pip check
    python -m benchmarks.exp_026_operational_validation

Exécuter le protocole dans une copie de travail
Git distincte, sans le rapport EXP 026 existant.

Le protocole refuse d'écraser les preuves existantes.

## Limites

La planification valide la structure, sans garantir
la réussite scientifique de toutes les étapes.

Les workflows restent déterministes et séquentiels.

Les tâches quantiques ne sont pas encore prises
en charge à l'intérieur des workflows.

Les transactions d'archivage n'annulent pas les
calculs individuels précédemment enregistrés.

Les workflows antérieurs ne sont pas reconstruits
ni archivés rétroactivement.

La somme de contrôle SHA-256 détecte les changements
du contenu, sans constituer une signature authentifiée.

La récupération contrôle l'intégrité et l'identité
du rapport, sans revalider indépendamment chaque
expérience scientifique liée.

Les rapports sont récupérables depuis Python.
Il n'existe pas encore de commande terminal dédiée
à l'historique global des workflows.

La qualification utilise le matériel et l'environnement
Python existants. Une installation indépendante et
une qualification multiplateforme restent à effectuer.

Les données scientifiques utilisées sont synthétiques.

Aucune intelligence scientifique autonome
n'est revendiquée.

## Conclusion

EXP 026 complète le parcours testé depuis un fichier
de workflow structuré jusqu'à l'exécution scientifique,
la transmission validée des résultats et la traçabilité
persistante du processus.

Cette expérience consolide l'architecture modulaire
de Scientific AI Engine V0.3.0.
