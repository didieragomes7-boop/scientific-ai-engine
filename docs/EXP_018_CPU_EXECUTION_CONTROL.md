# EXP 018 — CPU Execution Control

Scientific AI Engine
Development version: 0.2.0
Validation date: 2026-12-13

[Version française](EXP_018_CPU_EXECUTION_CONTROL_FR.md)

## Objective

Expose explicit CPU execution configuration and evaluate
whether historical CPU optimization profiles provide
measurable benefits in the operational scientific engine.

## EXP 018-A — Implementation

- Optional CPU thread limit in QuantumEngine.
- CPU thread capacity validation.
- Configuration-specific simulator cache isolation.
- ScientificEngine integration.
- CLI argument: --cpu-threads.
- Six additional permanent software tests.

Example:

    python main.py ghz --device CPU --qubits 20 \
        --shots 4096 --cpu-threads 6

The execution successfully passed scientific validation
with 4096 shots and perfect Z-basis GHZ correlation.

The thread parameter represents a maximum thread limit,
not a guarantee of actual simultaneous thread usage.

## EXP 018-B — Benchmark 006

GHZ circuits, double precision, 4096 shots.

| Qubits | Threads | Default ms | Configured ms | Speedup |
|---:|---:|---:|---:|---:|
| 12 | 4 | 77.209 | 69.910 | 1.1044 |
| 15 | 4 | 72.489 | 68.419 | 1.0595 |
| 18 | 6 | 75.535 | 77.090 | 0.9798 |
| 20 | 6 | 101.014 | 105.427 | 0.9581 |

- Total executions: 264.
- Measured executions: 240.
- Total simulated shots: 1,081,344.
- Scientific validation: PASS.
- System fingerprint verification: PASS.
- Optimization candidates: 1/4.

Configured execution reduced timing variability in all
four configurations during this benchmark.

## EXP 018-C — Benchmark 007

The GHZ 12-qubit candidate was evaluated in two
additional Python processes.

| Metric | Session 43 | Session 44 |
|---|---:|---:|
| Wall speedup | 1.1124 | 1.0968 |
| Paired wall speedup | 1.0801 | 1.0690 |
| Engine speedup | 0.9887 | 0.9953 |
| Paired engine speedup | 1.0025 | 0.9836 |
| Wall wins | 25/30 | 26/30 |
| Engine wins | 15/30 | 12/30 |

- Total executions: 132.
- Measured executions: 120.
- Total simulated shots: 540,672.
- Qualified sessions: 0/2.

Decision: ABSTAIN_KEEP_CPU_DEFAULT.

## Consolidated results

- Permanent software tests: 129/129.
- New permanent tests: 6.
- Benchmark executions: 396.
- Measured executions: 360.
- Total simulated shots: 1,622,016.
- Measured simulated shots: 1,474,560.
- Detected software regressions: 0.

## Architectural decision

Explicit CPU thread configuration remains available.

Automatic CPU thread optimization is not enabled because
the measured benefits did not satisfy the qualification
criteria across both confirmation sessions.

Existing adaptive CPU/GPU selection remains unchanged.

## Limitations

The configured mode modifies several Aer parallelization
options, not only the maximum thread count.

Wall time includes temporary SQLite persistence.
The observed wall-time advantage cannot be attributed
solely to CPU computation.

Measurements were performed on one system over a limited
experimental period.

The fixed simulator seed supports timing comparisons,
not independent quantum sampling experiments.

Z-basis correlation is not complete quantum state
certification.

## Experimental evidence

- results/benchmark_006.json
- results/benchmark_007.json

## Conclusion

EXP 018 adds operational CPU execution control while
preserving an evidence-based abstention policy.

The project remains under development toward V1.0.
