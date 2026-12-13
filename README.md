# Scientific AI Engine

**Version 0.2.0 — Experimental scientific computing framework**

Author: Didier Alves Gomes

[Version française](README_FR.md)

## Overview

Scientific AI Engine is an experimental scientific computing
framework designed to plan, execute, validate, benchmark and
store computational experiments.

Its long-term objective is to combine scientific instruments,
mathematical reasoning, resource management and artificial
intelligence within a unified architecture.

The current version is a deterministic scientific engine.
It does not yet integrate a language model or autonomous
scientific reasoning.

## Current capabilities

- CPU and NVIDIA GPU quantum simulation.
- Automatic CPU/GPU device selection.
- Hardware and memory resource assessment.
- Explicit CPU thread configuration.
- Single and double precision simulation.
- Scientific workload estimation.
- Execution planning without simulation.
- Statistical sampling preflight.
- Scientific result validation.
- SQLite experiment history.
- Evidence-based performance memory.
- Hardware and software fingerprinting.
- Controlled computational scaling.
- Reproducible experimental benchmarks.

## Architecture

| Component | Function |
|---|---|
| Scientific Engine | Task coordination |
| Workload Estimator | Mathematical workload estimation |
| Execution Planner | Pre-execution feasibility assessment |
| Resource Manager | Hardware and memory assessment |
| Decision Engine | CPU/GPU device selection |
| Scaling Policy | Controlled computational extension |
| Quantum Engine | Qiskit Aer simulation |
| Scientific Validator | Mathematical and statistical validation |
| Scientific Memory | Experiment persistence |
| Performance Memory | Experimental performance knowledge |
| Evidence Validator | Verification of benchmark evidence |
| Compatibility Guard | System compatibility verification |
| Admissibility Guard | Recommendation qualification |

## Installation

Reference environment:

- Python 3.12.3.
- Linux / Ubuntu under WSL2.
- Intel Core i5-11400F.
- NVIDIA GeForce RTX 3060 Ti, 8 GiB.

### CPU environment

    python3.12 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    python -m pip check

### GPU environment

Use a separate Python environment.

The GPU environment requires a compatible NVIDIA driver
and CUDA software configuration.

Install the shared dependencies without the CPU-only
Qiskit Aer distribution, followed by the GPU requirements.

    python3.12 -m venv .venv-gpu
    source .venv-gpu/bin/activate

    (
        set -e
        shared=$(mktemp)
        trap 'rm -f "$shared"' EXIT
        grep -v '^qiskit-aer==' requirements.txt > "$shared"
        python -m pip install -r "$shared" -r requirements-gpu.txt
    )

    python -m pip check

Check available simulation devices:

    python -c 'from qiskit_aer import AerSimulator; print(AerSimulator().available_devices())'

The CPU-only and GPU Aer distributions should not be
installed together in the same environment.

Fresh installation on other systems has not yet been
qualified.

## Reconstruct performance memory

    python -m memory.profile_importer

The tracked experimental profiles reconstruct three
profiles containing 28 performance entries.

Historical entries are retained for traceability.
Only compatible and admissible evidence can support
adaptive execution recommendations.

## Usage

Hardware assessment:

    python main.py resource_scan

Bell state simulation:

    python main.py bell_state --device CPU

Quantum rotation:

    python main.py rotation --theta 60 --shots 4096

Adaptive execution:

    python main.py ghz --device AUTO --qubits 20 --shots 4096

Explicit CPU thread limit:

    python main.py ghz --device CPU --qubits 20 --shots 4096 --cpu-threads 6

Scientific workload planning:

    python main.py superposition --qubits 12 --shots 20480 --plan

Extended GHZ planning:

    python main.py ghz --device AUTO --qubits 26 --shots 4096 --plan

Extended GHZ execution:

    python main.py ghz --device AUTO --qubits 26 --shots 4096

Experiment history:

    python main.py history

## Computational limits

The base quantum execution limit is 20 qubits.

Extended execution is restricted to:

- GHZ circuits.
- 22, 24 or 26 qubits.
- Double precision.
- 4096 shots.
- Native CPU configuration.
- Verified conservative memory budgets.

The extended memory policy requires:

    required_bytes = 3 * statevector_bytes + 512 * 1024**2

The existing 20 percent memory reserve is retained.

GPU extended execution also requires sufficient host RAM.

These limits do not establish general-purpose simulation
capacity at 26 qubits.

## Scientific validation

Supported experiments:

- Bell state.
- Uniform superposition.
- GHZ state.
- Single-qubit Ry rotation.

The current uniform superposition validation method
requires at least five expected observations per outcome:

    minimum_shots = 5 * 2**qubits

With a maximum of one million shots, this criterion
can be satisfied up to 17 qubits.

Planning reports may suggest corrected shot counts.
Parameter corrections are not applied automatically.

## Release validation

| Indicator | Result |
|---|---:|
| Permanent software tests | 162/162 |
| Validated extended GHZ qubits | 26 |
| Available tested computing devices | CPU and GPU |
| Reconstructed performance profiles | 3 |
| Reconstructed performance entries | 28 |
| EXP 020 validated simulations | 15/15 |
| EXP 020 validated simulated shots | 61440 |
| Release evidence hash checks | 6/6 |

The release candidate was tested from a clean Git
source archive with reconstructed SQLite databases.

The existing validated Python environment was reused.

## Automated tests

    python -m unittest discover -s tests -v

## Experimental documentation

Detailed experimental documentation and archived evidence
are available in the docs and results directories.

Recent experiments:

- EXP 017: Scientific reliability.
- EXP 018: CPU execution control.
- EXP 019: Scientific workload planning.
- EXP 020: Controlled computational scaling.

## Limitations

- Experimental research software.
- No integrated language model.
- No autonomous scientific discovery.
- No validated physical quantum computer integration.
- Hardware-specific performance measurements.
- Memory estimates do not guarantee allocation safety.
- Planning does not reserve hardware resources.
- Fixed simulator seeds do not provide independent samples.
- Z-basis correlations do not certify complete quantum states.
- No quantum advantage is claimed.
- No independent cross-platform qualification.

## Roadmap

| Version | Objective |
|---|---|
| V0.1.0 | Scientific computing foundations |
| V0.2.0 | Resources, optimization and scientific planning |
| V0.3.0 | Multidisciplinary modular architecture |
| V0.4.0 | Scientific knowledge retrieval |
| V0.5.0 | Local language model integration |
| V1.0 | Stable semi-autonomous scientific prototype |

The roadmap remains subject to experimental evidence
and practical scientific and industrial requirements.

## Development methodology

Developed through human-AI collaboration using ChatGPT,
with local execution, experimental verification,
scientific validation and iterative software development.
