# EXP 034 — Pilotage contrôlé des instruments scientifiques

Scientific AI Engine V0.5.0-dev

[English version](EXP_034_SCIENTIFIC_TOOL_CALLING.md)

## Objectif

Connecter le modèle de langage local qualifié aux
instruments scientifiques existants par des propositions
bornées, une autorisation explicite, un contrôle des
ressources, une validation scientifique indépendante
et un archivage scientifique.

Le modèle de langage propose les calculs.
Le moteur scientifique déterministe les réalise.

## EXP 034-A — Contrats des instruments

Composant :

    core/tool_contract.py

Méthode :

    controlled_scientific_tool_proposal_v1

Six tâches sont exposées dans un catalogue restreint.

| Tâche | Instrument |
|---|---|
| bell_state | Qiskit Aer |
| ghz | Qiskit Aer |
| matrix_multiply | NumPy |
| linear_regression | SciPy |
| symbolic_differentiate | SymPy |
| symbolic_integrate | SymPy |

Les propositions contiennent un identifiant de tâche
et ses arguments.

Les tâches inconnues, les champs inattendus et les
paramètres invalides sont rejetés.

Les propositions sont immuables et identifiées par
une empreinte SHA-256 canonique.

Cette empreinte est un identifiant, pas une autorisation.

### Politique initiale

| Propriété | Limite |
|---|---|
| Etat de Bell | 2 qubits |
| GHZ standard | 2 à 20 qubits |
| GHZ étendu | 22, 24 ou 26 qubits |
| Mesures quantiques | 1024 à 4096 |
| Configuration GHZ étendue | GPU, 4096 mesures |
| Précision quantique | Double |
| Dimensions matricielles | Jusqu'à 8 par 8 |
| Observations de régression | 3 à 32 |
| Degré polynomial | Jusqu'à 16 |

Les coefficients polynomiaux sont ordonnés du terme
constant au terme de degré le plus élevé.

Cette politique ne réduit pas les capacités de
l'interface directe du moteur scientifique.

Tests permanents des contrats : 16.

## EXP 034-B — Exécution contrôlée

Composant :

    core/tool_execution.py

Méthode :

    authorized_scientific_tool_execution_v1

Le contrôleur sépare la sélection et l'exécution.

### Sélection

Le modèle reçoit la demande scientifique et le
catalogue restreint des tâches.

La réponse contient une proposition valide
ou un statut unsupported.

Une sélection réussie crée une proposition en attente.

Aucun calcul scientifique n'est effectué à ce stade.

### Autorisation

L'exécution exige :

- Un identifiant de proposition correspondant.
- Une empreinte de proposition correspondante.
- Un paramètre approved=True fourni par du code de confiance.

Une seule proposition est admise par contrôleur.

La proposition expire après 300 secondes
et peut être annulée.

L'autorisation acceptée est consommée avant exécution.
Une nouvelle tentative exige une nouvelle proposition.

Cette interface ne constitue pas une authentification.

### Transfert des ressources

Le contrôleur acquiert le verrou partagé local
au processus et contrôle les ressources disponibles.

Un modèle résident bloque l'exécution scientifique.

RAM hôte disponible minimale : 3072 Mio.

Le moteur conserve ses propres contrôles de
ressources quantiques et de validation scientifique.

Une exécution réussie exige un résultat scientifique
valide et un reçu d'archivage conforme.

Tests permanents d'exécution après correction : 26.

## EXP 034-C — Qualification opérationnelle

Runtime de référence : Ollama 0.17.7.

Modèle :

    qwen3:4b-instruct-2507-q4_K_M

GPU : NVIDIA GeForce RTX 3060 Ti.

### Echec initial de sélection

La première qualification s'est arrêtée lors de
la demande de multiplication matricielle.

Le modèle a retourné à tort :

    {"status":"unsupported","reason":"Missing or unsupported scientific parameters."}

L'opération demandée était pourtant prise en charge
et ses paramètres étaient complets.

Aucune proposition n'a été créée et aucun calcul
scientifique n'a été autorisé ni exécuté.

Aucun rapport positif n'a été produit.

### EXP 034-C.1 — Renforcement de la sélection

Le prompt système a été enrichi avec des exemples
pour chacune des six tâches scientifiques.

Les paramètres des exemples diffèrent de ceux
de la qualification.

Deux tests de non-régression ont été ajoutés :

- Vérifier la présence des six exemples.
- Vérifier que le faux refus observé ne permet
  aucune exécution scientifique.

La sélection matricielle initialement défaillante
a été requalifiée avant la reprise complète.

Les validateurs d'arguments, les contrôles
d'autorisation et les critères scientifiques
sont restés inchangés.

### Résultats opérationnels finaux

