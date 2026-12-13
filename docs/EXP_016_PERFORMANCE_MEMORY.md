# EXP 016 — Scientific Performance Memory

## Project

Scientific AI Engine
Development version: 0.2.0
Validation date: 2026-12-13

## Objective

Implement an evidence-based adaptive CPU/GPU decision
system using persistent experimental knowledge.

## Architecture

- PerformanceMemory: SQLite knowledge storage.
- ProfileImporter: reproducible profile ingestion.
- KnowledgeRetriever: exact configuration lookup.
- CompatibilityGuard: system fingerprint verification.
- AdmissibilityGuard: provenance and statistical criteria.
- EvidenceValidator: numerical evidence verification.
- MemoryAdvisor: recommendation or abstention.
- DecisionEngine: resource-aware CPU/GPU selection.
- Hardware Snapshot: shared GPU resource capture.
- ScientificValidator: simulation result validation.

## Scientific knowledge

Validated memory inventory:

- 3 imported profiles.
- 28 knowledge entries.
- SQLite schema version 1.
- No detected database integrity errors.
- No detected foreign key errors.

Historical profiles are retained but are not automatically
eligible for adaptive device recommendations.

## Admissibility policy

- Experimental device profile version 0.2.0.
- Exact task, qubits, shots and precision matching.
- Exact system fingerprint compatibility.
- SHA-256 benchmark provenance verification.
- Minimum performance advantage factor: 1.10.
- Maximum coefficient of variation: 20 percent.
- Numerical source evidence validation.

If evidence is unavailable or inadmissible, the engine
abstains from memory-based recommendations and uses its
resource-aware default decision policy.

## Optimizations

### Hardware Snapshot

A single combined GPU query provides the information
required by resource assessment and system fingerprinting.

Dynamic GPU memory availability is captured per AUTO task.

### Persistent memory lifecycle

The KnowledgeRetriever is initialized lazily and reused
across sequential tasks within a ScientificEngine instance.

Recommendations, benchmark evidence and hardware
availability are not cached across tasks.

## Final performance benchmark

Experiment: 016-G.2.7

Configuration:

- GHZ circuit.
- 20 qubits.
- 4096 shots.
- Double precision.
- Statevector simulation.
- 3 warmup rounds.
- 30 measured rounds per execution mode.
- 90 measured executions and 9 warmup executions.

Observed median wall-clock times:

| Mode | Median time |
|---|---:|
| CPU | 83.445 ms |
| GPU | 69.394 ms |
| AUTO | 73.091 ms |

Additional results:

- AUTO decision overhead: 3.697 ms.
- Median paired overhead: 2.220 ms.
- AUTO speedup versus CPU: 1.1417.
- AUTO time reduction versus CPU: 12.408 percent.
- AUTO wins versus CPU: 24 of 30 rounds.
- Historical observed overhead reduction: 91.807 percent.

Both median overhead measures satisfy the experimental
target of 5 ms or less.

## Validation

- Permanent software tests: 81/81.
- Functional consolidation checks: 7/7.
- Scientific asset integrity checks: 8/8.
- Numerical evidence checks: 12/12.
- Final benchmark executions: 99/99.
- No detected test regressions.
- Python compilation: PASS.

## Reproduction

From the repository root, activate a compatible Python
environment with the project dependencies installed.

Reconstruct the performance knowledge database:

    python -m memory.profile_importer

Run the permanent test suite:

    python -m unittest discover -s tests -v

Inspect the reconstructed memory:

    python -m memory.performance_memory

Repeated imports of unchanged profiles are idempotent.

Local SQLite databases and virtual environments are
excluded from Git.

## Experimental evidence

Original benchmark:

    results/benchmark_005.json

Original benchmark SHA-256:

    3fa6176dae780b3f56438e07b6c850913f96c9cef968b93287d9239c49957724

Final performance report:

    results/exp_016_g_2_7_20261213T205136494478Z.json

## Limitations

- Performance results apply to the tested configuration.
- Historical timing comparisons span different sessions.
- Final CPU timing coefficient of variation: 31.42 percent.
- The six-thread historical CPU configuration is not
  explicitly enforced by the current QuantumEngine.
- Superiority over a fixed-threshold automatic strategy
  has not yet been demonstrated.
- The current execution limit is 20 qubits.
- Memory feasibility is an estimate, not an allocation
  guarantee.
- Concurrent execution and database access require
  further validation.
- GHZ measurement correlations in the Z basis do not
  constitute complete quantum-state certification.
- The engine uses rule-based adaptive decisions supported
  by experimental evidence, not autonomous learning.
- Clean-environment dependency installation has not
  been independently validated.

## Conclusion

EXP 016 establishes a reproducible, evidence-based
performance memory and a low-overhead adaptive decision
architecture on the tested system.

The experiment is ready for local version control,
subject to the final Git commit verification.
