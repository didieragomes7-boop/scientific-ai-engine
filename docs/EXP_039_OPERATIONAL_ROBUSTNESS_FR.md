# EXP 039 — Robustesse opérationnelle

## Statut

Qualification opérationnelle : VALIDÉE.

Branche de développement : development/v1.0.0.
Version stable de référence : v0.5.0.
Expérience précédente : EXP 038.

## Objectif

Renforcer le cycle de vie des propositions, la classification
des défaillances et l'interruption contrôlée des programmes.

Préserver les frontières d'autorisation existantes et empêcher
les relances automatiques après un échec ou un résultat incertain.

## EXP 039-A — Cycle de vie des propositions

Vérification de l'état de référence des propositions entre
le contrôleur, la session, le moteur d'intention et l'orchestrateur.

Fonctions :

- Durée de validité existante de 300 secondes.
- Expiration fondée sur une horloge monotone.
- Réconciliation des propositions obsolètes.
- Rejet des autorisations expirées.
- Préservation des propositions lorsque la session est occupée.
- Mise en quarantaine des états incohérents ou incertains.
- Aucune relance automatique.

Ajout de 12 tests permanents.

## EXP 039-B — Gestion des défaillances

Introduction d'une classification structurée des échecs :

- Proposition indisponible.
- Défaillance avant exécution.
- Échec du calcul scientifique.
- Échec d'archivage.
- Enregistrement scientifique invalide.
- Exception d'exécution.
- Résultat incertain.

Les défaillances confirmées avant calcul sont distinguées
des échecs survenus après déclenchement.

Les rapports contradictoires ou incomplets exigent
une vérification manuelle.

Les rapports de réussite sont contrôlés selon l'identifiant
et l'empreinte de la proposition, la validation scientifique
et le justificatif d'archivage.

Ajout de 14 tests permanents.

## EXP 039-C — Qualification opérationnelle

Le modèle de langage local a réellement produit les propositions
scientifiques à partir des questions précédemment qualifiées.

Les défaillances ont été injectées à des frontières logicielles
contrôlées. Les calculs scientifiques étaient réels.

| Indicateur | Résultat |
|---|---:|
| Tests permanents | 692/692 |
| Nouveaux tests | 26 |
| Nouveaux tests depuis v0.5.0 | 138 |
| Programmes qualifiés | 9/9 |
| Programmes correctement interrompus | 8 |
| Nouveaux programmes fonctionnels terminés | 1 |
| Appels au client de génération | 17 |
| Inférences réelles | 16 |
| Défaillances de transport injectées | 1 |
| Commandes de contrôle explicites | 16 |
| Calculs scientifiques réels | 3 |
| Archivages scientifiques vérifiés | 2 |
| Mesures quantiques simulées | 4096 |
| Capacité GHZ qualifiée | 26 qubits |
| Relances automatiques | 0 |

## Qualification des défaillances

| Scénario | Calculs | Archives | Résultat |
|---|---:|---:|---|
| Autorisation expirée | 0 | 0 | PASS |
| RAM insuffisante | 0 | 0 | PASS |
| Modèle résident | 0 | 0 | PASS |
| Verrou d'inférence occupé | 0 | 0 | PASS |
| Sonde de ressources indisponible | 0 | 0 | PASS |
| Transport du modèle indisponible | 0 | 0 | PASS |
| Échec d'archivage SQLite | 1 | 0 | PASS |
| Rapport d'exécution contradictoire | 1 | 1 | PASS |
| Nouveau programme GHZ fonctionnel | 1 | 1 | PASS |

L'échec d'archivage a été injecté après un calcul réel.
Le résultat scientifique a été vérifié indépendamment.

Le rapport contradictoire a été injecté après un calcul
et un archivage réussis.

La vérification indépendante de l'archive a confirmé
le résultat réel, tandis que l'orchestrateur a correctement
interrompu le programme et demandé un contrôle manuel.

Un nouveau programme GHZ a ensuite réussi.

Il s'agit d'un nouveau programme, et non d'une relance
automatique ou d'une reprise persistante.

## Protections vérifiées

- Expiration et cohérence des propositions.
- Blocage des réutilisations d'autorisation.
- Absence de calcul lors des échecs confirmés avant exécution.
- Contrôle manuel après un résultat incertain.
- Protection des états terminaux.
- Vérification des archives scientifiques.
- Intégrité SQLite.
- Déchargement du modèle.
- Préservation des mémoires de production.
- Préservation des preuves historiques.
- Préservation des empreintes du code qualifié.

## Preuves expérimentales

results/exp_039_operational_validation.json

Empreinte SHA-256 :

a41bb44c14a2f0bdfa2e9859347bba2015eb5976410501d41c9f4985b545f2c7

Protocole reproductible :

benchmarks/exp_039_operational_validation.py

## Limites

La qualification repose sur des défaillances injectées,
sans saturation physique des ressources ni corruption SQLite.

L'expiration est contrôlée lors des opérations,
sans surveillance permanente en arrière-plan.

L'orchestration demeure locale au processus et en mémoire.
La reprise persistante et l'exécution concurrente
ne sont pas qualifiées.

La classification des défaillances repose sur les rapports
des contrôleurs de confiance, et non sur une attestation
matérielle indépendante.

Les autorisations expérimentales proviennent du code appelant,
sans interface interactive d'approbation humaine.

Les expériences quantiques utilisent un simulateur,
et non un processeur quantique physique.

Aucun nouvel instrument, prompt ou dépendance n'a été introduit.

## Expérience suivante

EXP 040 — Qualification globale V1.0.
