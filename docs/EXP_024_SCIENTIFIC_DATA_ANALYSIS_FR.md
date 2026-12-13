# EXP 024 — Analyse de données scientifiques

Scientific AI Engine
Version de développement : 0.3.0

[English version](EXP_024_SCIENTIFIC_DATA_ANALYSIS.md)

## Objectif

Introduire un module permanent d'analyse de données
dans l'architecture scientifique multidisciplinaire.

Fournir des statistiques descriptives et une régression
linéaire indépendamment validées.

Préserver les capacités mathématiques et quantiques.

## EXP 024-A — Statistiques descriptives

Nouveau module enregistré :

    data_analysis

Nouvelle tâche scientifique :

    descriptive_statistics

Instrument : NumPy.

L'instrument calcule dix caractéristiques statistiques :

- Nombre d'observations.
- Minimum.
- Maximum.
- Moyenne arithmétique.
- Médiane.
- Variance de population.
- Variance d'échantillon.
- Écart-type de population.
- Écart-type d'échantillon.
- Estimation de l'erreur-type de la moyenne.

Les statistiques de population utilisent ddof=0.
Les statistiques d'échantillon utilisent ddof=1.

Le calcul de variance utilise des coordonnées translatées
pour limiter les pertes de précision numérique lorsque
les observations présentent un grand décalage.

La validation indépendante utilise l'arithmétique
rationnelle de Python Fraction, suivie de comparaisons
numériques.

Contraintes :

- Entre 2 et 1024 observations.
- Nombres réels finis.
- Valeur absolue maximale : 1e9.
- Valeur absolue non nulle minimale : 1e-12.
- Exécution CPU.
- Double précision.

Exemple :

    python main.py descriptive_statistics --inputs \
      '{"values":[98,99,100,101,102]}'

Résultats observés :

| Statistique | Valeur |
|---|---:|
| Moyenne | 100 |
| Médiane | 100 |
| Variance de population | 2 |
| Variance d'échantillon | 2.5 |
| Écart-type d'échantillon | 1.5811388300841898 |
| Erreur-type de la moyenne | 0.7071067811865476 |

L'estimation de l'erreur-type suppose des observations
indépendantes et identiquement distribuées.

Elle ne représente pas une incertitude de mesure complète.

Nouveaux tests logiciels permanents : 12.
Total des tests permanents : 251.

## EXP 024-B — Régression linéaire

Nouvelle tâche scientifique :

    linear_regression

Instrument :

    scipy.stats.linregress

L'instrument réalise une régression linéaire avec
constante par la méthode des moindres carrés ordinaires.

Le calcul utilise des coordonnées translatées pour
améliorer la stabilité numérique.

Indicateurs retournés :

- Nombre d'observations.
- Pente.
- Ordonnée à l'origine.
- Coefficient de détermination R carré.
- Vecteur des résidus.
- Somme des carrés des résidus.
- Racine de l'erreur quadratique moyenne.
- Écart-type résiduel estimé.

La validation indépendante reconstruit la solution
des moindres carrés avec Python Fraction.

Contraintes :

- Entre 3 et 1024 observations appariées.
- Séries explicative et réponse de même longueur.
- Variable explicative non constante.
- Variable réponse non constante.
- Nombres réels finis et bornés.
- Exécution CPU en double précision.

Exemple :

    python main.py linear_regression --inputs \
      '{"x":[0,1,2,3,4],"y":[1,3,4,7,10]}'

Modèle observé :

    y = 2.2*x + 0.6

Indicateurs observés :

| Indicateur | Valeur |
|---|---:|
| R carré | 0.968 |
| Somme des carrés des résidus | 1.6 |
| RMSE | 0.565685424949238 |
| Écart-type résiduel estimé | 0.7302967433402214 |

Le coefficient R carré décrit l'ajustement
sur l'échantillon utilisé.

Il ne démontre ni la généralisation prédictive
ni la validité physique du modèle.

