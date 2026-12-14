# EXP 035 — Qualification intégrée de l'intelligence locale

Scientific AI Engine V0.5.0-dev

[English version](EXP_035_LOCAL_INTELLIGENCE_QUALIFICATION.md)

## Objectif

Qualifier ensemble l'intelligence locale, la recherche
documentaire, la sélection des instruments, les
autorisations, l'exécution scientifique et la mémoire
dans une même session expérimentale séquentielle.

La session utilise un LocalLLMClient partagé et une
instance de ControlledScientificTools.

Aucun nouvel instrument ni dépendance Python
n'est introduit.

## Configuration de référence

- GPU : NVIDIA GeForce RTX 3060 Ti.
- Runtime : Ollama 0.17.7.
- Modèle : qwen3:4b-instruct-2507-q4_K_M.
- Contexte demandé au modèle : 4096 tokens.
- Corpus scientifique : cinq résumés sélectionnés.
- Instruments : Qiskit Aer, NumPy, SciPy et SymPy.

## EXP 035-A — Qualification intégrée initiale

La première tentative valide l'inférence directe,
le RAG multisource, quatre calculs scientifiques
et la relecture de leurs archives.

Le dernier test de demande incomplète échoue :
le modèle propose une simulation GHZ sans
l'argument obligatoire shots.

Le validateur d'arguments rejette cette proposition.

Aucune exécution scientifique n'est autorisée
pour cette demande.

Le rapport de qualification n'est pas créé.

## EXP 035-A.1 — Gestion des paramètres manquants

Le prompt de sélection est renforcé avec :

- Une exigence explicite de tous les arguments obligatoires.
- L'interdiction d'inventer un nombre de mesures manquant.
- Un exemple de demande incomplète concernant un état de Bell.

Deux tests permanents de non-régression sont ajoutés.

La demande GHZ initialement défaillante est requalifiée :

    {"status":"unsupported","reason":"Missing required shot count."}

Toutefois, la qualification complète révèle ensuite
une erreur de sélection symbolique.

## EXP 035-A.2 — Diagnostic de la régression symbolique

Le protocole de diagnostic révèle la divergence exacte.

Tâche attendue :

    symbolic_differentiate

Tâche proposée :

    symbolic_integrate

Les coefficients du polynôme sont corrects :

    [2, -3, 4, 1]

La proposition est structurellement valide, mais ne
correspond pas à l'opération mathématique demandée.

La comparaison à la référence expérimentale la rejette.
Aucun calcul symbolique n'est autorisé.

Des diagnostics détaillés sont ajoutés au protocole
opérationnel EXP 035.

## EXP 035-A.3 — Correction de l'intention symbolique

Le prompt est renforcé avec des distinctions explicites
en français et en anglais entre dérivation et intégration.

Deux nouveaux tests permanents sont ajoutés :

- Vérifier les instructions de distinction symbolique.
- Vérifier qu'une empreinte de proposition différente
  ne permet pas d'autoriser l'erreur observée.

Les validateurs d'arguments, les autorisations et les
critères scientifiques restent inchangés.

Le prompt système final occupe 2022 octets UTF-8
sur les 2048 autorisés.

### Qualification réelle de non-régression

| Cas | Résultat |
|---|---|
| Dérivation symbolique | PASS |
| Intégration symbolique | PASS |
| Sélection de l'état de Bell | PASS |
| Nombre de mesures manquant | PASS |
| Calcul de valeurs propres hors catalogue | PASS |

Les cinq sélections réelles sont validées.

Aucun calcul scientifique n'est effectué pendant
cette qualification de non-régression.

Ces cinq contrôles sont distincts des huit inférences
du rapport intégré final.

## Qualification intégrée finale

### Inférence directe

Le modèle retourne :

    {"answer":45}

Durée : 3.601 secondes.

### RAG scientifique multisource

Le système retrouve deux documents sélectionnés,
attribués à IBM Quantum Learning et au CERN.

Réponse obtenue :

    Bell states; jet quenching

Les deux références sont résolues et contrôlées contre
les enregistrements documentaires locaux.

Durée : 3.984 secondes.

L'inférence documentaire est effectuée pendant
qu'une proposition matricielle est en attente.

La proposition reste intacte. Aucun calcul n'est
déclenché avant autorisation.

### Résultats des exécutions scientifiques

| Tâche | Sélection (s) | Exécution contrôlée (ms) |
|---|---:|---:|
| Multiplication matricielle | 4.185 | 57.617 |
| Régression linéaire | 4.148 | 312.947 |
| Dérivation symbolique | 4.086 | 79.078 |
| GHZ 26 qubits, GPU | 4.145 | 780.937 |

