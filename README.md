# Scientific AI Engine

**Version 0.1.0 — Experimental scientific computing framework**

Author: Didier Alves Gomes

## Overview

Scientific AI Engine is a modular scientific computing
framework designed to execute, validate, benchmark and
store computational experiments.

Its long-term objective is to integrate artificial
intelligence with scientific computing, mathematical
reasoning and resource optimization.

The current version is a deterministic prototype,
without a language model or machine learning.

## Architecture

| Component | Function |
|---|---|
| Core Engine | Task orchestration |
| Resource Manager | Hardware monitoring |
| Scientific Memory | SQLite experiment storage |
| Quantum Engine | Qiskit quantum simulation |
| Scientific Validator | Mathematical validation |
| Benchmark Engine | Performance measurement |

## Installation

Requires Python 3.12.

    python -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt

## Usage

Hardware monitoring:

    python main.py resource_scan

Quantum Bell state simulation:

    python main.py bell_state

Experiment history:

    python main.py history

Automated tests:

    python -m unittest discover -s tests -v

Performance benchmark:

    python -m benchmarks.benchmark_001

## Experimental results

### Quantum simulation

- Simulator: Qiskit Aer CPU
- Qubits: 2
- Shots: 1024
- State 00: 521
- State 11: 503
- Z-basis correlation: 100%
- Total variation distance: 0.0087890625
- Scientific checks: 7/7
- Automated tests: 5/5

### Performance benchmark

- Processor: Intel Core i5-11400F
- Repetitions: 30
- Successful runs: 30/30
- Total measured shots: 30720
- Mean execution time: 5.189 ms
- Median execution time: 4.862 ms
- Minimum execution time: 3.628 ms
- Maximum execution time: 9.012 ms
- Mean internal execution time: 1.354 ms

## Limitations

- CPU simulation only in this version.
- Fixed simulation seed for reproducibility.
- Validation specific to ideal Bell state measurements.
- Z-basis correlation alone does not certify entanglement.
- No autonomous scientific reasoning yet.
- Benchmark results are hardware dependent.
- No quantum advantage is claimed.

## Roadmap

- V0.2: Resource selection and optimization
- V0.3: Extended scientific modules
- V0.4: Scientific knowledge retrieval
- V0.5: Local language model integration
- V1.0: Semi-autonomous scientific workflows

The roadmap is provisional.

## Development methodology

Developed through human-AI collaboration using ChatGPT,
with local execution, experimental verification and
iterative software development.
