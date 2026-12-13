# EXP 023 — Calcul mathématique symbolique

Scientific AI Engine
Version de développement : 0.3.0

[English version](EXP_023_SYMBOLIC_COMPUTING.md)

## Objectif

Intégrer le calcul symbolique et algébrique exact
dans le module mathématique existant.

Préserver les capacités numériques et quantiques
tout en introduisant une validation exacte indépendante.

## Instruments scientifiques

Nouvelles dépendances versionnées :

- SymPy 1.14.0.
- mpmath 1.3.0.

Le module mathématique combine désormais NumPy,
SciPy et SymPy.

Les calculs symboliques sont exécutés sur CPU.

## EXP 023-A — Calcul polynomial exact

Deux opérations symboliques sont introduites :

- symbolic_differentiate
- symbolic_integrate

Les coefficients sont fournis dans l'ordre croissant
des degrés.

Entrées prises en charge :

- Coefficients entiers.
- Degré maximal en entrée : 16.
- Valeur absolue maximale des coefficients : 1000000.

Les calculs utilisent le domaine rationnel QQ.

Les coefficients rationnels exacts sont représentés par :

    [numérateur, dénominateur]

La validation indépendante utilise Fraction de Python.

Exemple :

    python main.py symbolic_differentiate --inputs \
      '{"coefficients":[1,5,2,3]}'

Résultat attendu :

    9*x**2 + 4*x + 5

Exemple :

    python main.py symbolic_integrate --inputs \
      '{"coefficients":[0,0,1]}'

Résultat attendu :

    x**3/3

La constante d'intégration est fixée à zéro.

Nouveaux tests permanents : 10.
Total des tests permanents : 225.

## EXP 023-B — Calcul algébrique exact

Deux opérations supplémentaires sont introduites :

- symbolic_simplify
- symbolic_solve

### Simplification polynomiale

L'instrument regroupe les termes possédant
des puissances identiques.

Chaque terme est représenté par :

    [coefficient, puissance]

Nombre maximal de termes : 64.
Degré maximal : 16.

Exemple :

    python main.py symbolic_simplify --inputs \
      '{"terms":[[3,2],[2,1],[-1,2],[4,1]]}'

Résultat attendu :

    2*x**2 + 6*x

La validation indépendante utilise un regroupement
exact des termes.

### Résolution exacte d'équations

Le solveur prend en charge les équations polynomiales
réelles de degré zéro, un ou deux.

Solutions prises en charge :

- Racines rationnelles.
- Racines quadratiques irrationnelles.
- Racines répétées avec multiplicité.
- Ensembles de solutions réelles vides.
- Ensemble de tous les réels.

Les racines quadratiques irrationnelles sont représentées par :

    r + s*sqrt(d)

où r et s sont des rationnels exacts et d
est un entier positif ou nul.

Exemple :

    python main.py symbolic_solve --inputs \
      '{"coefficients":[-2,0,1]}'

Racines attendues :

    -sqrt(2)
    sqrt(2)

La validation indépendante utilise la formule
quadratique exacte, le discriminant et les multiplicités.

Nouveaux tests permanents : 14.
Total des tests permanents : 239.

## EXP 023-C — Validation scientifique croisée

Le protocole opérationnel valide le calcul symbolique
et compare les intégrales polynomiales exactes aux
intégrales numériques obtenues avec SciPy.

Les intégrales définies exactes sont obtenues
par évaluation des primitives symboliques aux bornes.

Le protocole vérifie indépendamment les racines
algébriques par substitution exacte, en séparant
les composantes rationnelles et radicales du résidu.

## Résultats opérationnels

| Catégorie | Résultat |
|---|---:|
| Calculs symboliques exacts | 10/10 |
| Comparaisons symboliques/numériques | 2/2 |
| Refus attendus | 3/3 |
| Non-régression GHZ 26 qubits | PASS |
| Enregistrements temporaires | 16 |
| Vérification de l'empreinte système | PASS |
| Intégrité des preuves antérieures | PASS |

La non-régression quantique utilise le GPU
avec 4096 tirs.

Les calculs mathématiques n'instancient pas
de simulateur quantique.

L'historique scientifique reste en lecture seule.

## Validation logicielle

| Phase | Tests ajoutés | Total |
|---|---:|---:|
| Référence EXP 022 | - | 215 |
| EXP 023-A | 10 | 225 |
| EXP 023-B | 14 | 239 |
| EXP 023-C | 0 | 239 |

Nouveaux tests permanents : 24.

Total des tests permanents : 239/239.

## Capacités permanentes

| Module | Tâches enregistrées |
|---|---:|
| Quantique | 4 |
| Mathématiques | 7 |
| Infrastructure | 1 |
| Mémoire | 1 |

Total des modules : 4.
Total des tâches : 13.

## Preuves expérimentales

    results/exp_023_operational_validation.json

SHA-256 :

    97201c0c1affeeecd018b5f5e52ee47e9d69670a1a2409231aec8ec2b7d25f85

## Reproductibilité

    python main.py --list-modules

    python -m unittest discover -s tests -v

    python -m benchmarks.exp_023_operational_validation

Le script opérationnel refuse d'écraser son rapport.

Utiliser une copie de travail distincte sans le rapport
existant pour reproduire l'expérience.

## Limites

Les entrées symboliques utilisent des paramètres
JSON structurés et bornés.

Aucune expression symbolique libre n'est évaluée.

Le périmètre actuel est limité aux polynômes
à une variable et à coefficients entiers bornés.

La simplification est limitée au regroupement de termes.

La résolution concerne les équations réelles linéaires,
quadratiques et constantes.

Les racines complexes, fonctions transcendantes générales,
systèmes multivariés et la planification symbolique
ne sont pas implémentés.

La validation exacte concerne les résultats mathématiques
structurés, pas les chaînes d'affichage arbitraires.

Les comparaisons symboliques et numériques sont
orchestrées par le protocole expérimental,
et non par une intelligence autonome.

La validation numérique conserve des tolérances finies.

Aucune qualification industrielle ou multiplateforme
n'est revendiquée.

## Conclusion

EXP 023 établit le calcul symbolique exact
dans l'architecture scientifique multidisciplinaire.

Le moteur dispose désormais d'opérations numériques,
symboliques et quantiques validées.
