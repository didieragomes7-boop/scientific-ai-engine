# EXP 045 — ROOT Integration

## Objective

Integrate ROOT 6.40.04 into Scientific AI Engine
for detector data analysis and scientific persistence.

## Architecture

- Isolated PyROOT execution environment.
- Registered task: root_detector_analysis.
- Validated Geant4 CSV input and SHA256 verification.
- TH1D energy deposition histograms.
- TTree event-level data storage.
- TFile artifact generation and native readback.
- Independent Python statistical validation.
- Independent histogram count verification.
- Scientific record persistence through SQLite.

## Operational qualification

| Metric | Result |
|---|---:|
| Permanent tests passed | 761 |
| New permanent tests | 15 |
| ROOT analysis runs | 4 |
| Analyzed event instances | 2200 |
| Verified ROOT artifacts | 4 |
| Maximum qualified analysis batch | 1000 |
| New Geant4 events | 100 |
| PYTHIA regression events | 10 |
| MadGraph regression events | 100 |
| Verified SQLite archives | 7 |
| Live Geant4 execution | 18.298262 s |
| Live ROOT execution | 1.241600 s |

Historical histograms and repeated analyses were reproduced.
All four HEP instruments passed operational qualification.

## Instrument interoperability

The qualification program executes Geant4 and transfers
the validated detector data to ROOT through Scientific AI Engine.

The transfer preserves event count and source SHA256.
Both scientific records are persisted independently.

## Scope and limitations

The qualified ROOT adapter accepts local detector CSV
datasets containing 100 to 1000 events.

Repeated analysis instances are not distinct generated events.

Full ROOT and CSV artifacts remain in the local laboratory.
Native ROOT readback is performed by the analysis worker.

Histogram boundary edge cases, timeout fault injection,
experimental comparison, the complete HEP simulation pipeline
and LLM-controlled execution remain unqualified.

The default V1.0.0 catalog remains unchanged.
Explicit activation provides six modules and nineteen tasks.

## Evidence

[Operational qualification report](../results/exp_045_root_qualification.json)

Next experiment: EXP 046 — CERN Open Data.
