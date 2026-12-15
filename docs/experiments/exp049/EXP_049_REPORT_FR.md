# Large Computational Collider

## EXP 049 — Inventaire, qualification et interopérabilité des instruments de visualisation scientifique

**Projet :** Large Computational Collider (LCC)  
**Expérience :** EXP 049 — Scientific Graphics Inventory  
**Date de référence expérimentale :** 15 décembre 2026  
**Langue :** Français  
**Révision documentaire :** 1.0  
**Statut :** Rapport technique local, en attente de qualification documentaire finale  
**Socle protégé :** `3ba9efbf4f011d7f364cdfb5c01da03d9d8df4ff`

---

## 01. Résumé exécutif

L'expérience EXP 049 vise à établir les fondations
scientifiques et techniques de la future infrastructure
de visualisation du Large Computational Collider.

Elle couvre l'inventaire des technologies disponibles,
leur qualification dans des environnements isolés,
la validation numérique des données représentées,
l'interopérabilité entre instruments et la coexistence
du calcul scientifique CUDA avec le rendu graphique.

Les résultats principaux comprennent :

- 17 capacités enregistrées, dont
  14
  qualifiées dans leur périmètre expérimental initial.
- 48 artefacts quantiques vérifiés.
- 14 archives scientifiques tridimensionnelles.
- 15 captures de rendu VTK vérifiées.
- 3 passerelles scientifiques qualifiées.
- 98 304
  mesures quantiques simulées dans le benchmark G.2.
- 24/24 comparaisons
  graphiques exactement identiques pixel par pixel.
- Cinq environnements Python préservés.
- Neuf propositions architecturales documentées.

L'ensemble démontre la faisabilité expérimentale
des principales briques de visualisation envisagées.
Il ne constitue pas une qualification industrielle
complète ni une validation multiplateforme.

## 02. Contexte et objectifs scientifiques

Le LCC est un projet d'infrastructure computationnelle
scientifique fondé sur des instruments spécialisés,
des mécanismes de validation et des échanges de données
traçables.

Son socle scientifique, désigné Point Zéro, est conservé
indépendamment des expériences de visualisation.

EXP 049 prépare quatre composantes complémentaires :

- LCC Scientific Engine.
- LCC Adaptive Computing.
- LCC Scientific Visualization.
- LCC Studio.

L'architecture cible prévoit également trois interfaces :
LCC Terminal, LCC Studio et LCC Server.

Le présent travail porte sur la qualification des briques
graphiques et de leurs échanges, et non sur l'implémentation
complète de cette architecture.

## 03. Plateforme matérielle et logicielle

La plateforme expérimentale de référence repose sur
Windows et Linux WSL2, avec une session graphique WSLg.

| Composant | Configuration expérimentale |
|---|---|
| Processeur | Intel Core i5-11400F, 6 coeurs / 12 threads |
| GPU | NVIDIA GeForce RTX 3060 Ti |
| VRAM nominale | 8 Gio |
| Pilote NVIDIA observé | 610.88 |
| Python principal | 3.12.3 |
| Geant4 | 11.4.3 |
| ROOT | 6.40.04 |
| Qiskit | 2.6.3 |
| Qiskit Aer GPU | 0.18.4 |
| VTK | 9.7.2 |
| PyVista | 0.49.3 |
| PyVistaQt | 0.14.1 |
| Qt | 6.12.1 |
| OpenGL VTK | 4.6 |
| EGL | 1.5 |
| Rendu matériel | Mesa D3D12 / NVIDIA |

Cinq environnements Python ont été utilisés :

1. Environnement de production scientifique.
2. Environnement de visualisation quantique.
3. Environnement graphique natif Qt.
4. Environnement scientifique VTK / PyVista.
5. Environnement intégré Qt / VTK.

Les environnements Geant4 et HEP sont également
maintenus séparément dans le laboratoire scientifique.

La station de référence ne définit pas les limites
matérielles des futures versions du LCC.

## 04. Méthodologie de qualification

Le protocole repose sur les principes suivants :

1. Isolation des dépendances expérimentales.
2. Protection du socle scientifique Point Zéro.
3. Utilisation de références analytiques lorsque possible.
4. Vérification des résultats numériques.
5. Identification des moteurs de rendu réellement utilisés.
6. Archivage des données scientifiques dans leurs formats natifs.
7. Vérification des empreintes SHA-256.
8. Contrôles négatifs et documentation des limitations.
9. Audits hors ligne des preuves archivées.

