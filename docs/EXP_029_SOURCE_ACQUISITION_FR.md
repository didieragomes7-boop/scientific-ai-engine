# EXP 029 — Acquisition de sources scientifiques

Scientific AI Engine V0.4.0-dev

[English version](EXP_029_SOURCE_ACQUISITION.md)

## Objectif

Établir une acquisition contrôlée de connaissances
scientifiques par collections documentaires sélectionnées,
importations atomiques et recherche locale vérifiée.

Préserver les instruments scientifiques,
l'orchestration et les mémoires indépendantes.

## EXP 029-A — Contrat des collections scientifiques

Composant :

    knowledge/source_bundle.py

Collection de référence :

    examples/knowledge/scientific_foundation_001.json

Le contrat documentaire fournit :

- Collections scientifiques versionnées.
- Documents compilés immuables.
- Validation des éditeurs et domaines HTTPS.
- Refus des identifiants et URL dupliqués.
- Analyse JSON stricte.
- Empreintes de collection déterministes.
- Maximum de 32 documents par collection.
- Taille maximale sérialisée de 1 Mio.

### Politique des sources

| Éditeur | Domaine autorisé |
|---|---|
| CERN | home.cern |
| NumPy | numpy.org |
| SciPy | docs.scipy.org |
| SymPy | docs.sympy.org |
| IBM Quantum Learning | quantum.cloud.ibm.com |

La conformité à cette politique ne constitue
pas une authentification des sources.

### Collection de référence

| Éditeur | Sujet scientifique |
|---|---|
| CERN | Plasma de quarks et de gluons, jet quenching |
| IBM Quantum Learning | Intrication, états de Bell et GHZ |
| NumPy | Multiplication matricielle |
| SciPy | Régression linéaire |
| SymPy | Calcul symbolique |

La collection contient des résumés anglais
avec URL et dates de consultation déclarées.

Empreinte SHA-256 de la collection :

    e78c8fb435cc9322640535d38f0fe9727d22c548d0691b18bd29d6beb807a53e

Nouveaux tests permanents : 15.
Total des tests permanents : 401.

## EXP 029-B — Importateur atomique

Composants :

    knowledge/importer.py
    knowledge/storage.py

Méthode d'importation :

    atomic_source_bundle_v1

L'importateur valide la collection complète
avant l'ouverture de la base de destination.

Tous les documents sont traités dans une
transaction d'écriture SQLite unique.

Capacités :

- Importations atomiques des collections.
- Réimportations documentaires idempotentes.
- Préservation des documents identiques existants.
- Protection contre les conflits d'identifiants.
- Vérification avant validation de la transaction.
- Annulation sur erreur de validation ou d'écriture.
- Contrôle de la capacité du corpus recherchable.

L'interface de stockage individuelle et
le schéma SQLite existant sont préservés.

Les transactions dépassant la capacité de
1024 documents recherchables sont refusées.

### Interface Python

    from pathlib import Path
    from knowledge.source_bundle import parse_bundle
    from knowledge.storage import KnowledgeStorage
    from knowledge.importer import KnowledgeImporter

    bundle = parse_bundle(
        Path(
            "examples/knowledge/scientific_foundation_001.json"
        ).read_bytes()
    )

    storage = KnowledgeStorage("local_knowledge.db")
    receipt = KnowledgeImporter(storage).import_bundle(bundle)

Nouveaux tests permanents : 11.
Total des tests permanents : 412.

## EXP 029-C — Qualification scientifique

Protocole :

    benchmarks/exp_029_operational_validation.py

La qualification importe la collection scientifique
dans des bases SQLite temporaires isolées.

| Contrôle | Résultat observé |
|---|---:|
| Sources scientifiques représentées | 5 |
| Documents importés | 5/5 |
| Réimportations idempotentes | 5/5 |
| Intégrité documentaire | 5/5 |
| Recherches validées | 10/10 |
| Classements exacts attendus | 10/10 |
| Durée d'importation | 8.163 ms |
| Temps moyen de recherche | 0.898 ms |
| Préservation des métadonnées | PASS |
| Annulation transactionnelle | PASS |
| Détection des altérations | PASS |
| Recherche en lecture seule | PASS |
| Intégrité SQLite | PASS |
| Empreinte initiale de collection | PASS |
| Bases habituelles préservées | PASS |
| Vérification de l'empreinte système | PASS |
| Preuves expérimentales antérieures | PASS |

### Recherche transdisciplinaire

Requête :

    quantum

Classement attendu et observé :

| Éditeur | Score lexical |
|---|---:|
| IBM Quantum Learning | 9 |
| CERN | 3 |

Cette expérience démontre une recherche lexicale
entre domaines, pas un raisonnement transdisciplinaire.

## Validation logicielle

| Phase | Tests ajoutés | Total |
|---|---:|---:|
| Référence EXP 028 | - | 386 |
| EXP 029-A | 15 | 401 |
| EXP 029-B | 11 | 412 |
| EXP 029-C | 0 | 412 |

Nouveaux tests permanents : 26.
Total des ajouts depuis V0.3.0 : 85.

Les 412 tests permanents ont réussi.
La vérification des dépendances Python a réussi.

Modules enregistrés : 5.
Tâches scientifiques enregistrées : 15.
Instruments scientifiques intégrés : 4.

Aucune nouvelle dépendance externe.

## Preuves expérimentales

    results/exp_029_operational_validation.json

SHA-256 :

    57cd9fbbb8aa711d7ee36406befeb7493a7033d2082ea687e84ec056adae6ab9

## Reproductibilité

    python -m unittest discover -s tests -q
    python -m benchmarks.exp_029_operational_validation

Utiliser une copie de travail distincte sans
le rapport EXP 029 existant.

Le protocole refuse d'écraser les preuves
expérimentales précédemment enregistrées.

## Limites

- La collection contient des résumés sélectionnés,
  pas des publications scientifiques complètes.
- Le moteur ne consulte pas les sources sur Internet.
- Les métadonnées et dates restent déclaratives.
- La politique des domaines n'authentifie pas les contenus.
- Les empreintes vérifient la cohérence, pas la vérité scientifique.
- Les reçus d'importation sont retournés mais ne sont pas
  archivés dans un registre persistant des collections.
- La qualification utilise des bases temporaires.
- La mémoire documentaire habituelle reste inchangée.
- La pertinence est évaluée sur dix cas prédéfinis.
- Les performances sont des observations ponctuelles.
- Aucun modèle de langage ni recherche sémantique.

## Conclusion

EXP 029 établit l'admission contrôlée des sources,
l'importation atomique et la recherche qualifiée
sur un premier corpus scientifique sélectionné.

Prochaine expérience :

EXP 030 — Intégration des connaissances scientifiques.
