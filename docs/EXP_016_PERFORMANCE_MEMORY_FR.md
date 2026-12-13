# EXP 016 — Mémoire des performances scientifiques

## Projet

Scientific AI Engine
Version de développement : 0.2.0
Date de validation : 13 décembre 2026

## Objectif

Développer un système décisionnel adaptatif CPU/GPU
fondé sur des preuves scientifiques et des connaissances
expérimentales persistantes.

## Architecture

- PerformanceMemory : stockage des connaissances SQLite.
- ProfileImporter : importation reproductible des profils.
- KnowledgeRetriever : recherche de configurations exactes.
- CompatibilityGuard : vérification de la compatibilité système.
- AdmissibilityGuard : provenance et critères statistiques.
- EvidenceValidator : validation numérique des preuves.
- MemoryAdvisor : recommandation ou abstention.
- DecisionEngine : sélection CPU/GPU selon les ressources.
- Hardware Snapshot : capture matérielle mutualisée.
- ScientificValidator : validation des résultats scientifiques.

## Connaissances scientifiques

Inventaire validé de la mémoire :

- 3 profils importés.
- 28 entrées de connaissances.
- Schéma SQLite version 1.
- Aucune erreur d'intégrité détectée.
- Aucune erreur de clé étrangère détectée.

Les profils historiques sont conservés, mais ne sont pas
automatiquement admissibles pour les recommandations
adaptatives de périphériques.

## Politique d'admissibilité

- Profil expérimental de périphériques version 0.2.0.
- Correspondance exacte de la tâche, des qubits,
  du nombre de tirs et de la précision.
- Compatibilité exacte de l'empreinte système.
- Vérification SHA-256 de la provenance du benchmark.
- Facteur minimal d'avantage de performance : 1,10.
- Coefficient de variation maximal : 20 %.
- Validation numérique des preuves expérimentales.

Si les preuves sont indisponibles ou inadmissibles,
le moteur s'abstient d'utiliser sa mémoire expérimentale
et applique sa politique décisionnelle par défaut,
en tenant compte des ressources disponibles.

## Optimisations

### Hardware Snapshot

Une interrogation GPU combinée fournit les informations
nécessaires à l'évaluation des ressources et à la
génération de l'empreinte système.

La disponibilité dynamique de la mémoire GPU est
actualisée pour chaque tâche AUTO.

### Cycle de vie de la mémoire persistante

Le KnowledgeRetriever est initialisé à la demande,
puis réutilisé entre les tâches séquentielles d'une
même instance du ScientificEngine.

Les recommandations, les preuves expérimentales
et la disponibilité matérielle ne sont pas mises
en cache entre les tâches.

## Benchmark final de performance

Expérience : 016-G.2.7

Configuration :

- Circuit quantique GHZ.
- 20 qubits.
- 4096 tirs.
- Double précision.
- Simulation par vecteur d'état.
- 3 cycles de préchauffage.
- 30 cycles de mesure par mode d'exécution.
- 90 exécutions mesurées.
- 9 exécutions de préchauffage.

Temps médians d'exécution totale observés :

| Mode | Temps médian |
|---|---:|
| CPU | 83,445 ms |
| GPU | 69,394 ms |
| AUTO | 73,091 ms |

Résultats complémentaires :

- Surcoût décisionnel AUTO : 3,697 ms.
- Surcoût médian apparié : 2,220 ms.
- Facteur d'accélération AUTO/CPU : 1,1417.
- Réduction du temps AUTO/CPU : 12,408 %.
- Victoires AUTO face au CPU : 24 sur 30.
- Réduction historique observée du surcoût : 91,807 %.

Les deux mesures médianes du surcoût satisfont
l'objectif expérimental fixé à 5 ms maximum.

## Validation

- Tests logiciels permanents : 81/81.
- Consolidation fonctionnelle : 7/7.
- Intégrité des actifs scientifiques : 8/8.
- Validation numérique des preuves : 12/12.
- Exécutions du benchmark final : 99/99.
- Aucune régression détectée.
- Compilation Python : PASS.

## Reproductibilité

Depuis la racine du dépôt, activer un environnement
Python compatible contenant les dépendances du projet.

Reconstruire la base de connaissances :

    python -m memory.profile_importer

Exécuter les tests logiciels permanents :

    python -m unittest discover -s tests -v

Inspecter la mémoire reconstruite :

    python -m memory.performance_memory

Les importations répétées de profils inchangés
sont idempotentes : elles ne créent pas de doublons.

Les bases SQLite locales et les environnements
virtuels sont exclus du versionnement Git.

## Preuves expérimentales

Benchmark original :

    results/benchmark_005.json

Empreinte SHA-256 du benchmark original :

    3fa6176dae780b3f56438e07b6c850913f96c9cef968b93287d9239c49957724

Rapport expérimental final :

    results/exp_016_g_2_7_20261213T205136494478Z.json

## Limites scientifiques et techniques

- Les performances observées concernent la configuration
  expérimentale testée.
- Les comparaisons historiques proviennent de sessions
  expérimentales différentes.
- Le coefficient de variation final du CPU est de 31,42 %.
- Les six threads CPU du benchmark historique ne sont
  pas explicitement imposés par le QuantumEngine actuel.
- La supériorité sur une stratégie automatique à seuil
  fixe n'a pas encore été démontrée.
- La limite actuelle d'exécution est de 20 qubits.
- La faisabilité mémoire est une estimation et non
  une garantie d'allocation.
- Les exécutions concurrentes et les accès simultanés
  aux bases de données nécessitent des validations
  supplémentaires.
- Les corrélations GHZ en base Z ne constituent pas
  une certification complète de l'état quantique.
- Le moteur utilise des décisions adaptatives fondées
  sur des règles et des preuves expérimentales.
  Il ne s'agit pas encore d'un apprentissage autonome.
- L'installation indépendante des dépendances dans
  un nouvel environnement reste à valider.

## Conclusion

L'EXP 016 établit une mémoire de performances
reconstructible, fondée sur des preuves expérimentales,
ainsi qu'une architecture décisionnelle adaptative
à faible surcoût sur le système testé.

L'expérience est prête pour le versionnement local,
sous réserve de la vérification finale du commit Git.