Les mesures de performance sont descriptives.
Elles ne constituent pas des garanties universelles.

Les audits d'intégrité vérifient la correspondance avec
les références disponibles. Une empreinte SHA-256
ne démontre pas, à elle seule, l'authenticité scientifique
ou l'origine institutionnelle d'un fichier.

## 05. Geant4 Visualization

La qualification Geant4 repose sur un détecteur au
silicium placé dans un monde cubique sous vide.

| Paramètre | Valeur |
|---|---|
| Monde | 200 x 200 x 200 mm |
| Détecteur | 100 x 100 x 1 mm |
| Particule primaire | Muon négatif |
| Energie cinétique initiale | 1 GeV |
| Liste physique | FTFP_BERT |
| Evénements de référence | 5 |
| Dépôt énergétique total | 2,009006162249 MeV |
| Dépôt énergétique moyen | 0,401801232450 MeV |

Une visualisation native a été obtenue avec le pilote
ToolsSG TSG_X11_GLES.

Les fichiers CSV produits avec et sans visualisation
sont identiques octet par octet pour le cas testé.

Cette égalité démontre l'absence de modification
détectée des résultats archivés dans cette expérience
de référence.

L'identification indépendante d'un moteur matériel GPU
pour Geant4 reste à réaliser.

**Preuves :** EXP 049-B.3, registre G.0, index H.0.

## 06. ROOT / REve / JSROOT

ROOT a été utilisé pour analyser les cinq dépôts
énergétiques issus de Geant4.

Un histogramme de dix classes entre 0 et 1 MeV a été
généré, sauvegardé dans un fichier ROOT et relu.

Les fonctionnalités explorées comprennent :

- Analyse et représentation d'histogrammes.
- Archivage scientifique natif ROOT.
- Visualisation web avec THttpServer et JSROOT.
- Représentation de géométries avec TGeo.
- Visualisation REve et sélection d'un détecteur.

Le serveur web expérimental a été utilisé localement.

Une configuration explicite de la sélection REve
a permis de rendre le détecteur sélectionnable.

Les bibliothèques TEve et REve ont également fait
l'objet d'un inventaire des capacités disponibles.

La géométrie du détecteur a été reconstruite
manuellement. Aucun transfert automatique GDML
ni import complet des trajectoires Geant4 n'est
qualifié dans cette expérience.

**Preuves :** EXP 049-C.2 à C.4, registre G.0,
passerelle G.1.

## 07. Qiskit Visualization

L'environnement quantique graphique a été qualifié
indépendamment de l'environnement de production.

Les expériences couvrent :

- Circuits de superposition, Bell et GHZ à cinq qubits.
- Représentation des états locaux sur la sphère de Bloch.
- Distributions de mesures et probabilités.
- Matrices densité et phases relatives.
- Archivage des circuits au format QPY.
- Archivage numérique des matrices au format NPZ.

Les expériences de référence comprennent
12 288 mesures simulées réparties entre trois circuits.

Les visualisations quantiques D.2 à D.5 représentent
48 artefacts vérifiés :

| Format | Nombre |
|---|---:|
| PNG | 22 |
| SVG | 22 |
| QPY | 3 |
| NPZ | 1 |

Un état de Bell pur et un mélange statistique ont
également été comparés. Leur distribution de mesure
dans la base Z est identique dans le cas étudié,
mais leurs cohérences diffèrent.

Les distributions Z seules ne permettent donc pas
d'établir l'ensemble des propriétés quantiques.

Aucune exécution sur QPU physique n'a été effectuée
dans le cadre de cette qualification graphique.

**Preuve principale :** rapport D.6.

## 08. Qt / PySide6 / OpenGL

L'interface native a été qualifiée avec Qt et PySide6
dans une session Wayland.

Deux moteurs OpenGL ont été identifiés :

- Rendu logiciel Mesa llvmpipe.
- Rendu matériel D3D12 associé à la RTX 3060 Ti.

Le contexte graphique et son framebuffer ont fait
l'objet de contrôles numériques.

Le prototype graphique natif comprend
6 vues scientifiques et
4 catégories d'interactions
qualifiées.

Les interactions couvrent le zoom, l'ajustement
de la vue et la consultation des métadonnées.

La confirmation utilisateur et la navigation
postérieure à la confirmation ont également été
contrôlées.

