# EXP 025 — Orchestration des workflows scientifiques

Scientific AI Engine
Version de développement : 0.3.0

[English version](EXP_025_SCIENTIFIC_WORKFLOW.md)

## Objectif

Introduire une couche déterministe de workflows
scientifiques capable de compiler, exécuter et
connecter les instruments scientifiques existants.

Préserver le registre des modules, les mécanismes
d'exécution et les limites de validation.

## EXP 025-A — Contrat de workflow

Nouveau composant :

    core/workflow.py

Le compilateur valide les définitions structurées
des processus scientifiques.

Capacités :

- Schéma de workflow versionné.
- Identifiants uniques pour les étapes.
- Résolution des tâches scientifiques enregistrées.
- Vérification des noms des paramètres requis.
- Plans d'exécution ordonnés.
- Instantanés immuables des entrées compilées.
- Empreintes déterministes SHA-256.
- Limites de complexité et de taille JSON.

Contraintes :

- Version du schéma : 1.
- Entre 1 et 8 étapes.
- Taille maximale du workflow : 128 Kio.
- Taille maximale des entrées par étape : 64 Kio.
- Profondeur JSON maximale : 8.
- Nombre maximal de noeuds JSON : 8192.
- Longueur maximale des identifiants : 64 caractères.
- Longueur maximale des chaînes : 4096 caractères.

Le périmètre initial couvre neuf tâches mathématiques
et d'analyse de données.

La compilation structurelle ne déclenche aucun calcul
et n'accède pas à la mémoire scientifique.

La validité scientifique des paramètres reste contrôlée
par l'instrument correspondant.

Nouveaux tests permanents : 15.
Total des tests permanents : 278.

## EXP 025-B — Exécution des workflows

Nouveau composant :

    core/workflow_executor.py

Interface Python :

    execute_workflow(engine, specification)

L'exécuteur compile le contrat structurel avant
de déclencher les opérations scientifiques.

Chaque étape doit satisfaire les conditions suivantes :

- Exécution scientifique réussie.
- Identité de tâche correspondante.
- Résultat scientifique structuré.
- Validation scientifique explicitement réussie.
- Identifiant individuel de persistance confirmé.
- Rapport d'exécution compatible JSON.

Le processus s'arrête après le premier échec.

Les étapes suivantes sont ignorées.

Chaque exécution possède un identifiant unique,
tandis que les plans identiques conservent la même
empreinte déterministe.

Les résultats individuels sont enregistrés
par ScientificEngine.

Le rapport global est retourné à l'appelant.

Les étapes déjà exécutées ne sont pas annulées
si une étape ultérieure échoue.

Nouveaux tests permanents : 12.
Total des tests permanents : 290.

## EXP 025-C — Transmission des résultats

Les entrées d'un workflow peuvent référencer
les résultats validés des étapes précédentes.

Format des références :

    {
        "$ref": {
            "step": "matrix",
            "path": ["matrix", 0]
        }
    }

Les références sont limitées aux paramètres directs
des étapes.

Le compilateur refuse les références vers des étapes
futures, inconnues ou vers l'étape elle-même.

Le résolveur prend en charge les clés de dictionnaires
et les indices de listes positifs ou nuls.

Les valeurs référencées sont copiées avant utilisation.

Les entrées résolues sont de nouveau contrôlées selon
les limites JSON et de sérialisation.

Seuls les résultats des étapes réussies et validées
peuvent être transmis.

Aucune expression libre n'est évaluée.

## Exemple de workflow dépendant

    {
        "schema_version": 1,
        "workflow_id": "scientific_dataflow",
        "steps": [
            {
                "id": "matrix",
                "task": "matrix_multiply",
                "inputs": {
                    "a": [[1]],
                    "b": [[0, 1, 2, 3, 4]]
                }
            },
            {
                "id": "regression",
                "task": "linear_regression",
                "inputs": {
                    "x": {
                        "$ref": {
                            "step": "matrix",
                            "path": ["matrix", 0]
                        }
                    },
                    "y": [1, 3, 4, 7, 10]
                }
            },
            {
                "id": "residual_analysis",
                "task": "descriptive_statistics",
                "inputs": {
                    "values": {
                        "$ref": {
                            "step": "regression",
                            "path": ["metrics", "residuals"]
                        }
                    }
                }
            }
        ]
    }

