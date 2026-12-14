# EXP 028 — Scientific Knowledge Retrieval

Scientific AI Engine V0.4.0-dev

[Version française](EXP_028_KNOWLEDGE_RETRIEVAL_FR.md)

## Objective

Implement deterministic scientific document retrieval
with normalized queries, lexical relevance ranking,
source provenance and document integrity verification.

Preserve the existing scientific instruments,
database schema and independent memory architecture.

## EXP 028-A — Scientific Query Contract

Component: knowledge/query.py

Capabilities:

- Immutable structured knowledge queries.
- Unicode NFC normalization and case folding.
- Unicode letter and number tokenization.
- Preservation of accents and scientific letters.
- Deduplication of query terms.
- ALL and ANY matching modes.
- Optional documentary source-type filtering.
- Controlled query and result limits.

| Parameter | Limit |
|---|---:|
| Query size | 512 UTF-8 bytes |
| Distinct terms | 16 |
| Default results | 5 |
| Maximum results | 20 |

ALL mode requires every distinct query term.
ANY mode requires at least one matching term.

New permanent tests: 14.
Total permanent tests: 368.

## EXP 028-B — Scientific Search and Ranking

Component: knowledge/retrieval.py

Ranking method:

    lexical_coverage_weighted_v1

The search compares complete normalized tokens
against document titles, content and publishers.

| Matching field | Weight |
|---|---:|
| Title | 5 |
| Content | 3 |
| Publisher | 1 |

Each distinct matching term contributes once
per field, regardless of repetition.

Ranking priorities:

1. Number of distinct matched terms, descending.
2. Weighted lexical score, descending.
3. Document identifier, ascending.

Every document in the searchable corpus is
validated before filtering or ranking.

Corruption causes the search to fail rather than
silently returning incomplete results.

Search uses a read-only SQLite connection and
a consistent read transaction.

The existing knowledge database schema is preserved.

### Python interface

    from knowledge.query import compile_query
    from knowledge.retrieval import KnowledgeRetriever

    query = compile_query({
        "text": "quantum entanglement",
        "match_mode": "all",
        "limit": 5
    })

    report = KnowledgeRetriever().search(query)

Returned results contain document content,
source metadata, document checksums, matched
terms, field matches and lexical scores.

A missing knowledge database returns an empty
result without creating a new database.

New permanent tests: 18.
Total permanent tests: 386.

## EXP 028-C — Operational Qualification

Protocol:

    benchmarks/exp_028_operational_validation.py

The qualification uses eight synthetic reference
documents and ten independently specified
expected lexical rankings.

| Control | Result |
|---|---:|
| Reference documents | 8 |
| Validated retrieval cases | 10/10 |
| Exact expected rankings | 10/10 |
| Deterministic ordering | PASS |
| Source metadata preservation | PASS |
| Unicode matching | PASS |
| Whole-token matching | PASS |
| Empty result behavior | PASS |
| Corruption detection | PASS |
| Read-only retrieval | PASS |
| Production memories preserved | PASS |
| System fingerprint verification | PASS |
| Previous experimental evidence | PASS |

### Reference measurements

| Query case | Observed time |
|---|---:|
| ALL terms | 1.184 ms |
| ANY terms | 0.762 ms |
| Source filter | 0.612 ms |
| Result limit | 0.728 ms |
| Unicode | 0.833 ms |
| Mathematics | 0.710 ms |
| Deterministic tie | 0.711 ms |
| Whole-token boundary | 0.687 ms |
| No match | 0.667 ms |
| Particle physics | 0.730 ms |

Mean observed time: 0.7624 ms.

### Corpus capacity qualification

| Indicator | Observed result |
|---|---:|
| Tested corpus size | 1024 documents |
| Matching documents | 1024 |
| Returned documents | 20 |
| Import duration | 3.733 s |
| Search duration | 73.002 ms |
| Corpus of 1025 documents | Rejected |
| Overflow database preserved | PASS |

The 1024-document boundary applies to search,
not to the underlying storage capacity.

Measurements were collected with short synthetic
documents on the existing reference hardware.

No statistical performance distribution or
maximum-content stress test is claimed.

### Retrieval relevance

The experimental report records precision and
recall relative to predefined synthetic relevance
sets and the configured result limit.

An exact expected ranking on this corpus does
not establish general scientific relevance.

## Software validation

| Phase | New tests | Total tests |
|---|---:|---:|
| EXP 027 baseline | - | 354 |
| EXP 028-A | 14 | 368 |
| EXP 028-B | 18 | 386 |
| EXP 028-C | 0 | 386 |

New permanent tests: 32.
Total V0.4.0 additions: 59 permanent tests.

All 386 tests passed.
Python dependency verification passed.

Registered modules: 5.
Registered scientific tasks: 15.
Integrated scientific instruments: 4.

No new external dependency.

## Experimental evidence

    results/exp_028_operational_validation.json

SHA-256:

    a6944d834c47cc18dd498a18307cc998a990048958b6f7463e1308d1bb22f476

## Reproduction

    python -m unittest discover -s tests -q
    python -m benchmarks.exp_028_operational_validation

Use a separate working copy without the
existing EXP 028 report.

The qualification refuses to overwrite
existing experimental evidence.

## Limitations

- All qualification documents are synthetic.
- No external source has been authenticated.
- Lexical scores do not measure scientific truth.
- No semantic understanding or synonym expansion.
- No embeddings or vector database.
- No specialized search index.
- Accents are preserved; accent-free variants may differ.
- Case folding can merge case-sensitive scientific symbols.
- Isolated mathematical operators are not searchable tokens.
- Search rejects corpora larger than 1024 documents.
- Maximum-size document performance is not qualified.
- Source metadata remains declarative.
- No language model or generated scientific answer.

## Conclusion

EXP 028 establishes controlled local knowledge retrieval
as a foundation for future scientific knowledge integration.

Next experiment:

EXP 029 — Scientific Source Acquisition.
