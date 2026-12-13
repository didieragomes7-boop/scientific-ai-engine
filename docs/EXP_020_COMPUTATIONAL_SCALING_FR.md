# EXP 020 — Extension contrôlée des capacités de calcul

Scientific AI Engine
Version de développement : 0.2.0

[English version](EXP_020_COMPUTATIONAL_SCALING.md)

## Objectif

Étendre les capacités opérationnelles de simulation
quantique au-delà de 20 qubits, avec une politique
mémoire conservatrice fondée sur les expériences.

## EXP 020-A — Mesures expérimentales de mémoire

Huit simulations GHZ ont été réalisées dans des
processus Python isolés, en double précision,
avec 4096 tirs par simulation.

| Qubits | Statevector Mio | Pic RSS CPU Mio | Hausse VRAM Mio |
|---:|---:|---:|---:|
| 20 | 16 | 308.13 | 133 |
| 22 | 64 | 356.74 | 133 |
| 24 | 256 | 548.73 | 391 |
| 26 | 1024 | 1316.59 | 1199 |

Résultats :

- Validation scientifique : 8/8.
- Tirs simulés : 32768.
- Capacité CPU maximale validée : 26 qubits.
- Capacité GPU maximale validée : 26 qubits.
- Vérification de l'empreinte système : PASS.
- Limites du moteur inchangées pendant les mesures.

Le script expérimental utilise directement le
simulateur sans modifier le moteur opérationnel.

## EXP 020-B — Politique d'extension contrôlée

Le module ScalingPolicy introduit une extension
restreinte au-delà de la limite initiale de 20 qubits.

Configurations étendues autorisées :

- Circuit : GHZ.
- Qubits : 22, 24 ou 26.
- Précision : double.
- Tirs : 4096.
- Configuration CPU : native.
- Périphériques : CPU, GPU ou AUTO.

Besoin mémoire conservateur :

    octets_requis = 3 * octets_statevector + 512 * 1024**2

La réserve mémoire existante de 20 pour cent
est conservée.

À 26 qubits, le budget mémoire disponible exigé
après réserve est de 3584 Mio.

Le GPU nécessite également suffisamment de RAM hôte.

La politique est intégrée dans :

- ScientificEngine.
- WorkloadEstimator.
- QuantumEngine.

Les charges étendues subissent une seconde vérification
des ressources dans QuantumEngine avant simulation.

Treize nouveaux tests logiciels permanents sont ajoutés.

## EXP 020-C — Validation opérationnelle

Sept simulations sont réalisées à travers le moteur,
avec planification, vérification des ressources,
validation scientifique et persistance SQLite temporaire.

| Qubits | Périphérique | Temps moteur s | Validation |
|---:|---|---:|---|
| 22 | CPU | 0.773949 | PASS |
| 22 | GPU | 0.347662 | PASS |
| 24 | CPU | 0.525679 | PASS |
| 24 | GPU | 0.199016 | PASS |
| 26 | CPU | 2.439038 | PASS |
| 26 | GPU | 0.529469 | PASS |
| 26 | AUTO vers GPU | 0.506064 | PASS |

Résultats opérationnels :

- Plans acceptés : 7.
- Refus attendus : 4.
- Simulations réussies : 7/7.
- Tirs simulés validés : 28672.
- Enregistrements temporaires : 7.
- Capacité CPU maximale validée : 26 qubits.
- Capacité GPU maximale validée : 26 qubits.
- Vérification de l'empreinte système : PASS.
- Preuves expérimentales originales inchangées : PASS.
- Erreurs opérationnelles signalées : 0.

Le mode AUTO à 26 qubits utilise la politique
de décision qubit_threshold_v1.

## Résultats consolidés

| Phase | Nouveaux tests | Total |
|---|---:|---:|
| Référence EXP 019 | - | 149 |
| EXP 020-A | 0 | 149 |
| EXP 020-B | 13 | 162 |
| EXP 020-C | 0 | 162 |

- Tests logiciels permanents : 162/162.
- Nouveaux tests permanents : 13.
- Simulations validées en phases A et C : 15/15.
- Tirs simulés validés : 61440.
- Régressions détectées : 0.
- Capacité maximale GHZ étendue : 26 qubits.
- Dimension maximale : 67108864 amplitudes.

L'extension multiplie par 64 la dimension maximale
de l'espace d'états GHZ pris en charge.

## Utilisation

Planification :

    python main.py ghz --device AUTO \
        --qubits 26 --shots 4096 --plan

Exécution :

    python main.py ghz --device AUTO \
        --qubits 26 --shots 4096

Exécution GPU explicite :

    python main.py ghz --device GPU \
        --qubits 26 --shots 4096

## Reproductibilité

Tests logiciels :

    python -m unittest discover -s tests -v

Mesures expérimentales :

    python -m benchmarks.exp_020_memory_scaling

Validation opérationnelle :

    python -m benchmarks.exp_020_operational_validation

Les scripts refusent d'écraser les rapports existants.
Préserver les preuves archivées et utiliser une copie
de travail distincte pour de nouvelles expériences.

## Preuves expérimentales

    results/exp_020_memory_scaling.json

SHA-256 :

    6fccded07704ace9d357762272bb642299f812e448dd5023f50728a5578fc14c

    results/exp_020_operational_validation.json

SHA-256 :

    2821d341b771814513ea654a8f1552e86b205a2242cdeb12abd5770fe1446bd8

## Limites

L'extension concerne uniquement les configurations
GHZ autorisées, et non tous les circuits de 26 qubits.

Les estimations et les vérifications mémoire ne
réservent pas les ressources et ne garantissent pas
l'absence de dépassement mémoire.

La télémétrie GPU mesure la mémoire du périphérique
entier et peut manquer des pics très courts.

Le pic RSS CPU inclut les allocations du processus
et des bibliothèques, pas uniquement le statevector.

Le moteur opérationnel vérifie les ressources mais
ne surveille pas continuellement les allocations
comme le script de mesure expérimental.

Les mesures temporelles individuelles ne constituent
pas des profils de performance statistiquement robustes.

Les expériences concernent une seule configuration
matérielle et logicielle. Une qualification sur
d'autres systèmes reste nécessaire.

La graine fixe ne fournit pas des expériences
quantiques statistiquement indépendantes.

Les corrélations en base Z ne constituent pas une
certification complète de l'état quantique.

## Conclusion

L'EXP 020 établit une extension contrôlée des capacités
de calcul GHZ jusqu'à 26 qubits.

Cette expérience clôture les travaux d'extension
prévus avant le bilan de livraison de la V0.2.0.
