# EXP 017 — Scientific Reliability

## Project

Scientific AI Engine
Development version: 0.2.0
Validation date: 2026-12-13

[Version française](EXP_017_SCIENTIFIC_RELIABILITY_FR.md)

## Objective

Strengthen the reliability of the experimental knowledge
pipeline through dedicated permanent software tests.

## EXP 017-A — Profile Importer

12 dedicated tests:

- Verified and historical profile imports.
- Idempotent imports.
- Benchmark provenance verification.
- System fingerprint verification.
- Unsupported profile version rejection.
- Configuration consistency.
- Invalid qubit type rejection.
- Exact knowledge retrieval.
- Transaction rollback after partial insertion.

The rollback test confirms that a forced SQLite insertion
failure does not leave partially imported knowledge.

## EXP 017-B — Knowledge Guards

15 dedicated tests:

- CompatibilityGuard: 4 tests.
- AdmissibilityGuard: 11 tests.

Validated conditions include:

- Exact system fingerprint compatibility.
- Missing and incompatible fingerprints.
- CPU and GPU performance thresholds.
- Maximum timing coefficient of variation.
- Invalid numerical types, NaN and infinity.
- Invalid statistical ranges.
- Historical and ineligible profiles.
- Missing or modified benchmark evidence.
- Inconsistent device recommendations.

## EXP 017-C — Evidence Validator

15 dedicated tests covering all 12 evidence checks:

1. Benchmark hash.
2. System fingerprint.
3. Configuration.
4. Sample count.
5. CPU source statistics.
6. CPU profile statistics.
7. GPU source statistics.
8. GPU profile statistics.
9. Median speedup.
10. Paired speedup.
11. Paired wins.
12. CPU thread count.

Additional scenarios include ambiguous source evidence,
invalid timing samples, unreadable files and independent
statistical calculations.

## Results

| Phase | New tests | Total tests |
|---|---:|---:|
| EXP 016 baseline | - | 81 |
| EXP 017-A | 12 | 93 |
| EXP 017-B | 15 | 108 |
| EXP 017-C | 15 | 123 |

- New permanent tests: 42.
- Full regression suite: 123/123.
- Last observed regression runtime: 1.715 seconds.
- Detected regressions: 0.
- Python compilation: PASS.
- Production source modifications in A-C: 0.

## Reproduction

From the repository root, activate a compatible Python
environment and execute:

    python -m unittest discover -s tests -v

Dedicated test files:

    tests/test_profile_importer.py
    tests/test_knowledge_guards.py
    tests/test_evidence_validator.py

Tests use temporary databases and benchmark copies.

## Limitations

Passing tests demonstrate the tested behavior, not
exhaustive correctness or formal verification.

Evidence validation compares declared system fingerprints
but does not independently recompute every fingerprint
from its configuration.

SHA-256 consistency checks are not cryptographic
authentication of the origin of experimental data.

The current evidence validator is tied to the supported
benchmark schema.

Concurrent execution, independent installation and
broader scientific workloads require further validation.

## Conclusion

EXP 017 strengthens the reliability of the experimental
knowledge pipeline without changing the production engine.

The project remains under development toward version 1.0.