| Tâche | Sélection (s) | Génération (tokens/s) | Exécution contrôlée (ms) |
|---|---:|---:|---:|
| Multiplication matricielle | 4.200 | 96.69 | 56.204 |
| Régression linéaire | 3.976 | 96.93 | 301.725 |
| Dérivation symbolique | 3.761 | 100.56 | 74.815 |
| Intégration symbolique | 3.750 | 101.93 | 54.218 |
| Etat de Bell, CPU | 4.100 | 102.06 | 128.066 |
| GHZ 26 qubits, GPU | 4.005 | 102.55 | 781.302 |

Les six propositions correspondent aux références
expérimentales prédéfinies.

Chaque calcul est autorisé uniquement après
vérification exacte de l'empreinte de sa proposition.

Durée cumulée des sélections : 23.792 secondes.

Durée cumulée des exécutions contrôlées : 1396.330 ms.

Moyenne arithmétique des vitesses : 100.12 tokens/s.

Ces mesures concernent les six demandes prises
en charge et excluent la demande non supportée.

### Résultats scientifiques indépendants

Multiplication matricielle :

    [[19, 22], [43, 50]]

Régression linéaire :

    pente = 2.2
    intercept = 0.6
    R-carre = 0.968
    somme des carrés des résidus = 1.6

Dérivation symbolique :

    d/dx (1 + 2x + 3x^2) = 2 + 6x

Intégration symbolique, constante d'intégration nulle :

    integrale (1 + x + x^2) = x + x^2/2 + x^3/3

Simulation quantique :

| Tâche | Dispositif | Qubits | Comptages tout zéro | Comptages tout un |
|---|---|---:|---:|---:|
| Bell | CPU | 2 | 2022 | 2074 |
| GHZ | GPU | 26 | 2022 | 2074 |

Chaque simulation utilise 4096 mesures.

Les distributions mesurées en base Z passent
les contrôles scientifiques existants.

Ces distributions seules ne certifient pas l'intrication.

### Frontières d'autorisation et de refus

| Situation | Résultat |
|---|---|
| Autorisation absente | Bloqué |
| Identifiant incorrect | Bloqué |
| Empreinte incorrecte | Bloqué |
| Réutilisation de l'autorisation | Bloqué |
| Modèle résident | Bloqué |

La situation du modèle résident est simulée.

Une véritable demande de calcul de valeurs propres,
non exposée dans le catalogue, est également refusée.

Aucun calcul scientifique n'est invoqué
pour ces situations de refus.

### Mémoire scientifique

Six enregistrements scientifiques réussis sont stockés
et relus dans une base SQLite temporaire isolée.

La base passe le contrôle d'intégrité SQLite.

Elle est supprimée après l'expérience.
Les enregistrements vérifiés restent dans le rapport.

## Synthèse de qualification

| Contrôle | Résultat |
|---|---:|
| Tests logiciels permanents | 550/550 |
| Nouveaux tests des contrats | 16 |
| Nouveaux tests d'exécution | 26 |
| Inférences réelles de la qualification finale | 7/7 |
| Propositions exactes | 6/6 |
| Instruments qualifiés | 4/4 |
| Exécutions scientifiques | 6/6 |
| Archives scientifiques temporaires | 6/6 |
| Frontières de refus contrôlées | 5/5 |
| Demande non supportée | PASS |
| Mesures quantiques | 8192 |
| Capacité GHZ maximale qualifiée | 26 qubits |
| Déchargement du modèle | PASS |
| Mémoires habituelles préservées | PASS |
| Preuves précédentes préservées | PASS |
| Empreinte système | PASS |
| Nouvelles dépendances Python | 0 |

## Preuves expérimentales

    results/exp_034_operational_validation.json

SHA-256 :

    154fcb0529d5856ae6e7ed9c983de9b78590185326298ab3747e7b2010987d5c

L'échec de sélection initial est documenté ci-dessus.
Le rapport JSON décrit la qualification finale réussie.

## Reproductibilité

Tests permanents :

    python -m unittest discover -s tests -q

Qualification opérationnelle :

    python -u -m benchmarks.exp_034_operational_validation

Utiliser une copie de travail distincte sans
rapport EXP 034 déjà existant.

La configuration de référence et les preuves
expérimentales précédentes doivent correspondre.

## Limites

- Six demandes supportées et une demande non supportée.
- Compréhension générale des intentions non qualifiée.
- Les exemples ne garantissent pas la conformité du modèle.
- Autorisation issue des références expérimentales,
  et non d'une session d'approbation humaine interactive.
- Le paramètre d'approbation n'est pas une authentification.
- Les empreintes ne sont pas des signatures cryptographiques.
- Le verrou local ne réserve pas matériellement le GPU.
- Les processus externes peuvent modifier les ressources.
- Aucune autonomie scientifique sans restriction.
- Exécution simultanée LLM et calcul GPU non qualifiée.
- Aucune exécution sur processeur quantique physique.
- Aucune certification complète de l'intrication.

## Conclusion

L'intelligence locale peut proposer six tâches
scientifiques restreintes, exécutées par le moteur
existant sous autorisation expérimentale contrôlée.

Prochaine expérience :

EXP 035 — Qualification de l'intelligence locale.
