# EXP 039 — Operational Robustness

## Status

Operational qualification: PASSED.

Development branch: development/v1.0.0.
Stable baseline: v0.5.0.
Previous qualified experiment: EXP 038.

## Objective

Strengthen proposal lifecycle management, failure classification
and controlled interruption of scientific programs.

Preserve existing authorization boundaries and prevent
automatic retries after failed or uncertain operations.

## EXP 039-A — Proposal lifecycle

Implemented authoritative proposal review across the tool
controller, scientific session, intent engine and orchestrator.

Features:

- Existing 300-second proposal validity period.
- Monotonic clock-based expiration.
- Stale proposal reconciliation.
- Expired authorization rejection.
- Busy-state preservation.
- Quarantine after inconsistent or unverifiable review state.
- No automatic retry.

Added 12 permanent regression tests.

## EXP 039-B — Operational failure handling

Introduced structured execution failure assessment.

Supported categories include:

- proposal_unavailable
- pre_execution_failure
- calculation_failure
- persistence_failure
- invalid_scientific_record
- execution_exception
- unknown_outcome

Known pre-execution failures are distinguished from failures
after scientific execution has been invoked.

Contradictory or incomplete receipts require manual review.

Successful execution receipts are checked against the
approved proposal identity, fingerprint, scientific validation
and persistence receipt.

Added 14 permanent regression tests.

## EXP 039-C — Operational qualification

The actual local language model generated scientific
proposals using the previously qualified reference questions.

Faults were injected at controlled software boundaries.
Scientific calculations were real.

| Metric | Result |
|---|---:|
| Permanent software tests | 692/692 |
| New permanent tests | 26 |
| New tests since v0.5.0 | 138 |
| Qualified programs | 9/9 |
| Correctly interrupted programs | 8 |
| Completed healthy programs | 1 |
| Client generation calls | 17 |
| Real model inferences | 16 |
| Injected transport failures | 1 |
| Explicit control requests | 16 |
| Real scientific executions | 3 |
| Verified scientific archives | 2 |
| Simulated quantum shots | 4096 |
| Maximum qualified GHZ qubits | 26 |
| Automatic retries | 0 |

## Fault qualification

| Scenario | Execution calls | Archives | Result |
|---|---:|---:|---|
| Expired approval | 0 | 0 | PASS |
| Insufficient host RAM | 0 | 0 | PASS |
| Resident model | 0 | 0 | PASS |
| Inference lock contention | 0 | 0 | PASS |
| Resource probe failure | 0 | 0 | PASS |
| Model transport failure | 0 | 0 | PASS |
| SQLite persistence failure | 1 | 0 | PASS |
| Contradictory execution receipt | 1 | 1 | PASS |
| Fresh healthy GHZ program | 1 | 1 | PASS |

The persistence failure was injected after a real calculation.
The scientific result was independently verified.

The contradictory receipt was injected after successful
calculation and persistence. Independent archive verification
confirmed the actual outcome, while the orchestrator correctly
interrupted the program and required manual review.

A fresh GHZ program subsequently completed successfully.

This was a new program, not an automatic retry or persistent
resume of a failed program.

## Verified protections

- Proposal expiration and identity consistency.
- Authorization replay rejection.
- No calculation during confirmed pre-execution failure.
- Manual review after uncertain execution outcomes.
- Terminal program protection.
- Scientific archive verification.
- SQLite integrity.
- Model unloading.
- Production memory preservation.
- Historical evidence preservation.
- Qualified source fingerprint preservation.

## Experimental evidence

results/exp_039_operational_validation.json

SHA-256:

a41bb44c14a2f0bdfa2e9859347bba2015eb5976410501d41c9f4985b545f2c7

Reproducible qualification protocol:

benchmarks/exp_039_operational_validation.py

## Limitations

The qualification uses controlled fault injection rather than
physical resource exhaustion or database corruption.

Expiration is checked during operations, not by a background
monitoring service.

Orchestration remains process-local and in-memory.
Persistent recovery and concurrent execution are not qualified.

Failure assessment relies on trusted controller reports.
It is not independent hardware attestation.

Experimental approvals are provided by trusted caller code,
not an interactive human authorization interface.

Quantum execution uses a simulator, not a physical QPU.

No new scientific instruments, model prompts or dependencies
were introduced.

## Next experiment

EXP 040 — Global V1.0 Qualification.
