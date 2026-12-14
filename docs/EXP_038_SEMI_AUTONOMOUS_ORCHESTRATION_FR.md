# EXP 038 — Orchestration scientifique semi-autonome

## Statut

Qualification opérationnelle : VALIDÉE.

Branche de développement : development/v1.0.0.

Version stable de référence : v0.5.0.

Expérience précédente : EXP 037.

## Objectif

Introduire une orchestration séquentielle contrôlée de plusieurs
demandes scientifiques au sein d'un plan immuable.

Réutiliser le moteur d'intention, l'interface scientifique unifiée,
les instruments existants et les frontières d'autorisation.

## Implémentation

### EXP 038-A — Contrat d'orchestration scientifique

Implémentation de ScientificPlan :

- Représentation JSON canonique immuable.
- Empreinte SHA-256 du plan.
- Identifiants d'étapes uniques.
- Maximum de huit étapes ordonnées.
- Actions et tâches scientifiques attendues.
- Validation stricte du schéma et des questions.
- Aucune autorisation intégrée au plan.

### EXP 038-B — Orchestrateur scientifique séquentiel

Implémentation de ScientificOrchestrator :

- Session d'intention dédiée à chaque orchestrateur.
- Identifiant unique d'exécution du programme.
- Progression ordonnée des étapes.
- Autorisation explicite de chaque calcul.
- Liaison entre autorisation, programme, plan et proposition.
- Copies défensives de l'état.
- Interruption terminale après échec.
- Aucune relance automatique après un résultat incertain.

États disponibles :

- ready : prêt.
- running : en cours.
- awaiting_approval : en attente d'autorisation.
- completed : terminé.
- interrupted : interrompu.

Les étapes textuelles et documentaires peuvent s'enchaîner.

Chaque calcul scientifique exige une autorisation indépendante.

Après un calcul autorisé, un nouvel appel à advance est nécessaire
pour poursuivre le programme.

### EXP 038-C — Qualification opérationnelle

Exécution d'un programme multidisciplinaire de huit étapes et
de quatre programmes négatifs de référence avec le modèle local
et les instruments scientifiques réels.

Aucun calcul scientifique n'a été remplacé par un mock.

## Résultats de qualification

| Indicateur | Résultat |
|---|---:|
| Tests logiciels permanents | 666/666 |
| Nouveaux tests EXP 038 | 32 |
| Nouveaux tests depuis v0.5.0 | 112 |
| Programmes qualifiés | 5/5 |
| Programmes multidisciplinaires terminés | 1 |
| Programmes correctement interrompus | 4 |
| Capacité maximale du plan qualifiée | 8 étapes |
| Étapes de référence traitées | 12 |
| Étapes du programme terminé | 8 |
| Inférences réelles | 23 |
| Commandes de contrôle explicites | 21 |
| Tâches scientifiques qualifiées | 6 |
| Instruments scientifiques qualifiés | 4 |
| Calculs scientifiques validés | 6 |
| Archivages scientifiques vérifiés | 6 |
| Mesures quantiques simulées | 8192 |
| Nombre maximal de qubits GHZ qualifié | 26 |

## Programme scientifique de référence

| Étape | Opération | Instrument |
|---|---|---|
| 1 | Arithmétique directe | LLM local |
| 2 | Documentation sur le plasma quarks-gluons | RAG |
| 3 | Multiplication matricielle | NumPy |
| 4 | Régression linéaire | SciPy |
| 5 | Dérivation symbolique | SymPy |
| 6 | Intégration symbolique | SymPy |
| 7 | Bell, 2 qubits, 4096 mesures | Qiskit Aer CPU |
| 8 | GHZ, 26 qubits, 4096 mesures | Qiskit Aer GPU |

La réponse arithmétique a été vérifiée comme l'entier 45.

La réponse documentaire « jet quenching » a été vérifiée
avec la référence CERN attendue.

Les six résultats scientifiques ont été vérifiés indépendamment,
ainsi que leurs archives SQLite.

## Programmes négatifs de référence

| Programme | Interruption attendue | Résultat |
|---|---|---|
| Paramètre quantique manquant | Clarification | PASS |
| Abstention documentaire | Preuves insuffisantes | PASS |
| Annulation explicite | Proposition annulée | PASS |
| Divergence de tâche prévue | Nettoyage de proposition | PASS |

Aucune étape ultérieure n'a été exécutée dans ces programmes.

## Durées observées des phases autorisées

| Tâche scientifique | Durée |
|---|---:|
| Multiplication matricielle | 58 ms |
| Régression linéaire | 325 ms |
| Dérivation symbolique | 89 ms |
| Intégration symbolique | 60 ms |
| Simulation Bell | 133 ms |
| Simulation GHZ | 822 ms |

Durée cumulée observée : 1,487 seconde.

Ces mesures individuelles incluent la validation et l'archivage.
Elles ne constituent pas des benchmarks statistiques ni des
mesures complètes de la durée d'orchestration.

## Frontières opérationnelles vérifiées

- Aucun calcul avant autorisation explicite.
- Autorisation distincte pour chaque calcul.
- Isolation des autorisations entre étapes et programmes.
- Rejet des identifiants et empreintes incorrects.
- Autorisations à usage unique.
- Blocage des réutilisations d'autorisation.
- Annulation des propositions incompatibles.
- Interruption après abstention documentaire.
- Interruption après demande de clarification.
- Protection des états terminaux.
- Intégrité SQLite et vérification des archives.
- Préservation de la base documentaire.
- Préservation des mémoires de production.
- Préservation des preuves historiques.
- Déchargement du modèle et cohérence de l'empreinte système.

## Preuves expérimentales

Rapport opérationnel :

results/exp_038_operational_validation.json

Empreinte SHA-256 :

3abbae3a6b4e0465e14a8dc34db7a76e4847a4bb3dfc50a937c5ae53ec7a590b

Protocole reproductible :

benchmarks/exp_038_operational_validation.py

## Limites

Les plans sont fournis par le code appelant de confiance
et ne sont pas générés librement par le modèle de langage.

L'état d'orchestration est conservé en mémoire.

La comparaison de l'action prévue intervient après le routage.
Une génération textuelle inattendue peut donc précéder
l'interruption, sans autoriser un calcul scientifique.

La compréhension générale des intentions, la replanification
dynamique, les dépendances entre résultats, la reprise persistante,
l'exécution concurrente et l'autonomie sans restriction
ne sont pas qualifiées.

Les autorisations ont été fournies par le protocole expérimental
après comparaison exacte des propositions de référence,
sans interface interactive d'approbation humaine.

Les expériences quantiques utilisent un simulateur,
et non un processeur quantique physique.

Le mécanisme d'autorisation repose sur un appelant de confiance.
Il ne constitue pas une authentification indépendante
ni un environnement de sécurité isolé.

Aucun nouvel instrument ni aucune dépendance n'a été introduit.

## Expérience suivante

EXP 039 — Robustesse opérationnelle.