## Résultats scientifiques observés

| Indicateur | Valeur |
|---|---:|
| Pente | 2.2 |
| Ordonnée à l'origine | environ 0.6 |
| R carré | environ 0.968 |
| Moyenne des résidus | 0 |
| Variance d'échantillon des résidus | 0.4 |
| Variance de population des résidus | 0.32 |
| RMSE au carré | 0.32 |

La variance de population des résidus correspond
au carré de la RMSE puisque leur moyenne est nulle
dans ce cas.

Nouveaux tests permanents : 12.
Total des tests permanents : 302.

## Validation opérationnelle

| Catégorie | Résultat |
|---|---:|
| Workflows réussis | 2/2 |
| Etapes des workflows réussis | 6/6 |
| Transmissions validées | 2/2 |
| Echecs contrôlés | 2/2 |
| Contrats invalides refusés | 2/2 |
| Empreinte du workflow initial | PASS |
| Cohérence inter-instruments | PASS |
| Non-régression quantique GHZ 26 qubits | PASS |
| Enregistrements SQLite temporaires | 10 |
| Vérification de l'empreinte système | PASS |
| Intégrité des preuves antérieures | PASS |

La non-régression quantique utilise le GPU
avec 4096 tirs.

Aucun simulateur quantique n'est instancié pendant
les workflows mathématiques et statistiques.

Le protocole opérationnel contrôle les contenus
des enregistrements persistés pour les étapes.

L'historique scientifique reste en lecture seule.

## Validation logicielle

| Phase | Tests ajoutés | Total |
|---|---:|---:|
| Référence EXP 024 | - | 263 |
| EXP 025-A | 15 | 278 |
| EXP 025-B | 12 | 290 |
| EXP 025-C | 12 | 302 |

Nouveaux tests permanents : 39.
Total des tests permanents : 302/302.

## Architecture

Modules scientifiques et services enregistrés : 5.
Tâches enregistrées : 15.
Tâches compatibles avec les workflows : 9.

La couche de workflow constitue un composant
d'orchestration du coeur du moteur, et non
un module scientifique enregistré supplémentaire.

Aucune nouvelle dépendance externe.

## Preuves expérimentales

    results/exp_025_operational_validation.json

SHA-256 :

    9589eda7cffdfefedb2bd8707771acb1bb422a73d583530d87ad5a2235363e48

## Reproductibilité

    python -m unittest discover -s tests -v

    python -m benchmarks.exp_025_operational_validation

Le script opérationnel refuse d'écraser un rapport
existant. Utiliser une copie de travail distincte
sans le rapport pour reproduire l'expérience.

## Limites

L'exécution est déterministe et séquentielle.

L'interface de workflow est actuellement une API Python.

L'exécution parallèle, les branchements conditionnels,
les boucles, les conversions automatiques de types
et la sélection automatique des tâches ne sont pas
implémentés.

Les références ne peuvent remplacer que des
paramètres complets.

La disponibilité des chemins et la compatibilité
scientifique des entrées sont contrôlées à l'exécution.

Une résolution de référence échouée compte comme
une étape tentée, même sans invocation de l'instrument.

Les résultats individuels sont enregistrés, mais
l'exécuteur ne persiste pas séparément le rapport global.

Le contrôle de persistance repose sur les identifiants
retournés par le moteur. Le protocole opérationnel
vérifie également les contenus réellement enregistrés.

Il n'existe pas d'annulation transactionnelle globale.

Les empreintes identifient le contenu des plans,
sans authentification ni attestation de l'environnement.

Les tâches quantiques ne sont pas encore prises
en charge à l'intérieur des workflows.

Les données expérimentales sont synthétiques.

Aucune intelligence autonome ni qualification
industrielle n'est revendiquée.

## Conclusion

EXP 025 établit l'exécution scientifique déterministe
multi-instruments et la transmission validée des résultats
au sein de Scientific AI Engine.

Cette architecture constitue une fondation pour
l'intégration future des connaissances scientifiques
et de l'orchestration intelligente.