L'affichage PNG est qualifié. La fidélité visuelle
du rendu SVG natif n'est pas qualifiée.

**Preuve principale :** rapport E.6.

## 09. VTK / PyVista et visualisation scientifique 3D

### 09.1. Géométrie et maillages

Un cube de référence a été qualifié avec huit sommets,
douze triangles, une aire de 24 et un volume de 8.

Les maillages sphériques ont ensuite permis de vérifier
la convergence des grandeurs géométriques vers leurs
valeurs analytiques.

| Résolution | Erreur relative d'aire | Erreur relative de volume |
|---|---:|---:|
| 16 | 1,818400 % | 3,615216 % |
| 32 | 0,448733 % | 0,896204 % |
| 64 | 0,111346 % | 0,222615 % |

La caractéristique d'Euler égale à deux a été
vérifiée sur les trois maillages sphériques fermés.

Les observations sont compatibles avec une convergence
approximativement quadratique pour les résolutions
étudiées. Elles ne constituent pas une démonstration
générale de convergence pour tous les maillages.

### 09.2. Champs scalaires

Un champ gaussien analytique a été échantillonné sur
une grille de 41 x 41 x 41 points.

- Nombre de points : 68 921.
- Nombre de cellules : 64 000.
- Espacement spatial normalisé : 0,05.
- Paramètre gaussien sigma : 0,4.

L'erreur relative d'intégration obtenue est de
0,03463212 %.

L'interpolation scalaire, les coupes et l'extraction
d'isosurfaces ont été qualifiées.

Le rendu volumique hors écran a utilisé
vtkOpenGLGPUVolumeRayCastMapper sur le moteur
D3D12 associé à la RTX 3060 Ti.

### 09.3. Champs vectoriels

Le champ analytique de référence est :

v(x,y,z) = (-y, x, 0.15).

Sa divergence est nulle et son rotationnel est
égal à (0, 0, 2).

Trois lignes de courant ont été calculées avec
l'intégrateur Runge-Kutta d'ordre quatre.

| Ligne de courant | Erreur maximale de position |
|---|---:|
| 1 | 2.968601227709e-08 |
| 2 | 3.256588133929e-08 |
| 3 | 3.829684170605e-08 |

Les quatre trajectoires synthétiques du détecteur
ont permis de qualifier trois traversées et un
contrôle négatif sans intersection.

Ces trajectoires sont des références géométriques,
et non des trajectoires de particules simulées
par Geant4.

### 09.4. Intégration interactive

L'intégration Qt / PyVistaQt / VTK a été démontrée
avec un QOpenGLWidget et un contexte
vtkGenericOpenGLRenderWindow sous Wayland.

Trois scènes scientifiques ont été qualifiées :

- Maillage sphérique.
- Détecteur au silicium et trajectoires synthétiques.
- Lignes de courant hélicoïdales.

La rotation, le zoom et la réinitialisation de caméra
ont produit des modifications numériques mesurables
du framebuffer.

L'audit F.6 a revalidé 14 archives
scientifiques et 15 captures
de rendu, ainsi qu'une capture supplémentaire
de la fenêtre Studio.

**Preuve principale :** rapport F.6.

## 10. Interopérabilité scientifique

Le registre des capacités G.0 distingue trois états.

| Etat | Nombre |
|---|---:|
| QUALIFIED_INITIAL_SCOPE | 14 |
| PREVIOUSLY_OBSERVED | 2 |
| PLANNED | 1 |

Le contrat d'échange expérimental utilise une
structure JSON versionnée et des formats spécialisés.

| Producteur | Consommateur | Formats |
|---|---|---|
| Geant4 | ROOT | CSV, JSON, ROOT |
| Qiskit Aer | Qiskit Graphics | JSON, QPY |
| VTK / PyVista | LCC Studio | VTP, VTI |

Les trois passerelles et les onze fichiers d'échange
ont satisfait les contrôles du protocole G.1.

La passerelle Geant4 vers ROOT a reproduit le contenu
de l'histogramme historique.

La passerelle quantique a vérifié trois circuits QPY
et 12 288 résultats de mesures simulées.

La passerelle VTK vers Studio a vérifié l'égalité
numérique des coordonnées, de la connectivité et
des tableaux scientifiques de quatre jeux de données.

Un fichier volontairement corrompu en mémoire a été
rejeté sans modification de l'original.

