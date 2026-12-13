# EXP 020 — Controlled Computational Scaling

Scientific AI Engine
Development version: 0.2.0

[Version française](EXP_020_COMPUTATIONAL_SCALING_FR.md)

## Objective

Extend the operational quantum simulation capacity
beyond 20 qubits using experimental evidence and
a conservative memory safety policy.

## EXP 020-A — Memory Scaling Probe

Eight GHZ simulations were executed in isolated
Python processes using double precision and 4096 shots.

| Qubits | Statevector MiB | CPU peak RSS MiB | GPU observed delta MiB |
|---:|---:|---:|---:|
| 20 | 16 | 308.13 | 133 |
| 22 | 64 | 356.74 | 133 |
| 24 | 256 | 548.73 | 391 |
| 26 | 1024 | 1316.59 | 1199 |

Results:

- Scientific validation: 8/8.
- Simulated shots: 32768.
- Maximum validated CPU qubits: 26.
- Maximum validated GPU qubits: 26.
- System fingerprint verification: PASS.
- Production execution limits unchanged during the probe.

The experimental probe used direct simulator access,
without changing the production engine.

## EXP 020-B — Controlled Scaling Policy

The ScalingPolicy module introduces a restricted
extension beyond the original 20-qubit limit.

Supported extended configurations:

- Task: GHZ.
- Qubits: 22, 24 or 26.
- Precision: double.
- Shots: 4096.
- CPU configuration: native.
- Device selection: CPU, GPU or AUTO.

Conservative memory requirement:

    required_bytes = 3 * statevector_bytes + 512 * 1024**2

The existing 20 percent memory reserve is retained.

For 26 qubits, the required available memory budget
after reserve is 3584 MiB.

GPU execution additionally requires sufficient host RAM.

The policy is integrated into:

- ScientificEngine.
- WorkloadEstimator.
- QuantumEngine.

Extended workloads undergo a second resource assessment
inside QuantumEngine before simulation.

Thirteen additional permanent software tests were added.

## EXP 020-C — Operational Validation

Seven simulations were executed through the production
engine with planning, resource checks, scientific
validation and temporary SQLite persistence enabled.

| Qubits | Device | Engine time s | Validation |
|---:|---|---:|---|
| 22 | CPU | 0.773949 | PASS |
| 22 | GPU | 0.347662 | PASS |
| 24 | CPU | 0.525679 | PASS |
| 24 | GPU | 0.199016 | PASS |
| 26 | CPU | 2.439038 | PASS |
| 26 | GPU | 0.529469 | PASS |
| 26 | AUTO to GPU | 0.506064 | PASS |

Operational results:

- Accepted plans: 7.
- Expected rejected plans: 4.
- Successful simulations: 7/7.
- Validated simulated shots: 28672.
- Temporary execution history records: 7.
- Maximum validated CPU qubits: 26.
- Maximum validated GPU qubits: 26.
- System fingerprint verification: PASS.
- Original experimental evidence unchanged: PASS.
- Reported operational errors: 0.

AUTO execution at 26 qubits used the
qubit_threshold_v1 decision policy.

## Consolidated results

| Phase | New tests | Total tests |
|---|---:|---:|
| EXP 019 baseline | - | 149 |
| EXP 020-A | 0 | 149 |
| EXP 020-B | 13 | 162 |
| EXP 020-C | 0 | 162 |

- Permanent software tests: 162/162.
- New permanent tests: 13.
- Validated simulations in phases A and C: 15/15.
- Total validated simulated shots: 61440.
- Detected software regressions: 0.
- Maximum supported extended GHZ qubits: 26.
- Maximum state-space dimension: 67108864 amplitudes.

The extension increases the maximum supported GHZ
state-space dimension by a factor of 64.

## Usage

Planning:

    python main.py ghz --device AUTO \
        --qubits 26 --shots 4096 --plan

Execution:

    python main.py ghz --device AUTO \
        --qubits 26 --shots 4096

Explicit GPU execution:

    python main.py ghz --device GPU \
        --qubits 26 --shots 4096

## Reproduction

Software tests:

    python -m unittest discover -s tests -v

Experimental memory probe:

    python -m benchmarks.exp_020_memory_scaling

Operational validation:

    python -m benchmarks.exp_020_operational_validation

The experimental scripts refuse to overwrite existing
reports. Preserve the archived evidence and use a
separate working copy for new experiments.

## Experimental evidence

    results/exp_020_memory_scaling.json

SHA-256:

    6fccded07704ace9d357762272bb642299f812e448dd5023f50728a5578fc14c

    results/exp_020_operational_validation.json

SHA-256:

    2821d341b771814513ea654a8f1552e86b205a2242cdeb12abd5770fe1446bd8

## Limitations

The extension is restricted to the supported GHZ
configurations. It does not establish general-purpose
26-qubit simulation capacity.

Memory estimates and repeated resource checks do not
reserve resources or guarantee protection against
out-of-memory conditions.

GPU telemetry describes device-wide memory usage.
Short allocation peaks may be missed.

CPU peak RSS includes process and library allocations,
not exclusively the statevector.

The operational engine performs resource checks but
does not continuously monitor allocations as the
experimental probe does.

Individual timing measurements do not establish
statistically robust performance profiles.

Measurements were performed on one hardware and
software configuration. Cross-system qualification
remains necessary.

The fixed simulator seed does not provide independent
quantum sampling experiments.

Z-basis correlations do not constitute complete
quantum state certification.

## Conclusion

EXP 020 establishes controlled computational scaling
with validated GHZ simulations up to 26 qubits.

The experiment completes the planned computational
scaling work before the V0.2.0 release assessment.
