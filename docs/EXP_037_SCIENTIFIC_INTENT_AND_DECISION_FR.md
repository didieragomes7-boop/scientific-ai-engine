# EXP 037 — Intention et décision scientifiques

## Statut

Qualification opérationnelle : VALIDÉE.

Branche de développement : development/v1.0.0.

Version stable de référence : v0.5.0.

Expérience précédente : EXP 036.

## Objectif

Introduire une classification contrôlée des intentions scientifiques
et leur transmission vers l'interface scientifique unifiée.

Le modèle de langage sélectionne une action candidate. Le logiciel
déterministe valide sa sortie, applique des politiques décisionnelles
bornées et conserve les exigences d'autorisation explicite.

## Architecture

- IntentDecision : contrat immuable et empreinte de décision.
- ScientificIntentEngine : classification et routage contrôlés.
- ScientificSession : interface scientifique unifiée.
- ControlledScientificTools : validation des propositions et autorisation.
- Résolveur documentaire : résolution lexicale bornée.
- Contrôle quantique : détection du nombre explicite de mesures.

Actions d'intention disponibles :

1. generate : réponse directe.
2. rag : recherche et réponse documentaires.
3. propose : proposition de calcul scientifique.
4. clarify : demande de clarification.

Execute et discard restent des opérations explicites réservées
au code appelant de confiance.

Le modèle ne peut pas autoriser seul une exécution scientifique.

## Développement expérimental

| Étape | Résultat |
|---|---|
| 037-A | Contrat d'intention |
| 037-B | Classification et contrôleur décisionnel |
| C.1 | Correction du contrat de classification |
| C.2 | Correction du typage numérique |
| C.3 | Séparation documentaire et computationnelle |
| C.4 | Précision documentaire et quantique |
| C.5 | Résolution documentaire bornée |
| C.6 | Politique déterministe et découverte lexicale |
| C.6.1 | Correction de la ponctuation et qualification |

Les classifications précédemment incorrectes sont conservées
comme preuves diagnostiques, et non comme résultats réussis.

Le prompt de classification restaure la configuration de 1834 octets.
Le prompt de réponse directe utilise 404 octets.

## Qualification finale

| Indicateur | Résultat |
|---|---:|
| Tests logiciels permanents | 634/634 |
| Nouveaux tests EXP 037 | 52 |
| Nouveaux tests depuis v0.5.0 | 80 |
| Actions d'intention | 4/4 |
| Accord brut action/tâche du modèle | 11/12 |
| Préqualification effective | 12/12 |
| Cas opérationnels de référence | 12/12 |
| Inférences de préqualification | 12 |
| Inférences opérationnelles finales | 22 |
| Requêtes de contrôle explicites | 16/16 |
| Tâches scientifiques | 6/6 |
| Instruments scientifiques | 4/4 |
| Exécutions scientifiques validées | 6/6 |
| Archivages scientifiques vérifiés | 6/6 |
| Mesures quantiques simulées | 8192 |
| Nombre maximal de qubits GHZ qualifié | 26 |

Les inférences de préqualification et de qualification finale
sont comptabilisées séparément.

Les inférences diagnostiques précédentes ne sont pas incluses
dans ces deux totaux.

Une décision quantique incorrecte a été corrigée par la politique
déterministe. Deux recherches documentaires ont nécessité une
résolution lexicale.

La décision originale du modèle et la décision effective du moteur
conservent des empreintes distinctes.

## Instruments scientifiques

| Tâche | Instrument | Phase autorisée |
|---|---|---:|
| Multiplication matricielle | NumPy | 59 ms |
| Régression linéaire | SciPy | 317 ms |
| Dérivation symbolique | SymPy | 78 ms |
| Intégration symbolique | SymPy | 58 ms |
| État de Bell | Qiskit Aer CPU | 157 ms |
| État GHZ | Qiskit Aer GPU | 814 ms |

Ces durées correspondent à des observations individuelles de la phase
autorisée, incluant validation et archivage. Elles ne constituent
pas des benchmarks statistiques.

## Qualification documentaire

La référence CERN sur le plasma quarks-gluons a été retrouvée
après résolution bornée des requêtes documentaires.

La réponse documentée était « jet quenching ».

Le moteur s'est abstenu lorsque le nombre exact d'expériences
n'était pas indiqué dans le document.

Le mode final de recherche reste ALL.

## Contrôles opérationnels

Contrôles vérifiés :

- Validation stricte des sorties du modèle.
- Empreintes des décisions et des requêtes.
- Cohérence de la tâche scientifique.
- Autorisation explicite.
- Rejet des identifiants et empreintes incorrects.
- Blocage des réutilisations d'autorisation.
- Protection des propositions en attente.
- Annulation des propositions.
- Intégrité SQLite et vérification des archives.
- Déchargement du modèle local.
- Préservation des mémoires de production.
- Préservation des preuves historiques.

L'annulation des propositions incohérentes et la mise en quarantaine
ont été couvertes par les tests logiciels.

Aucune divergence réelle de tâche n'a été observée lors de la
qualification opérationnelle finale réussie.

## Preuves expérimentales

Rapport opérationnel :

results/exp_037_operational_validation.json

Empreinte SHA-256 :

b3d099263945fb7c91415de6332d0ea6b06434a8d3fa14a75ff30eb66ceb557f

Rapports diagnostiques :

results/exp_037_diagnostics/

Protocole expérimental :

benchmarks/exp_037_operational_validation.py

## Limites

La qualification est limitée aux cas de référence testés
et à la configuration matérielle et logicielle de référence.

Le contrôle des mesures reconnaît des formulations numériques
courantes, sans constituer un analyseur sémantique universel.

La résolution lexicale ne garantit pas la pertinence sémantique.

Deux décisions du même modèle ne constituent pas un consensus
entre modèles indépendants.

Les autorisations expérimentales sont établies à partir de références
contrôlées, sans interface d'approbation humaine interactive.

L'autonomie sans restriction, les processeurs quantiques physiques,
la compréhension générale des intentions et les exécutions concurrentes
n'ont pas été qualifiés.

Aucun nouvel instrument ni aucune dépendance n'a été introduit.

## Expérience suivante

EXP 038 — Orchestration semi-autonome.