Cette qualification concerne les fichiers et les
contrôles documentés. Elle ne démontre pas encore
une sélection automatique des formats ou des instruments.

**Preuves principales :** rapports G.0 et G.1.

## 11. Compatibilité matérielle et concurrence GPU

Le benchmark G.2 compare trois conditions :

1. Calcul quantique CUDA seul.
2. Rendu volumique VTK seul.
3. Exécution concurrente des deux charges.

La charge quantique utilise un circuit GHZ à
24 qubits, en simulation statevector double
precision, avec douze exécutions de 4 096 shots
par condition de calcul.

La charge graphique utilise le volume gaussien
de référence et 24 positions de caméra par
condition de rendu.

La taille théorique du vecteur d'état est de
256 Mio, hors allocations supplémentaires.

### 11.1. Performance descriptive

| Charge | Temps médian isolé | Temps médian concurrent | Surcoût temporel |
|---|---:|---:|---:|
| CUDA | 103,2822 ms | 107,2079 ms | 3,8009 % |
| VTK | 20,6284 ms | 23,2856 ms | 12,8808 % |

Ces mesures sont obtenues sur une seule plateforme,
avec une exécution isolée et une condition
concurrente par charge de travail.

Elles ne définissent pas des seuils universels
pour un futur ordonnanceur.

### 11.2. Reproductibilité

- Exécutions quantiques mesurées : 24.
- Mesures simulées :
  98 304.
- Distributions identiques à graines fixées : 12/12.
- Captures graphiques archivées : 48.
- Comparaisons graphiques exactes : 24/24.
- Erreur moyenne absolue maximale des pixels : 0.

### 11.3. Concurrence et ressources

| Indicateur | Observation |
|---|---:|
| Chevauchement des charges | 1,091686496 s |
| Chevauchement des appels hôtes | 0,559658426 s |
| Paires d'opérations chevauchantes | 29 |
| Echantillons de télémétrie concurrente | 11 |
| Maximum VRAM utilisée observé | 1 463 Mio |
| Minimum VRAM libre observé | 6 562 Mio |

La coexistence fonctionnelle des charges est
démontrée dans les conditions testées.

Les intervalles mesurés correspondent aux appels
effectués côté hôte. L'exécution simultanée des
kernels GPU n'est pas démontrée.

La télémétrie mémoire est échantillonnée et
concerne le périphérique dans son ensemble.
Le pic mémoire réel n'a pas été établi.

**Preuves principales :** rapports G.2 et G.3.

## 12. Architecture et décisions techniques

Neuf propositions architecturales sont enregistrées.
Leur statut reste PROPOSED.

| Référence | Proposition |
|---|---|
| ADR-049-001 | Préserver la spécialisation scientifique |
| ADR-049-002 | Utiliser Qt / PySide6 pour Studio |
| ADR-049-003 | Utiliser VTK / PyVista / PyVistaQt pour la 3D |
| ADR-049-004 | Préserver les formats scientifiques natifs |
| ADR-049-005 | Maintenir l'isolation des environnements |
| ADR-049-006 | Fonder le registre des capacités sur les preuves |
| ADR-049-007 | Etudier l'ordonnancement partagé du GPU |
| ADR-049-008 | Prévoir les mécanismes de repli adaptatif |
| ADR-049-009 | Protéger les versions scientifiques stables |

L'architecture cible sépare les responsabilités
scientifiques, graphiques et décisionnelles.

Le futur LCC Adaptive Computing devra découvrir
dynamiquement les ressources matérielles, estimer
les besoins des tâches, vérifier leur admissibilité
et choisir une stratégie d'exécution appropriée.

Les caractéristiques de la station de référence
ne doivent pas devenir des limitations arbitraires
imposées aux autres utilisateurs.

L'ordonnanceur global et la sélection graphique
automatique ne sont pas implémentés par EXP 049.

## 13. Limites et anomalies connues

| Référence | Limitation |
|---|---|
| BUG-E001 | Dépendances XCB manquantes ; contournement Wayland |
| BUG-E002 | Rendu logiciel initial ; configuration D3D12 qualifiée |
| BUG-E003 | Fidélité SVG native non qualifiée |
| BUG-E004 | Régression de confirmation corrigée et retestée |
| BUG-F001 | Avertissements EGL non bloquants observés |
| BUG-F002 | Erreur OpenGL 1282 lors des requêtes RGBA, ouverte |
| BUG-F003 | Avertissement futur extract_surface, ouvert |

