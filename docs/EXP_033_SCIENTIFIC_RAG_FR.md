# EXP 033 — Génération augmentée par la recherche scientifique

Scientific AI Engine V0.5.0-dev

[English version](EXP_033_SCIENTIFIC_RAG.md)

## Objectif

Connecter le système de connaissances scientifiques
à l'interface du modèle de langage local qualifié.

Le système recherche des documents, construit
un contexte borné, génère une réponse locale
et contrôle les références citées.

L'exécution scientifique reste indépendante.

## EXP 033-A — Contexte scientifique RAG

Composant :

    knowledge/rag.py

Méthode :

    bounded_scientific_rag_v1

Le constructeur de contexte utilise la recherche
lexicale déterministe existante.

La question et les mots-clés sont séparés.

| Propriété | Limite |
|---|---:|
| Taille de la question | 1024 octets UTF-8 |
| Références par défaut | 2 |
| Références maximales | 3 |
| Taille du prompt généré | 4096 octets UTF-8 |
| Contexte demandé au modèle | 4096 tokens |
| Limite de génération | 256 tokens |

Les empreintes documentaires, les empreintes
du contenu, la pertinence et le classement
sont contrôlés avant la préparation du contexte.

L'absence de document ou un contexte trop
volumineux bloque la génération.

Le constructeur ne tronque pas silencieusement
les documents.

Les références reçoivent des identifiants
locaux tels que S1, S2 et S3.

Tests permanents du contexte après correction : 14.

## EXP 033-B — Génération documentaire contrôlée

Composant :

    knowledge/rag_generation.py

Méthode :

    controlled_scientific_rag_generation_v1

Le moteur RAG utilise le LocalLLMClient qualifié.

La réponse du modèle doit contenir exactement
trois champs :

- status
- answer
- citations

Une réponse documentée exige un texte non vide
et au moins une citation valide.

Une abstention exige un texte non vide
et une liste de citations vide.

Les citations inconnues ou dupliquées sont rejetées.

Les métadonnées et URL sont récupérées depuis
les documents retrouvés, non générées par le modèle.

Les contrôles des ressources, de l'identité
du modèle et du déchargement doivent réussir.

La validité des citations ne démontre ni
la fidélité sémantique ni la justesse scientifique.

Tests permanents de génération après correction : 17.

## EXP 033-C — Qualification opérationnelle

Runtime de référence : Ollama 0.17.7.

Modèle :

    qwen3:4b-instruct-2507-q4_K_M

GPU : NVIDIA GeForce RTX 3060 Ti.

Le corpus original de cinq documents a été
reconstruit dans une base SQLite temporaire isolée.

### Echec initial de l'abstention

La première qualification a produit cinq
réponses scientifiques correctes.

La sixième génération a retourné :

    {"status":"insufficient_evidence","answer":"","citations":["S1"]}

Deux exigences étaient violées :
une réponse non vide et des citations absentes.

Le validateur existant a rejeté cette réponse.

La première qualification n'a donc pas produit
de rapport opérationnel positif.

Cette observation figure dans la sortie du terminal.
Le rapport JSON final décrit la qualification réussie.

### EXP 033-C.1 — Renforcement du contrat d'abstention

Le prompt système RAG a été renforcé avec
un exemple explicite d'abstention :

    {"status":"insufficient_evidence","answer":"Insufficient evidence in the supplied documents.","citations":[]}

Deux tests de non-régression ont été ajoutés :

- Vérifier la présence de l'exemple explicite.
- Rejeter la réponse invalide initialement observée.

Le validateur et les critères d'acceptation
scientifique n'ont pas été assouplis.

Le cas initialement en échec a été requalifié
avec succès avant la qualification complète.

### Résultats scientifiques finaux

