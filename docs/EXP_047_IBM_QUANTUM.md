# EXP 047 — IBM Quantum Integration

## Objective

Integrate physical quantum measurement retrieval,
scientific validation and persistence into Scientific AI Engine.

## Execution environment

- Qiskit 2.6.3.
- IBM Quantum Runtime 0.52.1.
- IBM Fez, Heron r2, 156 physical qubits.
- Physical qubits used: 0 and 1.
- One remote job containing two Bell measurement circuits.
- 1024 shots per measurement basis.

## Scientific results

| Metric | Result |
|---|---:|
| Total physical shots | 2048 |
| ZZ correlation | 0.908203125 |
| XX correlation | 0.92578125 |
| Correlation sum | 1.833984375 |
| Separable bound | 1.0 |
| Statistical lower bound at 95% | 1.725808226087357 |
| Entanglement witness | Positive |

The witness assumes trusted measurements, comparable
state preparation and independent sampling.

## Engine integration

- Module: ibm_quantum.
- Task: ibm_bell_job_analysis.
- Read-only retrieval of an existing IBM job.
- Exact comparison with historical measurement counts.
- Independent recomputation of scientific metrics.
- Local circuit and evidence SHA256 verification.
- Scientific persistence through SQLite.

## Operational qualification

| Metric | Result |
|---|---:|
| Permanent tests passed | 790 |
| New permanent tests | 15 |
| Extended modules | 7 |
| Extended tasks | 21 |
| Verified physical shots | 2048 |
| Verified SQLite archives | 1 |
| New jobs submitted during integration | 0 |
| Engine execution time | 6.556576 s |

## Scope and limitations

The engine retrieves existing physical quantum results.
Direct engine-controlled QPU submission is not qualified.

The separate hardware benchmark uses a deprecated
server-side SamplerV2 implementation.

The local QPY circuit digest was verified, but the circuit
was not independently compared with server-side inputs.

No full quantum state tomography, CHSH test, device-independent
certification or LLM-controlled hardware execution was performed.

Credentials, private job identifiers and private evidence
remain outside the public qualification report.

The default V1.0.0 catalog remains unchanged.

## Evidence

[Operational qualification report](../results/exp_047_ibm_qualification.json)

Next experiment: EXP 048 — Point Zero global qualification.