Durée cumulée des sélections : 16.564 secondes.

Durée moyenne de sélection : 4.141 secondes.

Durée cumulée des exécutions contrôlées : 1230.579 ms.

Les valeurs sont calculées à partir des mesures
expérimentales affichées et arrondies.

### Résultats de référence indépendants

Multiplication matricielle :

    [[7, -1], [3, 15]]

Régression linéaire :

    pente = 3.2
    intercept = 1.7
    somme des carrés des résidus = 1.8
    R-carre = 1 - 1.8/53

Dérivation symbolique :

    d/dx (2 - 3x + 4x^2 + x^3)
    = -3 + 8x + 3x^2

Simulation quantique :

    Etat GHZ
    26 qubits
    GPU
    double précision
    4096 mesures

La simulation GHZ passe les contrôles scientifiques
indépendants et les vérifications de référence.

### Autorisations et mémoire

Chaque calcul est autorisé uniquement après
correspondance exacte avec l'empreinte de la
référence expérimentale prédéfinie.

L'absence d'autorisation, les empreintes incorrectes
et la réutilisation des autorisations sont bloquées.

Quatre enregistrements scientifiques sont stockés
et relus dans une base SQLite temporaire isolée.

La base documentaire temporaire reste inchangée.

Les deux bases passent les contrôles d'intégrité SQLite.

### Refus et abstention

- Insuffisance documentaire : correctement identifiée.
- Nombre de mesures absent : correctement identifié.
- Contexte documentaire absent : bloqué avant génération.

## Synthèse de qualification

| Contrôle | Résultat |
|---|---:|
| Tests logiciels permanents | 554/554 |
| Nouveaux tests permanents | 4 |
| Sélections réelles de non-régression distinctes | 5/5 |
| Inférences intégrées finales | 8/8 |
| Instruments scientifiques | 4/4 |
| Exécutions scientifiques | 4/4 |
| Nouvelles références computationnelles | 3/3 |
| Relecture des archives scientifiques | 4/4 |
| Corpus scientifique | 5 documents |
| RAG multisource | PASS |
| RAG pendant une proposition en attente | PASS |
| Autorisation à usage unique | PASS |
| Mesures quantiques | 4096 |
| Capacité GHZ maximale qualifiée | 26 qubits |
| Client LLM partagé | PASS |
| Déchargement du modèle | PASS |
| Mémoires habituelles préservées | PASS |
| Preuves précédentes préservées | PASS |
| Empreinte système | PASS |
| Nouvelles dépendances Python | 0 |

## Preuves expérimentales

Rapport final :

    results/exp_035_operational_validation.json

SHA-256 :

    6c30b37b7ef54dee6084f7ca97e60ef222cbdb85823414be93d70ab766f33333

Le rapport JSON contient la qualification intégrée
finale réussie. Les échecs précédents et les contrôles
distincts de non-régression sont documentés à partir
des résultats du terminal.

Les journaux bruts de diagnostic ne sont pas
inclus dans ce commit.

## Reproductibilité

Tests permanents :

    python -m unittest discover -s tests -q

Qualification opérationnelle intégrée :

    python -u -m benchmarks.exp_035_operational_validation

Utiliser une copie de travail distincte sans rapport
EXP 035 existant, sur la configuration de référence.

Les preuves expérimentales antérieures doivent
rester intactes.

## Limites

- Qualification limitée aux demandes de référence testées.
- Les instructions ne garantissent pas la conformité générale du modèle.
- L'intention générale et la fidélité sémantique ne sont pas certifiées.
- L'authenticité des sources externes n'est pas vérifiée indépendamment.
- Autorisations issues de références expérimentales prédéfinies.
- Approbation humaine interactive non testée.
- Exécution séquentielle, non simultanée.
- Le verrou local ne réserve pas matériellement le GPU.
- Simulation quantique, sans processeur quantique physique.
- Les mesures en base Z seules ne certifient pas l'intrication.
- Aucune autonomie scientifique sans restriction.

## Conclusion

L'intelligence locale, le système de connaissances,
la sélection contrôlée des instruments, l'exécution
scientifique et la mémoire sont qualifiés ensemble
dans une même session expérimentale séquentielle.

Les cinq expériences de développement V0.5.0
sont désormais qualifiées opérationnellement.

Prochaine étape : qualification de la version V0.5.0.