Les limitations scientifiques et architecturales
comprennent également :

- Import automatique des géométries Geant4 non qualifié.
- Transfert de véritables trajectoires Geant4 non qualifié.
- Rendu matériel Geant4 non identifié indépendamment.
- Rendu volumique VTK dans Qt non qualifié.
- Concurrence CUDA et rendu intégré Qt non testée.
- Repli logiciel VTK non qualifié.
- Instrumentation indépendante de la souris non réalisée.
- Absence de qualification sous saturation GPU.
- Absence de qualification multiplateforme complète.
- Absence de démonstration sur QPU physique dans EXP 049.
- Fidélité visuelle exhaustive non démontrée.

Le protocole historique G.3 contient une assertion
conditionnelle sans effet. Les deux assertions
immédiatement suivantes effectuent néanmoins les
vérifications d'empreintes concernées.

Le script historique est conservé sans réécriture.

## 14. Traçabilité et reproductibilité

L'étape H.0 a consolidé
156 fichiers,
représentant 12 725 408 octets.

Elle comprend sept instantanés de rapports de
qualification et deux documents architecturaux.

Les phases historiques A, B et C présentent
une couverture documentaire incomplète :

- Phase A : aucun répertoire historique retrouvé
  par le motif de recherche utilisé.
- Phase B : un répertoire retrouvé sans manifeste
  SHA-256 historique global.
- Phase C : trois répertoires retrouvés sans
  manifeste SHA-256 historique global.

Les preuves individuelles disponibles ont été
vérifiées à partir des références consolidées.
Cela ne constitue pas un audit exhaustif de tous
les journaux historiques.

Les audits G.3 et H.0 n'ont pas relancé les
expériences graphiques interactives.

### Sources expérimentales principales

| Phase | Rapport de référence |
|---|---|
| D6 | `quantum_graphics_qualification.json` |
| E6 | `native_graphics_qualification.json` |
| F6 | `scientific_3d_qualification.json` |
| G0 | `scientific_graphics_registry.json` |
| G1 | `scientific_interoperability.json` |
| G2 | `hardware_compatibility.json` |
| G3 | `graphics_compatibility_qualification.json` |
| G3 | `architectural_decisions.json` |
| G3 | `resource_policy_draft.json` |

Empreinte du fichier de faits expérimentaux :

`4a0ebd236d2aa9e9490a5c07708b0ca0d93f2d735839358c869e19d75a8c782b`

Empreinte de l'index des preuves :

`070f32844429b669667aab296223f6ed9af348e741b3fcaab20beb5ab0496f6c`

L'ensemble des cinq environnements Python
a été vérifié par comparaison des inventaires
de dépendances.

Le commit du Point Zéro a été conservé.

Les journaux bruts contenant potentiellement
des données personnelles ou des identifiants
temporaires ne sont pas destinés à une publication
automatique.

## 15. Perspectives de développement

Les prochaines étapes du projet pourront porter sur :

1. La qualification des propositions architecturales.
2. La gestion adaptative des ressources de calcul.
3. Les politiques d'admission CPU, GPU et mémoire.
4. La sélection des instruments scientifiques.
5. Le développement de LCC Scientific Visualization.
6. L'intégration progressive de LCC Studio.
7. La conception des interfaces Terminal et Server.
8. Les tests multiplateformes et de robustesse.
9. La qualification sur des données scientifiques réelles.

Les priorités devront être déterminées selon
les besoins scientifiques, les contraintes
matérielles et les preuves expérimentales.

## 16. Conclusion scientifique

EXP 049 établit la faisabilité initiale d'une
infrastructure de visualisation scientifique
modulaire au sein du Large Computational Collider.

Les résultats démontrent la possibilité de
représenter des états quantiques, des géométries,
des champs et des données volumiques avec des
instruments spécialisés.

Les échanges scientifiques entre environnements
et la coexistence fonctionnelle de charges CUDA
et VTK ont été qualifiés dans des conditions
expérimentales définies.

Ces travaux constituent une base technique
pour le développement futur du LCC.

Ils ne démontrent pas encore l'existence d'un
produit complet, d'un ordonnanceur universel
ou d'une solution industrielle qualifiée.

Le Point Zéro demeure intact.

---

**Fin du rapport technique français.**

**Publication :** non effectuée.  
**Qualification documentaire finale :** en attente de H.3.  
**Décisions architecturales :** proposées, non approuvées.