Nouveaux tests logiciels permanents : 12.
Total des tests permanents : 263.

## EXP 024-C — Validation scientifique des données

La validation opérationnelle utilise des jeux
de données synthétiques.

Six cas statistiques :

- Mesures optiques synthétiques.
- Réponse de calibration.
- Série constante.
- Observations de petite amplitude.
- Observations présentant un grand décalage.
- Série maximale de 1024 observations.

Six cas de régression :

- Calibration synthétique.
- Pente négative.
- Pente nulle.
- Observations de petite amplitude.
- Observations présentant un grand décalage.
- Série maximale de 1024 observations.

La cohérence entre instruments est contrôlée par
reconstruction du coefficient R carré à partir
de la variance d'échantillon et des résidus.

Résultats observés :

    Somme totale des carrés = 50.0
    Somme des carrés des résidus = 1.6
    R carré = 1 - 1.6 / 50 = 0.968

Les équations normales des moindres carrés sont
également vérifiées avec une tolérance numérique.

## Résultats opérationnels

| Catégorie | Résultat |
|---|---:|
| Statistiques descriptives | 6/6 |
| Régression linéaire | 6/6 |
| Cohérence inter-instruments | PASS |
| Refus attendus | 4/4 |
| Non-régression GHZ 26 qubits | PASS |
| Enregistrements SQLite temporaires | 17 |
| Vérification de l'empreinte système | PASS |
| Intégrité des preuves antérieures | PASS |

La non-régression quantique utilise le GPU
avec 4096 tirs.

L'analyse de données n'instancie pas de simulateur
quantique.

Les contenus réellement enregistrés dans SQLite
ont été contrôlés.

L'historique scientifique reste en lecture seule.

La planification non prise en charge est refusée.

## Validation logicielle

| Phase | Tests ajoutés | Total |
|---|---:|---:|
| Référence EXP 023 | - | 239 |
| EXP 024-A | 12 | 251 |
| EXP 024-B | 12 | 263 |
| EXP 024-C | 0 | 263 |

Nouveaux tests permanents : 24.
Total des tests permanents : 263/263.

## Capacités enregistrées

| Module | Tâches |
|---|---:|
| Quantique | 4 |
| Mathématiques | 7 |
| Analyse de données | 2 |
| Infrastructure | 1 |
| Mémoire | 1 |

Total modules : 5.
Total tâches enregistrées : 15.

Aucune nouvelle dépendance externe n'a été introduite.

## Preuves expérimentales

    results/exp_024_operational_validation.json

SHA-256:

    0d713a734bde5ea72595604439101fd3caf25b02e768069c265b40f6657f3be3

## Reproductibilité

    python main.py --list-modules

    python -m unittest discover -s tests -v

    python -m benchmarks.exp_024_operational_validation

Le script opérationnel refuse d'écraser un rapport
existant. Utiliser une copie de travail sans ce rapport.

## Limites

Les données opérationnelles sont synthétiques.

Aucun jeu de mesures industrielles n'a été qualifié.

La régression est limitée aux moindres carrés ordinaires
avec une variable explicative et une constante.

La régression pondérée, les intervalles de confiance,
la détection des valeurs aberrantes et la propagation
complète des incertitudes ne sont pas implémentés.

L'erreur-type ne tient pas compte des incertitudes
instrumentales systématiques.

Le module ne fournit pas de sélection automatique
de modèles, d'évaluation prédictive sur données
indépendantes ou d'apprentissage autonome.

La validation utilise des tolérances numériques finies.

Les amplitudes et les tailles des séries sont limitées
par des contraintes d'ingénierie provisoires.

La planification de l'analyse de données n'est pas
implémentée.

## Conclusion

EXP 024 introduit l'analyse de données scientifiques
indépendamment validée dans Scientific AI Engine.

Le moteur combine désormais simulation quantique,
mathématiques numériques, calcul symbolique exact
et modélisation statistique.
