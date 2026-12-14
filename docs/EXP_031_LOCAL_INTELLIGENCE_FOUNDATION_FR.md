# EXP 031 — Fondations de l'intelligence locale

Scientific AI Engine V0.5.0-dev

[English version](EXP_031_LOCAL_INTELLIGENCE_FOUNDATION.md)

## Objectif

Qualifier un environnement d'inférence locale
aux côtés du moteur de calcul scientifique existant.

Préserver l'exécution déterministe, la validation
indépendante et les systèmes de mémoire.

Cette expérience introduit la qualification du LLM
et une politique consultative des ressources.

Les réponses du LLM ne pilotent pas encore
l'exécution des tâches scientifiques.

## EXP 031-A — Audit matériel et runtime

Environnement de référence :

| Composant | Configuration |
|---|---|
| Système | Ubuntu sous WSL2 |
| CPU | Intel Core i5-11400F |
| Coeurs physiques | 6 |
| Threads logiques | 12 |
| RAM WSL2 | 7.7 Gio |
| GPU | NVIDIA GeForce RTX 3060 Ti |
| Mémoire GPU | 8192 Mio |
| Python | 3.12.3 |
| Ollama | 0.17.7 |
| Qiskit Aer GPU | 0.18.4 |

La simulation scientifique CPU et GPU reste disponible.

L'environnement Python existant est préservé.

## EXP 031-B — Qualification de l'inférence locale

Modèle de référence :

    qwen3:4b-instruct-2507-q4_K_M

| Propriété | Valeur observée |
|---|---|
| Architecture | Qwen3 |
| Paramètres | 4 milliards |
| Format | GGUF |
| Quantification | Q4_K_M |
| Taille téléchargée | 2497293803 octets |
| Licence indiquée par Ollama | Apache 2.0 |
| Contexte demandé | 4096 tokens |
| Interface locale | http://127.0.0.1:11434 |

Empreinte du modèle :

    0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0

Le modèle a été téléchargé via Ollama.
Les requêtes d'inférence utilisent l'API locale.

### Résultats des inférences structurées

| Cas | Attendu | Observé | Durée | Génération |
|---|---:|---:|---:|---:|
| Arithmétique en anglais | 56 | 56 | 48.203 s | 31.61 tokens/s |
| Produit scalaire en français | 10 | 10 | 0.383 s | 106.58 tokens/s |

Les deux réponses respectent la structure JSON demandée.

Ces deux observations ponctuelles ne constituent
pas un benchmark représentatif du modèle.

### Observations de la mémoire GPU

| Indicateur | Valeur observée |
|---|---:|
| VRAM libre avant inférence | 7326 Mio |
| VRAM libre avec modèle chargé | 4031 Mio |
| Mémoire du modèle indiquée par Ollama | 3571659904 octets |
| VRAM du modèle indiquée par Ollama | 3571659904 octets |

Ollama indique un placement intégral sur GPU.

Le déchargement du modèle a été vérifié avant
la simulation scientifique sur GPU.

### Compatibilité scientifique GPU

Un circuit de Bell de deux qubits a été simulé
avec Qiskit Aer GPU après déchargement du modèle.

Nombre de tirs : 1024.

| Résultat | Nombre |
|---|---:|
| 00 | 526 |
| 11 | 498 |

L'exécution GPU et la conservation des tirs sont validées.

La compatibilité est séquentielle, non simultanée.
Il ne s'agit pas d'une exécution sur QPU physique.

Les corrélations en base Z ne certifient pas seules
l'intrication.

## EXP 031-C — Politique des ressources d'inférence

Composant :

    infrastructure/inference_policy.py

Politique :

    sequential_local_inference_v1

La politique évalue des instantanés immuables
des ressources selon la configuration de référence.

### Budget mémoire de référence

| Composant | Mio |
|---|---:|
| VRAM observée du modèle, arrondie au supérieur | 3407 |
| Marge supplémentaire | 512 |
| Réserve GPU, arrondie au supérieur | 1639 |
| VRAM libre minimale requise | 5558 |
| RAM hôte disponible minimale | 3072 |

La réserve GPU représente 20 pour cent de la VRAM
totale, arrondie au Mio supérieur.

La politique exige le GPU, la version du runtime,
l'empreinte du modèle et le contexte qualifiés.

Tout modèle Ollama résident bloque l'éligibilité.

La transition scientifique exige un inventaire
vide des modèles résidents.

Le moteur scientifique conserve ses propres
contrôles actualisés de faisabilité matérielle.

### Inventaire opérationnel

| Indicateur | Valeur observée |
|---|---:|
| VRAM libre | 7207 Mio |
| RAM hôte disponible | 7251 Mio |
| Modèles résidents | 0 |
| Préqualification d'inférence | eligible |

### Qualification

| Contrôle | Résultat |
|---|---:|
| Nouveaux tests permanents | 12 |
| Total des tests permanents | 447/447 |
| Cas de gestion des ressources | 8/8 |
| Cas de transition scientifique | 2/2 |
| Intégrité des dépendances | PASS |
| Mémoires habituelles préservées | PASS |
| Preuves d'inférence préservées | PASS |

## Preuves expérimentales

Qualification du runtime :

    results/exp_031_runtime_probe.json

SHA-256 :

    56b66ccbfc8e14eb54765d1009d8c02ce74877d064818f1803e2418178fae021

Qualification des ressources :

    results/exp_031_resource_validation.json

SHA-256 :

    2980773fbdd68d4ee94d504cbf892500f37097dac4c082e1a1aee95c925d7146

## Reproductibilité

Tests permanents :

    python -m unittest discover -s tests -q

Qualification des ressources :

    python -m benchmarks.exp_031_resource_validation

Utiliser une copie de travail distincte sans
le rapport de qualification des ressources existant.

Le serveur Ollama doit être actif localement,
avec le modèle qualifié installé et aucun modèle résident.

Le rapport initial d'inférence doit rester intact.

EXP 031-B a été exécutée avec un protocole autonome
dans le terminal. Les preuves sont conservées en JSON.

## Limites

- Un seul modèle, runtime et GPU qualifiés.
- Deux cas d'inférence structurée seulement.
- Aucun benchmark général de raisonnement scientifique.
- Politique de ressources consultative.
- Aucune réservation effective de mémoire.
- Exécution simultanée LLM et calcul non qualifiée.
- Aucun pilotage automatique des instruments.
- Aucun RAG ni recherche sémantique intégrés.
- Aucun calcul sur ordinateur quantique physique.
- Poids du modèle gérés hors du dépôt Git.
- Aucune nouvelle dépendance Python.
- Aucune qualification multiplateforme indépendante.

## Conclusion

EXP 031 établit les fondations de l'intelligence
locale sans modifier le moteur scientifique existant.

Prochaine expérience :

EXP 032 — Interface du modèle de langage local.
