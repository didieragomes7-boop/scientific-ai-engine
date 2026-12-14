# EXP 044 — Geant4 Integration

## Objective

Integrate Geant4 11.4.3 into Scientific AI Engine
for controlled particle transport and detector simulation.

## Architecture

- Native C++ detector application.
- Python execution adapter.
- CMake compilation in an isolated Geant4 environment.
- FTFP_BERT physics list.
- Negative muons with 1 GeV kinetic energy.
- Silicon slab with 1 mm thickness.
- Event-level energy deposition and step counting.
- CSV readback and SHA256 integrity verification.
- Scientific record persistence through SQLite.
- Registered task: geant4_silicon_detector.

## Operational qualification

| Metric | Result |
|---|---:|
| Permanent tests passed | 746 |
| New permanent tests | 17 |
| Geant4 generated events | 1300 |
| Maximum qualified batch | 1000 |
| PYTHIA regression events | 10 |
| MadGraph regression events | 100 |
| Verified SQLite archives | 6 |
| Mean deposit for 100 events | 0.346165762 MeV |
| Mean deposit for 1000 events | 0.358965800 MeV |
| Execution time for 1000 events | 16.843916 s |

Historical CSV data and same-seed results were
reproduced exactly. Prefix reproduction and
alternative-seed variation were verified.

## Scope and limitations

The qualified detector configuration uses a fixed
silicon geometry and a monoenergetic muon source.

The native application is compiled for every execution.
Execution times include compilation and initialization.

Full CSV files remain in the local scientific laboratory.

Experimental detector calibration, electronic response,
instrument-to-instrument event transfer, timeout fault
injection and LLM-controlled execution remain unqualified.

The default V1.0.0 catalog is unchanged.
Explicit HEP activation provides six modules and eighteen tasks.

## Evidence

[Operational qualification report](../results/exp_044_geant4_qualification.json)

Next experiment: EXP 045 — ROOT integration.
