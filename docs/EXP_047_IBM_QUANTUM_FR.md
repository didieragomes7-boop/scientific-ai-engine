# EXP 047 — Integration IBM Quantum

## Objectif

Integrer la recuperation des mesures quantiques physiques,
la validation scientifique et leur archivage dans
Scientific AI Engine.

## Environnement d'execution

- Qiskit 2.6.3.
- IBM Quantum Runtime 0.52.1.
- IBM Fez, Heron r2, 156 qubits physiques.
- Qubits physiques utilises : 0 et 1.
- Un job distant contenant deux circuits de mesure de Bell.
- 1024 shots par base de mesure.

## Resultats scientifiques

| Indicateur | Resultat |
|---|---:|
| Mesures physiques totales | 2048 |
| Correlation ZZ | 0,908203125 |
| Correlation XX | 0,92578125 |
| Somme des correlations | 1,833984375 |
| Borne separable | 1,0 |
| Borne statistique inferieure a 95 % | 1,725808226087357 |
| Temoin d'intrication | Positif |

Le temoin suppose des mesures fiables, une preparation
comparable des etats et des echantillons independants.

## Integration au moteur

- Module : ibm_quantum.
- Tache : ibm_bell_job_analysis.
- Recuperation en lecture seule d'un job IBM existant.
- Comparaison exacte avec les comptages historiques.
- Recalcul independant des indicateurs scientifiques.
- Verification SHA256 des circuits et preuves locales.
- Archivage scientifique dans SQLite.

## Qualification operationnelle

| Indicateur | Resultat |
|---|---:|
| Tests permanents reussis | 790 |
| Nouveaux tests permanents | 15 |
| Modules etendus | 7 |
| Taches etendues | 21 |
| Mesures physiques verifiees | 2048 |
| Archives SQLite verifiees | 1 |
| Nouveaux jobs soumis pendant l'integration | 0 |
| Temps d'execution du moteur | 6,556576 s |

## Perimetre et limitations

Le moteur recupere les resultats quantiques physiques
existants. La soumission directe depuis le moteur
n'est pas qualifiee.

Le benchmark physique separe utilise une implementation
serveur de SamplerV2 depreciee.

L'empreinte du circuit QPY local a ete verifiee,
sans comparaison independante avec les entrees serveur.

Aucune tomographie quantique complete, aucun test CHSH,
aucune certification independante des appareils de mesure
ni execution physique pilotee par le LLM n'a ete realise.

Les identifiants de connexion, identifiants prives des jobs
et preuves privees restent hors du rapport public.

Le catalogue V1.0.0 par defaut reste inchange.

## Preuves

[Rapport de qualification](../results/exp_047_ibm_qualification.json)

Prochaine experience : EXP 048 — Qualification globale du Point Zero.
