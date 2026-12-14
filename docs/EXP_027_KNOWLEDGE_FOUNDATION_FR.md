# EXP 027 — Fondations des connaissances scientifiques

Scientific AI Engine V0.4.0-dev

[English version](EXP_027_KNOWLEDGE_FOUNDATION.md)

## Objectif

Établir une mémoire scientifique indépendante
avec documents structurés, provenance des sources,
vérification d'intégrité et persistance locale.

## EXP 027-A — Contrat documentaire

Composant : knowledge/document.py

- Documents scientifiques immuables.
- Schéma documentaire versionné.
- Titre, institution éditrice et URL HTTPS.
- Dates de publication et de consultation.
- Catégories de contenu : résumé et extrait.
- Taille maximale du contenu : 64 Kio.
- Empreintes SHA-256 déterministes.

Validation : 14 nouveaux tests.

## EXP 027-B — Stockage des connaissances

Composant : knowledge/storage.py

- Base SQLite indépendante.
- Persistance transactionnelle.
- Sérialisation JSON canonique.
- Importations idempotentes.
- Protection contre les conflits d'identifiants.
- Récupération documentaire en lecture seule.
- Vérification des empreintes à la récupération.
- Détection des modifications incohérentes.

Validation : 13 nouveaux tests.

## Architecture des trois mémoires

| Base | Responsabilité |
|---|---|
| scientific_memory.db | Expériences et workflows |
| performance_memory.db | Performances computationnelles |
| scientific_knowledge.db | Documents scientifiques |

## EXP 027-C — Qualification opérationnelle

| Contrôle | Résultat |
|---|---:|
| Documents enregistrés | 4/4 |
| Documents récupérés | 4/4 |
| Réimportations idempotentes | 4/4 |
| Détection des altérations | 2/2 |
| Protection contre les conflits | PASS |
| Préservation Unicode | PASS |
| Révisions documentaires distinctes | PASS |
| Isolation des trois mémoires | PASS |
| Workflow scientifique | 3/3 |
| Profils de performance | 3 |
| Entrées de performance | 28 |
| GHZ 26 qubits GPU, 4096 tirs | PASS |
| Bases habituelles préservées | PASS |
| Vérification de l'empreinte système | PASS |
| Preuves expérimentales antérieures | PASS |

## Validation logicielle

- Référence précédente : 327 tests.
- Nouveaux tests permanents : 27.
- Total des tests permanents : 354/354.
- Modules enregistrés : 5.
- Tâches enregistrées : 15.
- Instruments scientifiques intégrés : 4.
- Nouvelles dépendances externes : aucune.

## Preuves expérimentales

    results/exp_027_operational_validation.json

SHA-256 :

    e0495b900fa350a5fd13aef25f5309494623b8d0257efcdcd3e1fa2f0f2453dc

## Reproductibilité

    python -m unittest discover -s tests -q
    python -m benchmarks.exp_027_operational_validation

Exécuter la qualification dans une copie de travail
distincte sans le rapport EXP 027 existant.

## Limites

Tous les documents de qualification sont synthétiques.
Aucune source scientifique externe n'est authentifiée.

Les métadonnées déclarées ne prouvent pas l'authenticité.
Les empreintes ne garantissent pas la vérité scientifique
et ne protègent pas contre un remplacement coordonné
des documents et de leurs empreintes.

La récupération utilise actuellement les identifiants.
Les révisions nécessitent des identifiants distincts.

La recherche textuelle, la recherche sémantique,
l'acquisition externe et les modèles de langage
ne sont pas encore intégrés.

## Prochaine expérience

EXP 028 — Recherche documentaire scientifique.
