# EXP 046 — CERN Open Data Integration

## Objective

Integrate experimental CMS dimuon data into Scientific AI
Engine with invariant mass reconstruction, quality screening,
ROOT analysis and scientific persistence.

## Dataset

- CERN Open Data record 303.
- DOI: 10.7483/OPENDATA.CMS.4M97.3SQ9.
- CMS proton-proton collision data from 2010.
- Educational dataset containing 100000 dimuon rows.
- Source file size: 15075838 bytes.
- Locally verified SHA256:
  1ac3a44aa66562fa201882ac6e7fd550ac186df3586c0478095df4c77c529710

## Architecture

- Registered task: cms_dimuon_analysis.
- Original Cartesian reconstruction retained for diagnostics.
- Stable on-shell muon mass reconstruction.
- Numerical and physical quality screening.
- Four ROOT invariant mass histograms.
- Complete event-level TTree, including flagged events.
- Native ROOT readback and independent histogram verification.
- Scientific record persistence through SQLite.

## Numerical investigation

The Cartesian reconstruction produced one negative mass
squared and a maximum absolute discrepancy of 190.943 GeV.

The stable reconstruction recovered all 100000 masses,
reducing the mean discrepancy with published CMS masses
to approximately 20.19 keV.

One row, 67658, was flagged for exceeding the collision
energy budget and the exploratory mass discrepancy threshold.

The original dataset and flagged event remain preserved.

## Operational qualification

| Metric | Result |
|---|---:|
| Permanent tests passed | 775 |
| New permanent tests | 14 |
| Distinct CMS input rows | 100000 |
| CMS analysis runs | 2 |
| Analyzed row instances | 200000 |
| Screened rows per run | 99999 |
| Flagged rows per run | 1 |
| ROOT histograms per run | 4 |
| Verified SQLite archives | 6 |
| Extended modules | 6 |
| Extended tasks | 20 |

PYTHIA, MadGraph, Geant4 and ROOT regression runs passed.
The Geant4-to-ROOT data transfer was also verified.

## Scope and limitations

The source is an educational CMS dataset, not a complete
precision-analysis dataset.

The 10 MeV mass discrepancy threshold is exploratory
and was selected after numerical investigation.

The energy budget check is not a complete detector
quality certification.

Resonance windows include background events and do not
represent confirmed particle decay counts.

No official external checksum verification, precision mass
fit, significance calculation or simulation-to-experiment
comparison was performed.

Native ROOT, CSV and PNG artifacts remain in the local
scientific laboratory.

LLM-controlled execution and the complete HEP simulation
pipeline remain unqualified.

The default V1.0.0 catalog remains unchanged.

## Evidence

[Operational qualification report](../results/exp_046_cms_qualification.json)

[Original CERN dataset](https://opendata.cern.ch/record/303)

Next experiment: EXP 047 — IBM Quantum integration.
