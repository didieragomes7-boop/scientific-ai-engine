# EXP 036 — Interface scientifique unifiée

Scientific AI Engine V1.0-dev

Auteur : Didier Alves Gomes

[English version](EXP_036_UNIFIED_SCIENTIFIC_INTERFACE.md)

## Objectif

Unifier l'inférence locale, la recherche documentaire
et l'exécution scientifique contrôlée derrière
un contrat versionné et une interface de session commune.

Les algorithmes scientifiques qualifiés dans
la V0.5.0 restent inchangés.

## EXP 036-A — Contrat unifié des requêtes

Implémentation :

    core/session_contract.py

L'enveloppe commune contient :

- Une version de schéma.
- Une action explicite.
- Des paramètres validés selon l'action.

Actions disponibles :

| Action | Fonction |
|---|---|
| generate | Inférence locale structurée |
| rag | Recherche documentaire scientifique |
| propose | Proposition d'un calcul scientifique |
| execute | Exécution sous autorisation explicite |
| discard | Annulation d'une proposition en attente |

Les requêtes sont immuables, sérialisées sous forme
canonique et identifiées par une empreinte SHA-256.

Le contrat réutilise les validateurs existants
du LLM, du RAG et des propositions scientifiques.

L'exécution exige une approbation booléenne explicite,
un identifiant et une empreinte de proposition.

L'empreinte de requête ne remplace pas
l'empreinte d'autorisation scientifique.

Treize tests permanents sont introduits.

## EXP 036-B — Contrôleur de session scientifique

Implémentation :

    core/scientific_session.py

ScientificSession fournit une interface de distribution
commune pour les cinq actions.

Un LocalLLMClient partagé relie l'inférence directe,
ScientificRAGEngine et ControlledScientificTools.

Le contrôleur préserve les rapports délégués,
les validations scientifiques, les contrôles
de ressources et les règles d'autorisation existantes.

Chaque session conserve ses propres propositions
scientifiques en attente.

Un verrou non bloquant empêche le chevauchement
des requêtes dans une même instance.

Les exceptions imprévues sont propagées sans
tentative automatique de réexécution.

Quinze tests permanents supplémentaires sont introduits.

Total après EXP 036-B : 582 tests permanents.

## EXP 036-C — Qualification opérationnelle

Le protocole utilise de véritables inférences locales
et de véritables calculs scientifiques.

Des observateurs logiciels comptabilisent les appels
sans remplacer l'inférence ni les calculs.

Les bases scientifiques et documentaires sont
isolées dans des répertoires temporaires.

Configuration de référence :

- Python 3.12.3.
- Ubuntu sous WSL2.
- NVIDIA GeForce RTX 3060 Ti.
- Ollama 0.17.7.
- qwen3:4b-instruct-2507-q4_K_M.
- Cinq documents scientifiques sélectionnés.

### Interactions de session

| Action | Interactions |
|---|---:|
| generate | 1 |
| propose | 9 |
| execute | 16 |
| rag | 3 |
| discard | 2 |
| Total | 31 |

Treize interactions sont correctement bloquées.

Onze inférences réelles sont effectuées.

Six calculs scientifiques sont autorisés,
exécutés, vérifiés indépendamment et relus
depuis la mémoire scientifique temporaire.

### Résultats et performances

| Tâche | Sélection (s) | Exécution (ms) |
|---|---:|---:|
| Multiplication matricielle | 4.160 | 65 |
| Régression linéaire | 4.527 | 348 |
| Dérivation symbolique | 4.187 | 76 |
| Intégration symbolique | 4.161 | 82 |
| Etat de Bell, CPU | 4.233 | 136 |
| GHZ 26 qubits, GPU | 3.945 | 792 |

Les durées sont les observations arrondies du terminal.

Inférence directe : 5.030 secondes.

RAG multisource : 3.950 secondes.

Réponse documentaire obtenue :

    Bell states; jet quenching

Les deux références sont vérifiées contre
les enregistrements documentaires locaux.

### Frontières contrôlées

- Exécution intersession bloquée.
- Nouvelle proposition bloquée si une autre est en attente.
- Identifiant de proposition incorrect bloqué.
- Empreinte incorrecte bloquée.
- Réutilisation d'une autorisation bloquée.
- Exécution d'une proposition annulée impossible.
- Opération scientifique hors catalogue refusée.
- Insuffisance documentaire reconnue.
- Contexte documentaire absent bloqué avant inférence.
- Proposition préservée pendant une recherche RAG.

## Synthèse de qualification

| Indicateur | Résultat |
|---|---:|
| Tests logiciels permanents | 582/582 |
| Nouveaux tests permanents | 28 |
| Actions de session unifiées | 5/5 |
| Interactions de session | 31/31 |
| Inférences réelles | 11/11 |
| Tâches scientifiques pilotables | 6/6 |
| Instruments scientifiques | 4/4 |
| Exécutions scientifiques | 6/6 |
| Archives scientifiques | 6/6 |
| Mesures quantiques | 8192 |
| Capacité GHZ maximale qualifiée | 26 qubits |
| Intégrité SQLite | PASS |
| Client local partagé | PASS |
| Isolation des propositions | PASS |
| Empreintes des requêtes | PASS |
| Préservation des mémoires | PASS |
| Préservation des preuves | PASS |
| Déchargement du modèle | PASS |
| Nouvelles dépendances | 0 |

## Preuves expérimentales

Rapport :

    results/exp_036_operational_validation.json

SHA-256 :

    372bf8ac469663e449726e9b55e592b0d1fb73e66fd9abd25ec8c77c1a09a9d1

Version stable de référence :

    v0.5.0
    d4f342ec4625c1c035e59908178c455abf90493a

## Reproductibilité

Tests logiciels permanents :

    python -m unittest discover -s tests -q

Qualification opérationnelle :

    python -u -m benchmarks.exp_036_operational_validation

Utiliser une copie de travail distincte sur la
configuration qualifiée, sans rapport EXP 036 existant.

Les preuves expérimentales précédentes doivent
rester intactes.

## Limites

- L'action reste explicitement sélectionnée par l'appelant.
- La reconnaissance automatique des intentions reste à intégrer.
- La compréhension générale du LLM n'est pas certifiée.
- L'isolation des propositions ne constitue pas une authentification.
- Le verrou de session est propre à une instance Python.
- Les composants partagés sont qualifiés séquentiellement.
- Les autorisations proviennent de références expérimentales.
- L'approbation humaine interactive reste à qualifier.
- Aucune récupération persistante des sessions n'est implémentée.
- Aucun processeur quantique physique n'est utilisé.
- Les mesures en base Z seules ne certifient pas l'intrication.
- Aucune autonomie scientifique sans restriction.

## Conclusion

Les contrats de requête et les interfaces scientifiques
de session sont qualifiés opérationnellement, sans
modification des algorithmes de référence V0.5.0.

Prochaine expérience : EXP 037,
gestion des intentions et décisions scientifiques.
