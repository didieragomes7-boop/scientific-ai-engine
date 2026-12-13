# EXP 019 — Scientific Workload Planning

Scientific AI Engine
Development version: 0.2.0
Validation date: 2026-12-13

[Version française](EXP_019_WORKLOAD_PLANNING_FR.md)

## Objective

Introduce scientific workload estimation and execution
planning before launching a quantum simulation.

## EXP 019-A — Execution Planner

- Planning mode exposed through the --plan CLI argument.
- CPU/GPU resource feasibility assessment.
- Evidence-based device selection in AUTO mode.
- Scientific sampling preflight.
- No quantum simulation during planning.
- No execution history records created during planning.
- Eight additional permanent tests.

Example:

    python main.py ghz --device AUTO \
        --qubits 20 --shots 4096 --plan

## EXP 019-B — Workload Estimator

The independent WorkloadEstimator module provides:

- State-space dimension.
- Theoretical statevector memory requirements.
- Maximum possible distinct measurement outcomes.
- Logical measured bits before aggregation.
- Statistical sampling requirements.
- Suggested shot-count corrections.
- CPU and GPU memory budget estimates.
- Maximum theoretical qubits within the memory budget.
- Ten additional permanent tests.

For uniform superposition, the current statistical
validation method requires:

    minimum_shots = 5 * 2**qubits

With the current limit of one million shots, this
criterion can be satisfied up to 17 qubits.

## EXP 019-C — Operational Validation

Two additional lifecycle tests validate:

- Fresh resource assessment before execution.
- AUTO device fallback after simulated GPU loss.

Real operational results:

| Workload | Shots | Planning | Execution |
|---|---:|---|---|
| GHZ 20 AUTO | 4096 | Accepted | GPU PASS |
| GHZ 20 CPU | 4096 | Accepted | CPU PASS |
| Superposition 12 | 4096 | Rejected | Not executed |
| Superposition 12 | 20480 | Accepted | CPU PASS |
| Superposition 20 | 1000000 | Rejected | Not executed |

The explicit CPU execution used a six-thread limit.

The suggested correction for the 12-qubit
superposition was applied explicitly by the
experimental validation script.

## Consolidated Results

| Phase | New tests | Total tests |
|---|---:|---:|
| EXP 018 baseline | - | 129 |
| EXP 019-A | 8 | 137 |
| EXP 019-B | 10 | 147 |
| EXP 019-C | 2 | 149 |

- Permanent software tests: 149/149.
- New permanent tests: 20.
- Operational plans: 5.
- Accepted plans: 3.
- Expected rejected plans: 2.
- Real quantum simulations: 3.
- Scientific validation: 3/3.
- Total simulated shots: 28,672.
- Planning history writes: 0.
- Temporary execution history records: 3.
- System fingerprint verification: PASS.
- Detected software regressions: 0.

## Reproduction

    python -m unittest discover -s tests -v

Operational validation:

    python -m benchmarks.exp_019_operational_validation

The operational script refuses to overwrite an existing
experimental report. Preserve the archived report before
attempting a new run in a separate working copy.

## Experimental Evidence

    results/exp_019_operational_validation.json

SHA-256:

    e2a2c0d46054b09c05d19b85ed8ad870825078c3a5b86cbc3ff486a25211e1ac

## Limitations

Planning does not reserve hardware resources or guarantee
successful execution or scientific validation.

Memory estimates describe the statevector alone and
exclude additional simulator allocations.

The engine retains its 20-qubit and one-million-shot
execution limits.

Parameter corrections are suggested, not automatically
applied by the production engine.

Direct execution remains available without a prior plan.
Sampling preflight is not a mandatory execution gate.

Planning does not create execution history records but
may initialize local SQLite databases.

The operational validation covers the tested workloads,
not all possible scientific workloads.

## Conclusion

EXP 019 establishes an operational planning-to-execution
foundation for future scientific workflow orchestration.

The project remains under development toward V1.0.
