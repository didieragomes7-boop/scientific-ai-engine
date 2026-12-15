# EXP 046 — Intégration de CERN Open Data

## Objectif

Intégrer les données expérimentales CMS au Scientific AI
Engine avec reconstruction des masses invariantes,
contrôle qualité, analyse ROOT et archivage scientifique.

## Jeu de données

- CERN Open Data, enregistrement 303.
- DOI : 10.7483/OPENDATA.CMS.4M97.3SQ9.
- Collisions proton-proton CMS de 2010.
- Dataset pédagogique de 100000 lignes dimuons.
- Taille du fichier source : 15075838 octets.
- SHA256 vérifié localement :
  1ac3a44aa66562fa201882ac6e7fd550ac186df3586c0478095df4c77c529710

## Architecture

- Tâche enregistrée : cms_dimuon_analysis.
- Reconstruction cartésienne conservée pour le diagnostic.
- Reconstruction stable avec muons sur leur couche de masse.
- Contrôle qualité numérique et physique.
- Quatre histogrammes ROOT de masse invariante.
- TTree complet, incluant les événements signalés.
- Relecture native ROOT et validation indépendante des classes.
- Archivage scientifique dans SQLite.

## Investigation numérique

La reconstruction cartésienne a produit une masse au carré
négative et un écart absolu maximal de 190,943 GeV.

La reconstruction stable a retrouvé les 100000 masses,
réduisant l'écart moyen avec les masses publiées par CMS
à environ 20,19 keV.

La ligne 67658 a été signalée pour dépassement du budget
énergétique et du seuil exploratoire d'écart de masse.

Le dataset original et l'événement signalé sont conservés.

## Qualification opérationnelle

| Indicateur | Résultat |
|---|---:|
| Tests permanents réussis | 775 |
| Nouveaux tests permanents | 14 |
| Lignes CMS distinctes | 100000 |
| Exécutions CMS | 2 |
| Instances de lignes analysées | 200000 |
| Lignes après filtrage par exécution | 99999 |
| Lignes signalées par exécution | 1 |
| Histogrammes ROOT par exécution | 4 |
| Archives SQLite vérifiées | 6 |
| Modules étendus | 6 |
| Tâches étendues | 20 |

Les régressions PYTHIA, MadGraph, Geant4 et ROOT sont
validées. Le transfert Geant4 vers ROOT a été vérifié.

## Périmètre et limitations

La source CMS est pédagogique et ne constitue pas
un dataset complet pour une analyse de précision.

Le seuil de 10 MeV est exploratoire et a été retenu
après l'investigation numérique.

Le contrôle du budget énergétique ne constitue pas
une certification complète de la qualité des mesures.

Les fenêtres de résonances incluent le bruit de fond
et ne représentent pas des désintégrations confirmées.

Aucune somme de contrôle officielle externe, mesure
de masse de précision, significativité statistique ou
comparaison simulation-experience n'a été validée.

Les fichiers ROOT, CSV et PNG restent dans le laboratoire local.

Le pilotage par le LLM et la chaîne HEP complète
restent à qualifier.

Le catalogue V1.0.0 par défaut reste inchangé.

## Preuves

[Rapport de qualification](../results/exp_046_cms_qualification.json)

[Dataset original du CERN](https://opendata.cern.ch/record/303)

Prochaine expérience : EXP 047 — Intégration IBM Quantum.
