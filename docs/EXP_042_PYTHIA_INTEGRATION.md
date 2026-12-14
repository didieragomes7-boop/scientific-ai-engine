# EXP 042 — PYTHIA 8 Integration

## Objective

Integrate PYTHIA 8.318 into Scientific AI Engine
through an isolated scientific execution adapter.

## Architecture

- Explicit particle physics module activation.
- Registered task: pythia_pp_collision.
- Validated JSON input and output.
- Isolated HEP environment and subprocess execution.
- Energy, momentum and electric charge conservation checks.
- Scientific record persistence through SQLite.

## Operational qualification

| Metric | Result |
|---|---:|
| Permanent tests passed | 714 |
| New permanent tests | 22 |
| Qualification runs | 4 |
| Generated events | 1300 |
| Maximum qualified events per run | 1000 |
| Verified SQLite archives | 4 |
| Execution time for 1000 events | 3.171129 s |

Reference multiplicities and same-seed event summaries
were reproduced. Alternative-seed variation was verified.

## Qualified scope and limitations

Non-diffractive proton-proton collisions at 7 TeV,
with 1 to 1000 events per execution.

Validation covers final-state conservation summaries,
not independent verification of every particle or
experimental validation of the physics model.

LLM-controlled execution, timeout fault injection and
comparison against CERN experimental data remain unqualified.

The default V1.0.0 catalog remains unchanged.
The extended catalog contains six modules and sixteen tasks.

## Evidence

[Operational qualification report](../results/exp_042_pythia_qualification.json)

Next experiment: EXP 043 — MadGraph5 integration.
