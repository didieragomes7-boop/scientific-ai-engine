# EXP 032 — Interface du modèle de langage local

Scientific AI Engine V0.5.0-dev

[English version](EXP_032_LOCAL_LLM_INTERFACE.md)

## Objectif

Intégrer le runtime de langage local qualifié
dans l'architecture Python permanente.

Préserver le contrôle des ressources scientifiques,
le calcul déterministe, la validation indépendante
et l'isolation des mémoires.

Le modèle produit des données structurées.
Il n'autorise ni n'exécute les instruments scientifiques.

## EXP 032-A — Contrats de requête et de réponse

Composant :

    core/llm_contract.py

Méthode :

    local_structured_generation_v1

### Limites des requêtes

| Propriété | Contrat qualifié |
|---|---|
| Modèle | Qwen3 4B Instruct |
| Contexte demandé | 4096 tokens |
| Prompt maximal | 4096 octets UTF-8 |
| Instruction système maximale | 2048 octets UTF-8 |
| Génération par défaut | 128 tokens |
| Génération maximale | 256 tokens |
| Température | 0 |
| Graine | 42 |
| Format | Objet JSON |
| Streaming | Désactivé |
| Keep alive | 0 |

Les requêtes sont immuables et validées avant usage.

Les champs inconnus et les types de paramètres
invalides sont rejetés.

### Validation des réponses

Le contrat rejette :

- Les identifiants de modèle inattendus.
- Les générations incomplètes ou tronquées.
- Le JSON invalide et les clés dupliquées.
- Les valeurs numériques non finies.
- Les caractères Unicode invalides.
- Les structures JSON trop grandes ou complexes.
- Les métriques de génération invalides.

La réponse HTTP est limitée à 1 Mio.
Le JSON généré est limité à 16384 octets,
huit niveaux de profondeur et 1024 noeuds de valeur.

La validité structurelle ne démontre pas
la justesse scientifique et n'autorise pas
l'exécution d'un instrument.

Nouveaux tests permanents des contrats : 14.

## EXP 032-B — Transport local et ressources

Composant :

    core/llm_client.py

Méthode :

    controlled_local_inference_v1

Le client utilise la bibliothèque HTTP standard
de Python, sans dépendance supplémentaire.

Adresse fixe :

    http://127.0.0.1:11434

Opérations prises en charge :

| Méthode | Endpoint |
|---|---|
| GET | /api/version |
| GET | /api/tags |
| GET | /api/ps |
| POST | /api/generate |

Les redirections HTTP ne sont pas suivies.

Avant chaque génération, le client contrôle
l'empreinte déclarée du modèle et les ressources
selon la politique EXP 031.

Seuil de VRAM libre : 5558 Mio.

Le client demande le déchargement du modèle
et vérifie l'inventaire des modèles résidents
avant de retourner une réponse réussie.

L'empreinte déclarée est contrôlée à nouveau
après la génération.

Un verrou local au processus empêche les appels
simultanés utilisant cette interface.

Ce verrou ne constitue pas une réservation
globale du GPU.

Nouveaux tests permanents du client : 16.

## EXP 032-C — Qualification opérationnelle

Modèle de référence :

    qwen3:4b-instruct-2507-q4_K_M

Version Ollama : 0.17.7.

GPU : NVIDIA GeForce RTX 3060 Ti.

VRAM libre initiale : 7249 Mio.

RAM hôte disponible initiale : 7074 Mio.

### Inférences structurées réelles

| Cas | Résultat attendu | Durée | Génération |
|---|---|---:|---:|
| Arithmétique en anglais | 108 | 4.938 s | 101.16 tokens/s |
| Produit scalaire en français | 22 | 3.939 s | 107.03 tokens/s |
| Etats mesurables de Bell | 00, 11 | 3.385 s | 108.40 tokens/s |

Les trois réponses ont passé la vérification
indépendante des résultats attendus.

Les trois contrôles de déchargement sont réussis.

Ces observations ne constituent ni une qualification
générale du raisonnement ni un benchmark
représentatif des performances du modèle.

