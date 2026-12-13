# EXP 022 — Module de calcul mathématique

Scientific AI Engine
Version de développement : 0.3.0

[English version](EXP_022_MATHEMATICAL_COMPUTING.md)

## Objectif

Intégrer un module mathématique permanent en utilisant
l'architecture modulaire établie dans EXP 021.

Introduire des paramètres scientifiques structurés
et des calculs numériques vérifiés indépendamment.

## EXP 022-A — Fondations mathématiques

Le registre scientifique déclare désormais les noms
des paramètres génériques requis via TaskSpec.input_names.

Le schéma du catalogue passe à la version 2.

ScientificEngine accepte des paramètres task_inputs.
Le terminal expose ces paramètres via --inputs.

Le contrat générique rejette :

- Les paramètres obligatoires manquants.
- Les paramètres inattendus.
- Les données incompatibles avec JSON.
- Les valeurs JSON non finies.
- Les données sérialisées dépassant 64 Kio.
- Les paramètres génériques des tâches incompatibles.
- Les options quantiques incompatibles.

Le module mathématique utilise NumPy pour la
multiplication de matrices réelles en double précision.

La dimension maximale des matrices est de 32.

La valeur absolue des coefficients est limitée à 1000000.

Les résultats sont vérifiés par une sommation Python
indépendante utilisant math.fsum.

La tolérance tient compte de l'échelle des produits
individuels et d'un seuil absolu minimal.

Exemple :

    python main.py matrix_multiply --inputs \
      '{"a":[[1,2],[3,4]],"b":[[5,6],[7,8]]}'

Résultat attendu :

    [[19.0,22.0],[43.0,50.0]]

Nouveaux tests logiciels : 12.
Total des tests permanents : 201.

## EXP 022-B — Calcul numérique

Deux opérations numériques supplémentaires sont intégrées.

### Systèmes linéaires

Instrument : scipy.linalg.solve.

Équation prise en charge :

    A x = b

Contraintes :

- Matrices carrées réelles.
- Dimension maximale : 32.
- Double précision.
- Nombre de conditionnement maximal : 1e8.
- Rejet des systèmes singuliers ou trop mal conditionnés.

La solution numérique est vérifiée par un calcul
indépendant des résidus des équations.

Exemple :

    python main.py linear_solve --inputs \
      '{"a":[[3,2],[1,2]],"b":[7,5]}'

Solution attendue :

    [1.0,2.0]

### Intégration polynomiale

Instrument : scipy.integrate.quad.

Les coefficients sont fournis dans l'ordre croissant
des degrés, en commençant par la constante.

Contraintes :

- Degré maximal : 8.
- Bornes d'intégration comprises entre -10 et 10.
- Borne inférieure strictement inférieure à la supérieure.
- Coefficients réels finis.

La quadrature numérique utilise la méthode de Horner
pour évaluer le polynôme.

Les résultats sont comparés à la primitive analytique
du polynôme évaluée en virgule flottante.

Exemple :

    python main.py polynomial_integrate --inputs \
      '{"coefficients":[0,0,1],"lower":0,"upper":3}'

Résultat analytique : 9.

Résultat numérique observé : 9.000000000000002.

Erreur absolue observée : 1.7763568394002505e-15.

Nouveaux tests logiciels : 10.
Total des tests permanents : 211.

## EXP 022-C — Fiabilité numérique

La validation des résidus des systèmes linéaires
est améliorée en supprimant le seuil absolu unitaire
de l'échelle de normalisation.

Cette correction évite d'accepter incorrectement
des solutions nulles pour des systèmes comportant
des coefficients non nuls extrêmement petits.

La nouvelle échelle est le maximum entre :

- La valeur absolue du résultat attendu.
- La somme des valeurs absolues des produits individuels.

Les échelles nulles et les résidus non finis sont
traités explicitement.

Quatre tests de fiabilité supplémentaires sont introduits.

Total des tests permanents : 215.

## Validation opérationnelle

| Catégorie | Cas validés |
|---|---:|
| Multiplication matricielle | 3/3 |
| Systèmes linéaires | 3/3 |
| Intégration polynomiale | 3/3 |
| Refus attendus | 4/4 |
| Non-régression quantique GHZ 26 qubits | 1/1 |

Vérifications supplémentaires :

- Calcul mathématique sans utilisation du simulateur quantique.
- Refus de la planification mathématique non prise en charge.
- Historique scientifique maintenu en lecture seule.
- Enregistrements SQLite temporaires : 14.
- Preuves expérimentales antérieures inchangées.
- Empreinte système vérifiée.
- Erreurs opérationnelles : 0.

La validation opérationnelle utilise des calculs
rationnels de référence avec Python Fraction pour
certains produits matriciels et certaines intégrales.

Les références sont converties en nombres flottants
pour comparaison avec les résultats numériques.

## Capacités permanentes

Quatre modules et neuf tâches enregistrées :

| Module | Tâches |
|---|---|
| Quantique | bell_state, superposition, ghz, rotation |
| Mathématiques | matrix_multiply, linear_solve, polynomial_integrate |
| Infrastructure | resource_scan |
| Mémoire | history |

## Validation logicielle

| Phase | Tests ajoutés | Total |
|---|---:|---:|
| Référence EXP 021 | - | 189 |
| EXP 022-A | 12 | 201 |
| EXP 022-B | 10 | 211 |
| EXP 022-C | 4 | 215 |

Nouveaux tests logiciels permanents : 26.
Total des tests logiciels permanents : 215.

## Preuves expérimentales

    results/exp_022_operational_validation.json

SHA-256 :

    47a28c73731df7a0171054aad0cef496e69cd379ee7456a7c09026d28bd89b7e

## Reproductibilité

    python main.py --list-modules

    python -m unittest discover -s tests -v

    python -m benchmarks.exp_022_operational_validation

Le script de validation refuse d'écraser un rapport
existant. Utiliser une copie de travail sans ce rapport.

## Limites

Le module mathématique fonctionne uniquement sur CPU,
avec des données réelles bornées et en double précision.

La validation numérique utilise des tolérances finies
et ne constitue pas une preuve formelle d'exactitude.

Un faible résidu ne garantit pas indépendamment une
faible erreur sur la solution.

Le seuil de conditionnement est une contrainte
d'ingénierie provisoire.

Les tolérances actuelles peuvent accepter des erreurs
faibles relativement à l'échelle des données, mais
significatives pour certaines applications scientifiques.

Le contrat d'entrée générique n'est pas encore un
schéma universel de paramètres scientifiques.

La planification mathématique n'est pas implémentée.

Les matrices complexes, le calcul symbolique, la
précision arbitraire et le calcul mathématique GPU
restent hors du périmètre actuel.

Aucune nouvelle dépendance externe n'a été installée.

## Conclusion

EXP 022 intègre une deuxième discipline computationnelle
dans Scientific AI Engine tout en préservant ses
capacités quantiques validées.

Le prochain objectif proposé est le calcul symbolique.
