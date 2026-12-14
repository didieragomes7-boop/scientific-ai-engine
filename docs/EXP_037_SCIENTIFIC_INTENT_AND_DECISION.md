# EXP 037 — Scientific Intent and Decision

## Status

Operational qualification: PASSED.

Development branch: development/v1.0.0.

Stable baseline: v0.5.0.

Previous qualified experiment: EXP 036.

## Objective

Introduce controlled scientific intent classification and routing
between natural-language requests and the unified scientific session.

The local language model selects a candidate action. Deterministic
software validates the output, applies bounded decision policies
and preserves explicit authorization requirements.

## Architecture

- IntentDecision: immutable, fingerprinted scientific intent contract.
- ScientificIntentEngine: controlled classification and routing.
- ScientificSession: unified scientific operation interface.
- ControlledScientificTools: proposal validation and authorization.
- Documentary resolver: bounded lexical query resolution.
- Quantum parameter guard: explicit shot-count presence detection.

Supported intent actions:

1. generate
2. rag
3. propose
4. clarify

Execute and discard remain explicit trusted-caller control operations.
The language model cannot independently authorize scientific execution.

## Experimental development

| Stage | Result |
|---|---|
| 037-A | Scientific intent contract |
| 037-B | Classification and decision controller |
| C.1 | Classification-only output correction |
| C.2 | Direct numeric response correction |
| C.3 | Documentary and computational scope separation |
| C.4 | Retrieval and quantum parameter precision |
| C.5 | Bounded documentary resolution |
| C.6 | Deterministic parameter policy and lexical discovery |
| C.6.1 | Shot-count punctuation correction and qualification |

Earlier unsuccessful classifications were retained as diagnostic
evidence rather than treated as successful experimental results.

The final classification prompt restores the previously tested
1834-byte configuration. The direct generation prompt uses 404 bytes.

## Final qualification

| Metric | Result |
|---|---:|
| Permanent software tests | 634/634 |
| New permanent tests in EXP 037 | 52 |
| New permanent tests since v0.5.0 | 80 |
| Supported intent actions | 4/4 |
| Raw model action/task agreement | 11/12 |
| Effective prequalification cases | 12/12 |
| Operational reference cases | 12/12 |
| Prequalification model inferences | 12 |
| Final operational model inferences | 22 |
| Explicit control requests | 16/16 |
| Scientific tools | 6/6 |
| Scientific instruments | 4/4 |
| Validated scientific executions | 6/6 |
| Verified scientific archives | 6/6 |
| Simulated quantum shots | 8192 |
| Maximum qualified GHZ qubits | 26 |

The prequalification and operational inference counts are separate.
Earlier diagnostic inferences are not included in these counts.

One missing-shot classification was corrected by the deterministic
parameter policy. Two documentary queries required lexical resolution.

The original model decision and effective system decision retain
separate fingerprints.

## Scientific instruments

| Task | Instrument | Authorized phase |
|---|---|---:|
| matrix_multiply | NumPy | 59 ms |
| linear_regression | SciPy | 317 ms |
| symbolic_differentiate | SymPy | 78 ms |
| symbolic_integrate | SymPy | 58 ms |
| bell_state | Qiskit Aer CPU | 157 ms |
| ghz | Qiskit Aer GPU | 814 ms |

Times are single observed authorization-to-report measurements,
including validation and persistence. They are not statistical
performance benchmarks.

## Documentary qualification

The CERN quark-gluon plasma reference was recovered after bounded
query reformulation.

The documented answer was "jet quenching".

The missing-information case returned insufficient_evidence
without inventing an experiment count.

The final documentary query retains ALL-term matching.

## Operational controls

Verified:

- Strict model output schema.
- Decision and request fingerprints.
- Task consistency.
- Explicit authorization.
- Incorrect identity and digest rejection.
- Authorization replay rejection.
- Pending proposal review boundary.
- Proposal discard.
- SQLite integrity and archive verification.
- Local model unloading.
- Production memory preservation.
- Historical evidence preservation.

Mismatch cleanup and session quarantine were covered by software tests.
A real model task mismatch was not observed in the final successful run.

## Evidence

Final operational report:

results/exp_037_operational_validation.json

SHA-256:

b3d099263945fb7c91415de6332d0ea6b06434a8d3fa14a75ff30eb66ceb557f

Diagnostic classification reports:

results/exp_037_diagnostics/

Executable qualification protocol:

benchmarks/exp_037_operational_validation.py

## Limitations

Qualification is restricted to the tested reference cases and
the reference hardware and software configuration.

The shot-count guard detects common numeric expressions. It is not
a universal semantic parameter validator.

Lexical query resolution does not prove semantic relevance.

Two decisions from the same model are not independent model consensus.

Trusted experimental reference approvals were used instead of an
interactive human approval interface.

No unrestricted autonomy, physical quantum processor execution,
general intent accuracy or concurrent execution was qualified.

No new scientific instruments or dependencies were introduced.

## Next experiment

EXP 038 — Semi-Autonomous Orchestration.
