# EXP 027 — Scientific Knowledge Foundation

Scientific AI Engine V0.4.0-dev

[Version française](EXP_027_KNOWLEDGE_FOUNDATION_FR.md)

## Objective

Establish an independent scientific knowledge memory
with structured documents, source provenance,
integrity verification and local persistence.

## EXP 027-A — Document Contract

Component: knowledge/document.py

- Immutable scientific documents.
- Versioned document schema.
- Source title, publisher and HTTPS URL.
- Publication and retrieval dates.
- Summary and excerpt content categories.
- Maximum content size: 64 KiB.
- Deterministic document and content SHA-256 hashes.

Validation: 14 new tests.

## EXP 027-B — Knowledge Storage

Component: knowledge/storage.py

- Independent SQLite database.
- Transactional document persistence.
- Canonical JSON serialization.
- Idempotent document imports.
- Identifier conflict protection.
- Read-only document retrieval.
- Checksum verification during retrieval.
- Detection of inconsistent modifications.

Validation: 13 new tests.

## Three-memory architecture

| Database | Responsibility |
|---|---|
| scientific_memory.db | Experiments and workflows |
| performance_memory.db | Computational performance |
| scientific_knowledge.db | Scientific documents |

## EXP 027-C — Operational Qualification

| Control | Result |
|---|---:|
| Stored documents | 4/4 |
| Retrieved documents | 4/4 |
| Idempotent imports | 4/4 |
| Corruption detection | 2/2 |
| Identifier conflict protection | PASS |
| Unicode preservation | PASS |
| Separate document revisions | PASS |
| Three-memory isolation | PASS |
| Scientific workflow | 3/3 |
| Performance profiles | 3 |
| Performance entries | 28 |
| GHZ 26 qubits GPU, 4096 shots | PASS |
| Production databases preserved | PASS |
| System fingerprint verification | PASS |
| Previous experimental evidence | PASS |

## Software validation

- Previous baseline: 327 tests.
- New permanent tests: 27.
- Total permanent tests: 354/354.
- Registered modules: 5.
- Registered tasks: 15.
- Integrated scientific instruments: 4.
- New external dependencies: none.

## Experimental evidence

    results/exp_027_operational_validation.json

SHA-256:

    e0495b900fa350a5fd13aef25f5309494623b8d0257efcdcd3e1fa2f0f2453dc

## Reproduction

    python -m unittest discover -s tests -q
    python -m benchmarks.exp_027_operational_validation

Run the qualification in a separate working copy
without the existing EXP 027 report.

## Limitations

All qualification documents are synthetic.
No external scientific source has been authenticated.

Declared source metadata does not establish authenticity.
Checksums do not establish scientific truth or prevent
coordinated replacement of documents and checksums.

Retrieval is currently identifier-based.
Revisions require separate document identifiers.

No full-text search, semantic retrieval, external
acquisition or language model is integrated yet.

## Next experiment

EXP 028 — Scientific Knowledge Retrieval.
