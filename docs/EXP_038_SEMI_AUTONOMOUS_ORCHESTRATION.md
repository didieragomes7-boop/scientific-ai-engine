# EXP 038 — Semi-Autonomous Scientific Orchestration

## Status

Operational qualification: PASSED.

Development branch: development/v1.0.0.

Stable baseline: v0.5.0.

Previous qualified experiment: EXP 037.

## Objective

Introduce controlled sequential orchestration of multiple
scientific requests within a single immutable scientific plan.

Reuse the existing scientific intent engine, unified session,
scientific instruments and authorization boundaries.

## Implementation

### EXP 038-A — Scientific orchestration contract

Implemented ScientificPlan with:

- Immutable canonical JSON representation.
- SHA-256 plan fingerprint.
- Unique step identifiers.
- A maximum of eight ordered steps.
- Explicit expected actions and scientific tasks.
- Strict schema and question validation.
- No embedded execution authorization.

### EXP 038-B — Sequential scientific orchestrator

Implemented ScientificOrchestrator with:

- Dedicated intent session per orchestration instance.
- Unique run identifier.
- Ordered step progression.
- Explicit calculation approval boundaries.
- Approval binding to run, plan, step and proposal.
- Defensive state snapshots.
- Terminal interruption after failed operations.
- No automatic retry after uncertain outcomes.

Supported states:

- ready
- running
- awaiting_approval
- completed
- interrupted

Text generation and documentary stages may advance sequentially.

Every scientific calculation requires a separate explicit approval.
After an approved calculation, a new advance call is required
before processing subsequent steps.

### EXP 038-C — Operational qualification

Executed one eight-step multidisciplinary program and four
negative reference programs using the actual local model
and scientific instruments.

No scientific computation was replaced with a mock.

## Qualification results

| Metric | Result |
|---|---:|
| Permanent software tests | 666/666 |
| New permanent tests in EXP 038 | 32 |
| New permanent tests since v0.5.0 | 112 |
| Qualified programs | 5/5 |
| Completed multidisciplinary programs | 1 |
| Correctly interrupted programs | 4 |
| Maximum qualified plan steps | 8 |
| Reference steps attempted | 12 |
| Completed program steps | 8 |
| Real model inferences | 23 |
| Explicit control requests | 21 |
| Qualified scientific tools | 6 |
| Qualified scientific instruments | 4 |
| Validated scientific executions | 6 |
| Verified scientific archives | 6 |
| Simulated quantum shots | 8192 |
| Maximum qualified GHZ qubits | 26 |

## Scientific reference program

| Step | Operation | Instrument |
|---|---|---|
| 1 | Direct arithmetic | Local LLM |
| 2 | Quark-gluon plasma documentation | RAG |
| 3 | Matrix multiplication | NumPy |
| 4 | Linear regression | SciPy |
| 5 | Symbolic differentiation | SymPy |
| 6 | Symbolic integration | SymPy |
| 7 | Bell state, 2 qubits, 4096 shots | Qiskit Aer CPU |
| 8 | GHZ state, 26 qubits, 4096 shots | Qiskit Aer GPU |

The direct answer was verified as integer 45.

The documentary answer was verified as jet quenching
with the expected CERN reference.

All six scientific results were independently checked
and their SQLite archives verified.

## Negative reference programs

| Program | Expected interruption | Result |
|---|---|---|
| Missing quantum parameter | Clarification required | PASS |
| Documentary abstention | Insufficient evidence | PASS |
| Explicit discard | Proposal discarded | PASS |
| Planned task mismatch | Proposal cleanup | PASS |

No later step was executed in the interrupted programs.

## Observed authorized-phase durations

| Scientific task | Duration |
|---|---:|
| Matrix multiplication | 58 ms |
| Linear regression | 325 ms |
| Symbolic differentiation | 89 ms |
| Symbolic integration | 60 ms |
| Bell simulation | 133 ms |
| GHZ simulation | 822 ms |

Combined observed duration: 1.487 seconds.

These are individual authorization-to-report observations,
including validation and persistence, rather than statistical
benchmarks or complete end-to-end orchestration timings.

## Verified operational boundaries

- No scientific execution before explicit approval.
- Separate authorization for each scientific calculation.
- Cross-step and cross-program approval isolation.
- Incorrect proposal identity and digest rejection.
- Single-use authorization and replay rejection.
- Planned task mismatch cleanup.
- Interruption after documentary abstention.
- Interruption after missing parameter clarification.
- Proposal discard and terminal state protection.
- SQLite integrity and scientific archive verification.
- Knowledge database preservation.
- Production memory preservation.
- Historical evidence preservation.
- Model unloading and system fingerprint consistency.

## Experimental evidence

Operational report:

results/exp_038_operational_validation.json

SHA-256:

3abbae3a6b4e0465e14a8dc34db7a76e4847a4bb3dfc50a937c5ae53ec7a590b

Reproducible qualification protocol:

benchmarks/exp_038_operational_validation.py

## Limitations

Plans are supplied by trusted caller code rather than
autonomously generated by the language model.

Orchestration state is maintained in memory.

Expected action comparison occurs after intent routing.
Unexpected text generation can therefore occur before interruption,
but does not grant scientific execution authority.

The qualification does not establish general intent accuracy,
dynamic replanning, result dependency resolution, persistent resume,
concurrent execution or unrestricted autonomous execution.

Approvals were provided by the experimental protocol after exact
reference proposal comparison, not by an interactive human interface.

The quantum experiments used a simulator, not a physical QPU.

The authorization mechanism is a trusted-caller control boundary,
not an independent authentication or security sandbox.

No new instruments or dependencies were introduced.

## Next experiment

EXP 039 — Operational Robustness.