### Refus contrôlé des ressources

La VRAM libre a été simulée à 5557 Mio,
soit un Mio sous le seuil de la politique.

Le client a bloqué la requête avant tout
appel de génération.

La mémoire GPU physique n'a pas été
volontairement saturée.

### Compatibilité quantique GPU

Après les inférences locales, le moteur scientifique
existant a exécuté deux simulations quantiques.

| Tâche | Qubits | Mesures | Durée |
|---|---:|---:|---:|
| Etat de Bell | 2 | 4096 | 261.695 ms |
| GHZ | 26 | 4096 | 794.633 ms |

Les deux simulations passent la validation
scientifique indépendante.

Les deux enregistrements scientifiques sont
vérifiés dans une base SQLite temporaire isolée.

La base temporaire passe le contrôle
d'intégrité SQLite.

Ces calculs sont déclenchés par le protocole
expérimental Python et non par le LLM.

### Synthèse de qualification

| Contrôle | Résultat |
|---|---:|
| Tests permanents | 477/477 |
| Nouveaux tests des contrats | 14 |
| Nouveaux tests du client | 16 |
| Inférences structurées réelles | 3/3 |
| Refus contrôlé des ressources | PASS |
| Exécutions quantiques GPU | 2/2 |
| Archives scientifiques temporaires | 2/2 |
| Mesures quantiques simulées | 8192 |
| Capacité GHZ maximale qualifiée | 26 qubits |
| Déchargement du modèle | PASS |
| Mémoires habituelles préservées | PASS |
| Preuves précédentes préservées | PASS |
| Empreinte système | PASS |
| Nouvelles dépendances Python | 0 |

## Interface Python

Avec le serveur Ollama de référence actif,
le modèle installé et les ressources disponibles :

    from core.llm_contract import compile_request
    from core.llm_client import LocalLLMClient

    request = compile_request({
        "prompt": "Calculate 12 times 9.",
        "system": "Return a JSON object with integer answer."
    })

    report = LocalLLMClient().generate(request)

    if report["status"] == "success":
        print(report["response"]["output"])
    else:
        print(report["error"], report["preflight"])

Cet exemple réalise uniquement une inférence locale.

Aucun instrument scientifique n'est invoqué
automatiquement.

## Preuves expérimentales

    results/exp_032_operational_validation.json

SHA-256 :

    ea8323166e81b153737d500fdad23a65b100b80d96d666032bdd4c77da31369f

## Reproductibilité

Tests logiciels permanents :

    python -m unittest discover -s tests -q

Qualification opérationnelle :

    python -m benchmarks.exp_032_operational_validation

Utiliser une copie de travail distincte
sans le rapport de qualification EXP 032 existant.

Le runtime, l'empreinte du modèle, le matériel
et l'empreinte système doivent correspondre
à la configuration de référence.

Les rapports expérimentaux précédents
doivent rester inchangés.

## Limites

- Qualification de la configuration locale de référence.
- Trois cas simples d'inférence structurée.
- Aucune qualification générale du raisonnement.
- Les limites en octets ne garantissent pas le contexte tokenisé.
- L'adresse HTTP locale ne constitue pas une authentification.
- L'empreinte déclarée ne certifie pas indépendamment les poids.
- Aucune réservation effective de mémoire.
- Verrou limité au processus Python.
- Les applications externes peuvent modifier les ressources.
- Les timeouts réseau ne sont pas des délais globaux absolus.
- L'annulation côté serveur après timeout n'est pas garantie.
- Aucune qualification d'exécution simultanée LLM et calcul GPU.
- Aucun pilotage automatique des instruments.
- Aucune qualification de processeur quantique physique.
- Aucun RAG documentaire intégré à ce stade.

## Conclusion

Le modèle de langage local est désormais
accessible par une interface Python permanente
avec contrôle préalable des ressources.

L'exécution scientifique reste indépendante
de la génération du modèle de langage.

Prochaine expérience :

EXP 033 — Génération augmentée par la recherche scientifique.