| Source | Attendu | Observé | Durée | Génération |
|---|---|---|---:|---:|
| CERN | jet quenching | jet quenching | 3.822 s | 105.14 tokens/s |
| IBM Quantum Learning | 4 | 4 | 3.961 s | 105.42 tokens/s |
| NumPy | @ | @ | 3.984 s | 103.64 tokens/s |
| SciPy | least squares | least squares | 3.709 s | 105.29 tokens/s |
| SymPy | diff | diff | 3.755 s | 101.30 tokens/s |

Les cinq réponses attendues sont validées.

Les cinq références citées sont résolues
et vérifiées contre les documents originaux.

Moyenne arithmétique des cinq vitesses :
104.158 tokens/s.

Durée cumulée : 19.231 secondes.

Ces mesures excluent le cas d'abstention.

### Abstention documentaire

Le résumé CERN fourni ne précisait aucune
température numérique exacte du plasma en MeV.

Le modèle a retourné insufficient_evidence,
une réponse non vide et aucune citation.

Ce cas précis d'abstention est validé.

### Situations d'échec contrôlées

| Situation | Résultat |
|---|---|
| Contexte absent | Bloqué avant génération |
| Document corrompu | Rejeté avant génération |
| Contexte trop volumineux | Bloqué avant génération |
| Citation inventée | Rejetée |

La citation inventée provient d'une réponse
simulée du client.

### Synthèse de qualification

| Contrôle | Résultat |
|---|---:|
| Tests logiciels permanents | 508/508 |
| Nouveaux tests du contexte RAG | 14 |
| Nouveaux tests de génération RAG | 17 |
| Corpus scientifique | 5/5 |
| Inférences réelles de la qualification finale | 6/6 |
| Réponses scientifiques attendues | 5/5 |
| Références résolues | 5/5 |
| Abstention documentaire | PASS |
| Situations d'échec contrôlées | 4/4 |
| Base documentaire préservée | PASS |
| Intégrité SQLite | PASS |
| Déchargement du modèle | PASS |
| Mémoires habituelles préservées | PASS |
| Preuves expérimentales préservées | PASS |
| Empreinte système | PASS |
| Nouvelles dépendances Python | 0 |

## Preuves expérimentales

    results/exp_033_operational_validation.json

SHA-256 :

    157f6e2cde7428b08d266fa59f5c7bf700d3d47aa09ae346423236dcf9c525e7

Corpus :

    examples/knowledge/scientific_foundation_001.json

Empreinte SHA-256 du corpus compilé :

    e78c8fb435cc9322640535d38f0fe9727d22c548d0691b18bd29d6beb807a53e

## Reproductibilité

Tests permanents :

    python -m unittest discover -s tests -q

Qualification opérationnelle :

    python -u -m benchmarks.exp_033_operational_validation

Utiliser une copie de travail distincte sans
le rapport de qualification EXP 033 existant.

Le runtime, l'empreinte du modèle et l'empreinte
système doivent correspondre à la référence.

Les preuves précédentes doivent rester intactes.

## Limites

- Corpus initial de cinq résumés sélectionnés.
- Recherche lexicale, sans embeddings.
- Question et mots-clés fournis séparément.
- Limites en octets sans garantie de contexte tokenisé.
- Les instructions ne garantissent pas la conformité du modèle.
- La validité des citations ne démontre pas la fidélité sémantique.
- Les sources externes ne sont pas authentifiées indépendamment.
- Cinq réponses ne qualifient pas le raisonnement général.
- Un cas d'abstention ne qualifie pas la fiabilité générale.
- Aucune comparaison causale avec une génération sans RAG.
- Aucun pilotage automatique des instruments scientifiques.
- Aucune nouvelle simulation quantique dans EXP 033.
- Exécution simultanée LLM et calcul GPU non qualifiée.

## Conclusion

Le système de connaissances scientifiques et
le modèle de langage local sont désormais reliés
par une interface documentaire bornée et contrôlée.

Prochaine expérience :

EXP 034 — Pilotage contrôlé des instruments scientifiques.
