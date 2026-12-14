# EXP 043 — MadGraph5 Integration

## Objective

Integrate MadGraph5_aMC@NLO 3.8.1 into Scientific AI Engine
using isolated execution and validated LHE event records.

## Architecture

- Combined particle physics module with PYTHIA and MadGraph.
- Registered task: madgraph_ee_collision.
- Standard Model leading-order electron-positron scattering.
- Dimuon final state at 100 GeV center-of-mass energy.
- Controlled subprocess execution.
- LHE parsing, particle identification and conservation checks.
- Scientific record persistence through SQLite.

## Operational qualification

| Metric | Result |
|---|---:|
| Permanent tests passed | 729 |
| New permanent tests | 15 |
| MadGraph generated events | 300 |
| PYTHIA regression events | 10 |
| Verified SQLite archives | 4 |
| Reference cross section | 51.2417 pb |
| Reference integration uncertainty | 0.1913412 pb |
| Alternative-seed cross section | 51.3983 pb |

Historical event summaries and same-seed results were
reproduced. Alternative-seed variation was verified.

## Scope and limitations

The qualified configuration generates 100 events per run,
at 100 GeV, using the Standard Model at leading order
and the selected MadGraph run-card settings.

Full LHE files remain in the local scientific laboratory.
The report contains their hashes and selected event data.

MadGraph-to-PYTHIA event transfer, timeout fault injection,
experimental comparison and LLM-controlled execution
remain unqualified.

The default V1.0.0 catalog is unchanged.
Combined activation provides six modules and seventeen tasks.

## Evidence

[Operational qualification report](../results/exp_043_madgraph_qualification.json)

Next experiment: EXP 044 — Geant4 integration.
