# EXP 028 — Recherche documentaire scientifique

Scientific AI Engine V0.4.0-dev

[English version](EXP_028_KNOWLEDGE_RETRIEVAL.md)

## Objectif

Implémenter une recherche documentaire déterministe
avec normalisation des requêtes, classement lexical,
provenance et contrôle d'intégrité des documents.

Préserver les instruments scientifiques, le schéma
SQLite et l'architecture des mémoires indépendantes.

## EXP 028-A — Contrat des requêtes

Composant : knowledge/query.py

Capacités :

- Requêtes documentaires structurées et immuables.
- Normalisation Unicode NFC et de la casse.
- Tokenisation des lettres et nombres Unicode.
- Préservation des accents et lettres scientifiques.
- Suppression des termes répétés.
- Modes de correspondance ALL et ANY.
- Filtrage facultatif des catégories documentaires.
- Limitation des requêtes et des résultats.

| Paramètre | Limite |
|---|---:|
| Taille de la requête | 512 octets UTF-8 |
| Termes distincts | 16 |
| Résultats par défaut | 5 |
| Résultats maximum | 20 |

Le mode ALL exige tous les termes distincts.
Le mode ANY exige au moins un terme correspondant.

Nouveaux tests permanents : 14.
Total des tests permanents : 368.

## EXP 028-B — Recherche et classement

Composant : knowledge/retrieval.py

Méthode de classement :

    lexical_coverage_weighted_v1

La recherche compare les termes normalisés complets
aux titres, contenus et institutions éditrices.

| Champ correspondant | Pondération |
|---|---:|
| Titre | 5 |
| Contenu | 3 |
| Éditeur | 1 |

Chaque terme distinct contribue une fois par champ,
indépendamment du nombre de répétitions.

Priorités du classement :

1. Nombre décroissant de termes distincts retrouvés.
2. Score lexical pondéré décroissant.
3. Identifiant documentaire croissant.

Tous les documents du corpus sont vérifiés avant
le filtrage ou le classement.

Un document corrompu provoque l'arrêt de la recherche
plutôt que la restitution silencieuse de résultats incomplets.

La recherche utilise SQLite en lecture seule,
avec une transaction de lecture cohérente.

Le schéma documentaire existant est préservé.

### Interface Python

    from knowledge.query import compile_query
    from knowledge.retrieval import KnowledgeRetriever

    query = compile_query({
        "text": "quantum entanglement",
        "match_mode": "all",
        "limit": 5
    })

    report = KnowledgeRetriever().search(query)

Les résultats contiennent les documents, les
métadonnées des sources, les empreintes, les termes
correspondants et les scores lexicaux détaillés.

Une base absente produit un résultat vide
sans créer de nouveau fichier SQLite.

Nouveaux tests permanents : 18.
Total des tests permanents : 386.

## EXP 028-C — Qualification opérationnelle

Protocole :

    benchmarks/exp_028_operational_validation.py

La qualification utilise huit documents synthétiques
et dix classements lexicaux attendus définis
indépendamment de l'algorithme.

| Contrôle | Résultat |
|---|---:|
| Documents de référence | 8 |
| Requêtes validées | 10/10 |
| Classements exacts attendus | 10/10 |
| Ordre déterministe | PASS |
| Préservation des métadonnées | PASS |
| Correspondance Unicode | PASS |
| Correspondance des termes complets | PASS |
| Absence de résultat | PASS |
| Détection des altérations | PASS |
| Recherche en lecture seule | PASS |
| Mémoires habituelles préservées | PASS |
| Vérification de l'empreinte système | PASS |
| Preuves expérimentales antérieures | PASS |

### Mesures de référence

| Cas de recherche | Temps observé |
|---|---:|
| Tous les termes | 1.184 ms |
| Au moins un terme | 0.762 ms |
| Filtrage documentaire | 0.612 ms |
| Limitation des résultats | 0.728 ms |
| Unicode | 0.833 ms |
| Mathématiques | 0.710 ms |
| Égalité de classement | 0.711 ms |
| Correspondance exacte | 0.687 ms |
| Absence de résultat | 0.667 ms |
| Physique des particules | 0.730 ms |

Temps moyen observé : 0.7624 ms.

### Qualification de la capacité documentaire

| Indicateur | Résultat observé |
|---|---:|
| Taille du corpus testé | 1024 documents |
| Documents correspondants | 1024 |
| Documents retournés | 20 |
| Durée d'importation | 3.733 s |
| Durée de recherche | 73.002 ms |
| Corpus de 1025 documents | Refusé |
| Base en dépassement préservée | PASS |

La limite de 1024 documents concerne la recherche,
pas la capacité de stockage sous-jacente.

Les mesures utilisent des documents synthétiques
courts et le matériel de référence existant.

Aucune distribution statistique des performances
ni qualification à taille documentaire maximale
n'est revendiquée.

### Pertinence documentaire

Le rapport expérimental enregistre la précision
et le rappel par rapport aux ensembles pertinents
synthétiques prédéfinis et à la limite des résultats.

Un classement exact sur ce corpus ne démontre
pas une pertinence scientifique générale.

## Validation logicielle

| Phase | Tests ajoutés | Total |
|---|---:|---:|
| Référence EXP 027 | - | 354 |
| EXP 028-A | 14 | 368 |
| EXP 028-B | 18 | 386 |
| EXP 028-C | 0 | 386 |

Nouveaux tests permanents : 32.
Total des ajouts V0.4.0 : 59 tests permanents.

Les 386 tests ont réussi.
La vérification des dépendances Python a réussi.

Modules enregistrés : 5.
Tâches scientifiques enregistrées : 15.
Instruments scientifiques intégrés : 4.

Aucune nouvelle dépendance externe.

## Preuves expérimentales

    results/exp_028_operational_validation.json

SHA-256 :

    a6944d834c47cc18dd498a18307cc998a990048958b6f7463e1308d1bb22f476

## Reproductibilité

    python -m unittest discover -s tests -q
    python -m benchmarks.exp_028_operational_validation

Utiliser une copie de travail distincte sans
le rapport EXP 028 existant.

Le protocole refuse d'écraser les preuves
expérimentales précédemment enregistrées.

## Limites

- Tous les documents de qualification sont synthétiques.
- Aucune source externe authentifiée.
- Le score lexical ne mesure pas la vérité scientifique.
- Aucune compréhension sémantique ni gestion des synonymes.
- Aucun embedding ni base vectorielle.
- Aucun index de recherche spécialisé.
- Les accents sont conservés et leurs variantes peuvent différer.
- La normalisation de la casse peut fusionner certains symboles scientifiques.
- Les opérateurs mathématiques isolés ne sont pas recherchables.
- Les corpus dépassant 1024 documents sont refusés.
- Performances à taille documentaire maximale non qualifiées.
- Les métadonnées des sources restent déclaratives.
- Aucun modèle de langage ni réponse scientifique générée.

## Conclusion

EXP 028 établit une recherche locale contrôlée,
fondation de la future intégration des connaissances
dans le moteur scientifique.

Prochaine expérience :

EXP 029 — Acquisition de sources scientifiques.
