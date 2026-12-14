# EXP 030 — Intégration des connaissances scientifiques

Scientific AI Engine V0.4.0-dev

[English version](EXP_030_KNOWLEDGE_INTEGRATION.md)

## Objectif

Intégrer la recherche documentaire déterministe
aux calculs scientifiques validés.

Maintenir une séparation entre le contexte
documentaire, les résultats et leur validation.

Préserver le moteur scientifique existant,
ses instruments et ses mémoires.

## EXP 030-A — Contrat du contexte scientifique

Composant :

    knowledge/context.py

Méthode d'association :

    task_context_mapping_v1

Le contrat fournit des requêtes immuables,
des contrôles de cohérence du catalogue et
des associations documentaires déterministes.

| Tâche scientifique | Instrument | Requête documentaire |
|---|---|---|
| bell_state | Qiskit Aer | bell states |
| ghz | Qiskit Aer | ghz state |
| matrix_multiply | NumPy | matrix multiplication |
| linear_regression | SciPy | linear regression |
| symbolic_differentiate | SymPy | symbolic differentiation |
| symbolic_integrate | SymPy | symbolic integration |

Six tâches enregistrées disposent d'un contexte.

La recherche utilise le mode ALL, la catégorie
documentation et trois références par défaut.

Limite maximale : cinq références.

Rôle des références :

    background_only

La planification du contexte ne déclenche
ni recherche, ni calcul, ni écriture en base.

Nouveaux tests permanents : 12.
Total des tests permanents : 424.

## EXP 030-B — Exécution scientifique contextualisée

Composant :

    knowledge/integration.py

Méthode d'intégration :

    contextual_scientific_execution_v1

La couche d'intégration compose le moteur
ScientificEngine et le moteur documentaire
KnowledgeRetriever existants.

La recherche documentaire précède le calcul.

Les références ne modifient jamais les paramètres
et ne remplacent pas la validation scientifique.

| Situation | Statut intégré |
|---|---|
| Calcul valide et persistance réussie | success |
| Absence de référence | context_unavailable |
| Échec de calcul ou de validation | calculation_failed |
| Échec de persistance scientifique | persistence_failed |

Une corruption documentaire provoque une
erreur avant le déclenchement du calcul.

Les options inconnues et les contextes
non pris en charge sont refusés.

L'interface scientifique habituelle reste
utilisable sans contexte documentaire.

### Interface Python

    from core.engine import ScientificEngine
    from knowledge.context import compile_context
    from knowledge.retrieval import KnowledgeRetriever
    from knowledge.integration import ContextualScientificEngine

    engine = ScientificEngine()
    retriever = KnowledgeRetriever()

    integration = ContextualScientificEngine(
        engine, retriever
    )

    report = integration.execute(
        compile_context({"task": "bell_state"}),
        device="CPU",
        qubits=2,
        shots=4096
    )

La base documentaire sélectionnée doit contenir
les références nécessaires au contexte.

Nouveaux tests permanents : 11.
Total des tests permanents : 435.

## EXP 030-C — Qualification intégrée

Protocole :

    benchmarks/exp_030_operational_validation.py

L'expérience initialise une base documentaire
temporaire avec cinq résumés scientifiques
et une mémoire scientifique temporaire distincte.

### Mesures d'exécution observées

| Tâche | Instrument | Périphérique | Durée |
|---|---|---|---:|
| matrix_multiply | NumPy | CPU | 4.916 ms |
| linear_regression | SciPy | CPU | 346.727 ms |
| symbolic_differentiate | SymPy | CPU | 35.225 ms |
| symbolic_integrate | SymPy | CPU | 6.066 ms |
| bell_state | Qiskit Aer | CPU | 86.833 ms |
| ghz | Qiskit Aer | GPU | 1060.797 ms |

Durée cumulée observée : 1540.564 ms.

Ces mesures ponctuelles incluent la recherche
documentaire et l'exécution scientifique.
Elles ne constituent pas des benchmarks
isolés des instruments.

### Résultats scientifiques

- Produit matriciel : [[19, 22], [43, 50]].
- Régression : pente 2.2, ordonnée à l'origine 0.6.
- Coefficient de détermination : 0.968.
- Dérivée exacte : 2 + 6x.
- Primitive exacte : x + x^2/2 + x^3/3, avec C = 0.
- Bell : 2 qubits, 4096 tirs sur CPU.
- GHZ : 26 qubits, 4096 tirs sur GPU.

### Bilan de qualification

| Contrôle | Résultat observé |
|---|---:|
| Calculs contextualisés | 6/6 |
| Instruments qualifiés | 4/4 |
| Résultats scientifiques attendus | 6/6 |
| Validation indépendante | 6/6 |
| Intégrité documentaire | 6/6 |
| Archives scientifiques vérifiées | 7/7 |
| Mesures quantiques simulées | 8192 |
| Maximum de qubits simulés | 26 |
| Situations d'échec contrôlées | 3/3 |
| Intégrité SQLite | PASS |
| Mémoire documentaire en lecture seule | PASS |
| Mémoires habituelles préservées | PASS |
| Empreinte système vérifiée | PASS |
| Preuves expérimentales préservées | PASS |

L'absence de contexte et la corruption documentaire
sont bloquées sans créer de trace de calcul.

Des dimensions matricielles incompatibles
produisent une erreur scientifique archivée.

La mémoire scientifique temporaire contient
six expériences réussies et une expérience échouée.

## Validation logicielle

| Phase | Tests ajoutés | Total |
|---|---:|---:|
| Référence EXP 029 | - | 412 |
| EXP 030-A | 12 | 424 |
| EXP 030-B | 11 | 435 |
| EXP 030-C | 0 | 435 |

Nouveaux tests permanents : 23.
Ajouts depuis V0.3.0 : 108.

Les 435 tests permanents ont réussi.
La vérification des dépendances Python a réussi.

Modules enregistrés : 5.
Tâches enregistrées : 15.
Tâches contextualisées : 6.
Instruments scientifiques intégrés : 4.

Aucune nouvelle dépendance externe.

## Preuves expérimentales

    results/exp_030_operational_validation.json

SHA-256 :

    66bd3957e3af35e63f7dbfca1b83536692c6ed953de542f5baf57f06917a4378

## Reproductibilité

    python -m unittest discover -s tests -q
    python -m benchmarks.exp_030_operational_validation

Utiliser une copie de travail distincte sans
le rapport de qualification EXP 030 existant.

L'exécution GPU nécessite la configuration
26 qubits précédemment qualifiée.

Les preuves expérimentales ne sont pas écrasées.

## Limites

- Six tâches sur quinze disposent d'un contexte.
- La recherche documentaire reste lexicale.
- Les références sont des résumés de contexte.
- Le moteur n'authentifie pas les sources externes.
- Les références ne prouvent pas la validité du calcul.
- Les rapports combinés sont retournés mais
  ne sont pas automatiquement archivés.
- Le rapport JSON expérimental conserve les rapports intégrés.
- Les calculs conservent leur persistance indépendante.
- Les bases de qualification sont temporaires.
- La mémoire documentaire habituelle reste inchangée.
- L'exécution quantique est une simulation classique.
- Les corrélations en base Z ne certifient pas seules l'intrication.
- Aucun LLM ni raisonnement scientifique autonome.

## Conclusion

EXP 030 établit une interface déterministe
associant connaissances scientifiques,
calculs validés et références traçables.

Prochaine étape :

Publication stable du Scientific AI Engine V0.4.0.
