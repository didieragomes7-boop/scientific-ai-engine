# EXP 029 — Scientific Source Acquisition

Scientific AI Engine V0.4.0-dev

[Version française](EXP_029_SOURCE_ACQUISITION_FR.md)

## Objective

Establish controlled scientific knowledge acquisition
through curated source collections, atomic imports,
document integrity verification and local retrieval.

Preserve the existing scientific instruments,
workflow architecture and independent memories.

## EXP 029-A — Source Bundle Contract

Component:

    knowledge/source_bundle.py

Reference collection:

    examples/knowledge/scientific_foundation_001.json

The source bundle contract provides:

- Versioned scientific collections.
- Immutable compiled document snapshots.
- Publisher and HTTPS domain validation.
- Duplicate identifier and URL rejection.
- Strict JSON parsing.
- Deterministic collection fingerprints.
- Maximum collection size of 32 documents.
- Maximum serialized bundle size of 1 MiB.

### Source policy

| Publisher | Authorized domain |
|---|---|
| CERN | home.cern |
| NumPy | numpy.org |
| SciPy | docs.scipy.org |
| SymPy | docs.sympy.org |
| IBM Quantum Learning | quantum.cloud.ibm.com |

Source policy compliance is not source authentication.

### Reference collection

| Publisher | Scientific subject |
|---|---|
| CERN | Quark-gluon plasma and jet quenching |
| IBM Quantum Learning | Quantum entanglement, Bell and GHZ states |
| NumPy | Matrix multiplication |
| SciPy | Linear regression |
| SymPy | Symbolic calculus |

The collection contains curated English summaries
with declared source URLs and retrieval dates.

Collection SHA-256:

    e78c8fb435cc9322640535d38f0fe9727d22c548d0691b18bd29d6beb807a53e

New permanent tests: 15.
Total permanent tests: 401.

## EXP 029-B — Atomic Knowledge Importer

Components:

    knowledge/importer.py
    knowledge/storage.py

Import method:

    atomic_source_bundle_v1

The importer validates the complete bundle before
opening the destination database.

All documents are processed within a single
SQLite write transaction.

Capabilities:

- Atomic collection imports.
- Idempotent document reimports.
- Preservation of existing identical documents.
- Identifier conflict protection.
- Document verification before transaction commit.
- Rollback on validation or SQLite write failure.
- Searchable corpus capacity enforcement.

The existing single-document storage interface
and database schema are preserved.

The importer rejects transactions that would
exceed the 1024-document searchable corpus limit.

### Python interface

    from pathlib import Path
    from knowledge.source_bundle import parse_bundle
    from knowledge.storage import KnowledgeStorage
    from knowledge.importer import KnowledgeImporter

    bundle = parse_bundle(
        Path(
            "examples/knowledge/scientific_foundation_001.json"
        ).read_bytes()
    )

    storage = KnowledgeStorage("local_knowledge.db")
    receipt = KnowledgeImporter(storage).import_bundle(bundle)

New permanent tests: 11.
Total permanent tests: 412.

## EXP 029-C — Scientific Corpus Qualification

Protocol:

    benchmarks/exp_029_operational_validation.py

The qualification imports the curated collection
into isolated temporary SQLite databases.

| Control | Observed result |
|---|---:|
| Scientific sources represented | 5 |
| Imported documents | 5/5 |
| Idempotent reimports | 5/5 |
| Document integrity | 5/5 |
| Validated retrieval cases | 10/10 |
| Exact expected rankings | 10/10 |
| Collection import duration | 8.163 ms |
| Mean search duration | 0.898 ms |
| Source metadata preservation | PASS |
| Atomic transaction rollback | PASS |
| Corruption detection | PASS |
| Read-only retrieval | PASS |
| SQLite integrity | PASS |
| Original bundle fingerprint | PASS |
| Production databases preserved | PASS |
| System fingerprint verification | PASS |
| Previous experimental evidence | PASS |

### Cross-domain retrieval

Query:

    quantum

Expected and observed ranking:

| Publisher | Lexical score |
|---|---:|
| IBM Quantum Learning | 9 |
| CERN | 3 |

This demonstrates lexical retrieval across
scientific domains, not cross-domain reasoning.

## Software validation

| Phase | New tests | Total |
|---|---:|---:|
| EXP 028 baseline | - | 386 |
| EXP 029-A | 15 | 401 |
| EXP 029-B | 11 | 412 |
| EXP 029-C | 0 | 412 |

New permanent tests: 26.
Total additions since V0.3.0: 85.

All 412 permanent tests passed.
Python dependency verification passed.

Registered modules: 5.
Registered scientific tasks: 15.
Integrated scientific instruments: 4.

No new external dependency.

## Experimental evidence

    results/exp_029_operational_validation.json

SHA-256:

    57cd9fbbb8aa711d7ee36406befeb7493a7033d2082ea687e84ec056adae6ab9

## Reproduction

    python -m unittest discover -s tests -q
    python -m benchmarks.exp_029_operational_validation

Use a separate working copy without the existing
EXP 029 report.

The qualification refuses to overwrite
previously recorded experimental evidence.

## Limitations

- The collection contains curated summaries,
  not complete scientific publications.
- The engine does not retrieve sources over the network.
- Source metadata and retrieval dates are declarative.
- Publisher-domain checks do not authenticate content.
- Checksums verify consistency, not scientific truth.
- Import receipts are returned but not independently
  archived in a persistent collection registry.
- Qualification uses temporary databases.
- The default production knowledge database remains unchanged.
- Retrieval quality was assessed on ten predefined cases.
- Performance measurements are descriptive single-run observations.
- No semantic retrieval or language model is integrated.

## Conclusion

EXP 029 establishes controlled scientific source
admission, atomic knowledge imports and qualified
retrieval over an initial curated scientific corpus.

Next experiment:

EXP 030 — Scientific Knowledge Integration.
