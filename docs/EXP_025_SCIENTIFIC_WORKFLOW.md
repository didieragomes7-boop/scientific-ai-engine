# EXP 025 — Scientific Workflow Orchestration

Scientific AI Engine
Development version: 0.3.0

[Version française](EXP_025_SCIENTIFIC_WORKFLOW_FR.md)

## Objective

Introduce a deterministic scientific workflow layer
capable of compiling, executing and connecting
existing scientific instruments.

Preserve the existing scientific module registry,
execution mechanisms and validation boundaries.

## EXP 025-A — Workflow Contract

New component:

    core/workflow.py

The workflow compiler validates structured
scientific process definitions.

Supported capabilities:

- Versioned workflow schema.
- Unique workflow step identifiers.
- Registered scientific task resolution.
- Verification of required input names.
- Ordered execution plans.
- Immutable compiled input snapshots.
- Deterministic SHA-256 plan fingerprints.
- Bounded JSON complexity and input sizes.

Workflow limits:

- Schema version: 1.
- Between 1 and 8 steps.
- Maximum workflow size: 128 KiB.
- Maximum individual step input size: 64 KiB.
- Maximum JSON depth: 8.
- Maximum JSON value nodes: 8192.
- Maximum identifier length: 64 characters.
- Maximum string length: 4096 characters.

The initial workflow scope covers nine mathematical
and data analysis tasks.

Structural compilation does not execute instruments
or access scientific memory.

Scientific input validity remains the responsibility
of the corresponding scientific instrument.

New permanent software tests: 15.
Total permanent software tests: 278.

## EXP 025-B — Workflow Execution

New component:

    core/workflow_executor.py

Public Python interface:

    execute_workflow(engine, specification)

The executor compiles the structural contract before
starting scientific execution.

Each step must satisfy:

- Successful scientific execution.
- Matching task identity.
- Structured scientific result.
- Explicitly successful scientific validation.
- Confirmed individual persistence identifier.
- JSON-compatible execution record.

Execution stops after the first failed step.

Subsequent steps are marked as skipped.

Each workflow run has a unique run identifier,
while identical workflow plans retain the same
deterministic plan fingerprint.

Individual scientific records are persisted by
ScientificEngine.

The aggregate workflow report is returned to the caller.

Previously executed steps are not rolled back
when a subsequent step fails.

New permanent software tests: 12.
Total permanent software tests: 290.

## EXP 025-C — Scientific Dataflow

Workflow inputs may reference validated results
from preceding workflow steps.

Reference format:

    {
        "$ref": {
            "step": "matrix",
            "path": ["matrix", 0]
        }
    }

References are restricted to direct step inputs.

The compiler rejects forward references,
self-references and unknown source steps.

The resolver supports dictionary keys and
nonnegative list indices.

Referenced values are copied before use.

Resolved inputs are checked again against
JSON complexity and serialization limits.

Only successful and validated execution records
provide results to subsequent steps.

No arbitrary expressions are evaluated.

## Example dependent workflow

    {
        "schema_version": 1,
        "workflow_id": "scientific_dataflow",
        "steps": [
            {
                "id": "matrix",
                "task": "matrix_multiply",
                "inputs": {
                    "a": [[1]],
                    "b": [[0, 1, 2, 3, 4]]
                }
            },
            {
                "id": "regression",
                "task": "linear_regression",
                "inputs": {
                    "x": {
                        "$ref": {
                            "step": "matrix",
                            "path": ["matrix", 0]
                        }
                    },
                    "y": [1, 3, 4, 7, 10]
                }
            },
            {
                "id": "residual_analysis",
                "task": "descriptive_statistics",
                "inputs": {
                    "values": {
                        "$ref": {
                            "step": "regression",
                            "path": ["metrics", "residuals"]
                        }
                    }
                }
            }
        ]
    }

## Observed scientific results

| Metric | Value |
|---|---:|
| Regression slope | 2.2 |
| Regression intercept | approximately 0.6 |
| R squared | approximately 0.968 |
| Residual mean | 0 |
| Residual sample variance | 0.4 |
| Residual population variance | 0.32 |
| RMSE squared | 0.32 |

The residual population variance and squared RMSE
agree because the residual mean is zero in this case.

New permanent software tests: 12.
Total permanent software tests: 302.

## Operational validation

| Category | Result |
|---|---:|
| Successful workflows | 2/2 |
| Steps in successful workflows | 6/6 |
| Validated result transfers | 2/2 |
| Controlled workflow failures | 2/2 |
| Invalid contracts rejected | 2/2 |
| Original workflow fingerprint | PASS |
| Cross-instrument consistency | PASS |
| Quantum GHZ 26-qubit regression | PASS |
| Temporary SQLite records | 10 |
| System fingerprint verification | PASS |
| Previous experimental evidence | PASS |

The quantum regression used the GPU with 4096 shots.

Quantum simulation was not instantiated during
the mathematical and statistical workflows.

The operational protocol checked persisted
workflow step payloads.

Scientific history remained read-only.

## Software validation

| Phase | Added tests | Total |
|---|---:|---:|
| EXP 024 baseline | - | 263 |
| EXP 025-A | 15 | 278 |
| EXP 025-B | 12 | 290 |
| EXP 025-C | 12 | 302 |

New permanent tests: 39.
Total permanent tests: 302/302.

## Architecture

Registered scientific and service modules: 5.
Registered tasks: 15.
Workflow-compatible tasks: 9.

The workflow layer is a core orchestration component,
not an additional registered scientific module.

No additional external dependencies were introduced.

## Experimental evidence

    results/exp_025_operational_validation.json

SHA-256:

    9589eda7cffdfefedb2bd8707771acb1bb422a73d583530d87ad5a2235363e48

## Reproduction

    python -m unittest discover -s tests -v

    python -m benchmarks.exp_025_operational_validation

The operational script refuses to overwrite an existing
report. Reproduce the experiment in a separate working
copy without the existing report.

## Limitations

Execution is deterministic and sequential.

The workflow interface is currently a Python API.

Parallel execution, conditional branching, loops,
automatic type conversion and automatic scientific
task selection are not implemented.

References are supported only as complete step inputs.

Output paths and scientific input compatibility
are checked during execution, not fully at compilation.

A failed reference resolution counts as an attempted
step even if its scientific instrument was not invoked.

Individual records are persisted, but aggregate workflow
reports are not separately persisted by the executor.

Persistence checks rely on the engine's reported
memory identifiers. The operational protocol additionally
checks actual stored payloads.

There is no workflow-level transaction rollback.

Plan fingerprints identify plan contents and do not
provide authentication or environment attestation.

Quantum tasks are not yet supported within workflows.

The experimental datasets are synthetic.

No autonomous intelligence or industrial qualification
is claimed.

## Conclusion

EXP 025 establishes deterministic multi-instrument
scientific execution and validated result transmission
within Scientific AI Engine.

It provides a foundation for future scientific knowledge
integration and intelligent workflow orchestration.
