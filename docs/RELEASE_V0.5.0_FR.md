# Scientific AI Engine V0.5.0

## Intégration de l'intelligence locale

Auteur : Didier Alves Gomes

[English version](RELEASE_V0.5.0.md)

## Objectif

La V0.5.0 intègre un modèle de langage local qualifié,
la recherche documentaire et le pilotage contrôlé
des instruments dans le moteur scientifique existant.

Le modèle propose les opérations.
Le moteur réalise et valide les calculs.

## Programme expérimental

| Expérience | Capacité |
|---|---|
| EXP 031 | Inférence locale et transfert des ressources |
| EXP 032 | Interface LLM structurée et contrôlée |
| EXP 033 | RAG scientifique et validation des références |
| EXP 034 | Pilotage contrôlé des instruments |
| EXP 035 | Qualification intégrée de l'intelligence |

## Configuration qualifiée

- Python 3.12.3.
- Ubuntu sous WSL2.
- Intel Core i5-11400F.
- NVIDIA GeForce RTX 3060 Ti, 8 Gio.
- Ollama 0.17.7.
- Modèle : qwen3:4b-instruct-2507-q4_K_M.
- Contexte demandé : 4096 tokens.
- Prompt système scientifique : 2022 octets UTF-8.

Le modèle est accessible par une interface HTTP
locale bornée.

Les inférences et les calculs scientifiques sont
qualifiés séquentiellement, et non simultanément.

## Architecture scientifique

Les cinq modules, 15 tâches enregistrées et neuf
tâches orchestrables existants restent disponibles.

Quatre instruments scientifiques sont intégrés :

- Qiskit Aer.
- NumPy.
- SciPy.
- SymPy.

Six tâches sont exposées au catalogue contrôlé du LLM :

| Tâche | Instrument |
|---|---|
| bell_state | Qiskit Aer |
| ghz | Qiskit Aer |
| matrix_multiply | NumPy |
| linear_regression | SciPy |
| symbolic_differentiate | SymPy |
| symbolic_integrate | SymPy |

Les propositions sont immuables et identifiées
par une empreinte.

L'exécution exige une autorisation explicite provenant
de code de confiance et correspondant à l'identifiant
et à l'empreinte de la proposition.

L'autorisation est à usage unique et expire
après 300 secondes.

Le contrôleur vérifie les ressources disponibles
et l'absence de modèle résident avant l'exécution.

Le moteur conserve ses propres contrôles de
validation scientifique et d'archivage.

## Connaissances scientifiques

Le corpus initial contient cinq résumés sélectionnés,
associés au CERN, IBM Quantum Learning, NumPy,
SciPy et SymPy.

Le RAG utilise un contexte documentaire borné,
résout les références et permet l'abstention
en cas de preuves insuffisantes.

La qualification intégrée démontre une recherche
multisource pendant une proposition scientifique
en attente.

Les références documentaires ne remplacent pas
la validation computationnelle indépendante.

## Qualification de la version

| Indicateur | Résultat |
|---|---:|
| Tests logiciels permanents | 554/554 |
| Nouveaux tests depuis V0.4.0 | 119 |
| Expériences V0.5.0 | 5/5 |
| Inférences réelles de la RC | 15/15 |
| Instruments scientifiques | 4/4 |
| Tâches pilotables par le LLM | 6/6 |
| Exécutions scientifiques de la RC | 10/10 |
| Archives scientifiques vérifiées | 10/10 |
| Mesures quantiques simulées | 12288 |
| Capacité GHZ maximale qualifiée | 26 qubits |
| Intégrité SQLite | PASS |
| Préservation des mémoires | PASS |
| Préservation des preuves | PASS |
| Déchargement du modèle | PASS |
| Qualification du code versionné propre | PASS |

## Performances de la requalification finale

| Tâche | Sélection (s) | Exécution contrôlée (ms) |
|---|---:|---:|
| Multiplication matricielle | 3.955 | 55.674 |
| Régression linéaire | 3.901 | 315.433 |
| Dérivation symbolique | 3.790 | 76.103 |
| Intégration symbolique | 3.725 | 59.688 |
| Etat de Bell, CPU | 3.854 | 139.551 |
| GHZ 26 qubits, GPU | 3.895 | 764.431 |

Vitesse moyenne arithmétique de génération :
environ 101.22 tokens par seconde sur six sélections.

Ces observations dépendent du matériel de référence
et ne constituent pas une garantie générale.

## Source qualifiée

Commit :

    f5e46d2b14758059d55efae062f4f996154c207f

Arbre :

    182f3de150aac7f4b9037309a84846fe77257f0e

Preuves :

[Rapport de qualification](../results/release_v0.5.0_validation.json)

SHA-256 :

    cc5a4d59eba3efd534c330cf8645027003aa093abbad8e06e87196821b191541

Le commit de publication ajoute la documentation
et les preuves archivées au code qualifié.

## Limites

- Logiciel de recherche expérimental.
- Compréhension générale des intentions non certifiée.
- Fidélité sémantique générale non certifiée.
- Authenticité externe des sources non vérifiée.
- Autorisation distincte de l'authentification.
- Approbation humaine interactive non qualifiée.
- Verrou local sans réservation matérielle globale.
- Exécution simultanée LLM et GPU non qualifiée.
- Aucune autonomie scientifique sans restriction.
- Aucun processeur quantique physique qualifié.
- Aucune certification complète de l'intrication.
- Installation neuve indépendante non qualifiée.
- Qualification multiplateforme indépendante absente.
- Aucune certification industrielle.

La qualification du code propre réutilise
l'environnement Python et le matériel existants.

## Prochaine étape

V1.0 — Moteur scientifique semi-autonome stable.

L'intégration d'instruments scientifiques supplémentaires
reste un objectif de développement ultérieur.
