# EXP 026 — Scientific Workflow Interface and Integration

Scientific AI Engine
Development version: 0.3.0

[Version française](EXP_026_WORKFLOW_INTEGRATION_FR.md)

## Objective

Complete the scientific workflow architecture by
providing a command-line interface, controlled JSON
loading and persistent workflow-level traceability.

Preserve existing scientific modules, registered
tasks, numerical validation and quantum execution.

## EXP 026-A — Workflow Command Line Interface

Components:

- main.py
- core/workflow_cli.py
- examples/workflows/scientific_dataflow.json
- tests/test_workflow_cli.py

Workflow planning:

    python main.py --workflow examples/workflows/scientific_dataflow.json --plan

Workflow execution:

    python main.py --workflow examples/workflows/scientific_dataflow.json

The planning interface compiles the workflow
without instantiating ScientificEngine.

Planning does not execute scientific instruments
or create a scientific database.

The execution interface delegates scientific
operations to the existing workflow executor.

### JSON input controls

The loader enforces:

- Regular file input.
- Maximum raw file size of 128 KiB.
- UTF-8 decoding.
- Unique JSON object keys.
- Rejection of non-finite constants.
- JSON object as the root structure.

The workflow compiler applies additional
structural, complexity and numerical controls.

Individual task options are incompatible with
workflow mode, including explicit device,
qubit, shot, precision and CPU thread options.

Existing task execution defaults are preserved.

### Exit codes

| Code | Meaning |
|---|---|
| 0 | Successful planning or successful archived execution |
| 1 | Scientific execution or workflow persistence failure |
| 2 | Invalid CLI request or workflow contract |

New permanent tests: 14.
Total permanent tests: 316.

## EXP 026-B — Workflow Memory Integration

Components:

- memory/workflow_memory.py
- core/workflow_executor.py
- main.py
- tests/test_workflow_memory.py

New Python interface:

    execute_archived_workflow(engine, specification)

This interface executes the workflow and attempts
to archive its aggregate report.

The original execute_workflow interface remains
available without automatic aggregate archival.

### Database architecture

The existing scientific SQLite database is extended
with two separate tables.

workflow_runs:

- Unique workflow run identifier.
- Workflow definition identifier.
- Workflow plan fingerprint.
- Final execution status.
- Serialized aggregate report.
- SHA-256 checksum of the report.

workflow_run_steps:

- Workflow run identifier.
- Scientific step identifier.
- Linked experiment identifier.

Foreign keys connect workflow records to their
individual scientific experiments.

The existing experiments table is preserved.

### Persistence guarantees

The archive verifies that linked experiments
exist and that their stored payloads match the
execution records.

The workflow report and its links are inserted
within a single SQLite transaction.

Duplicate workflow run identifiers are rejected.

Successful and failed workflows may be archived.

Skipped steps without individual experiment
records do not create experiment links.

If aggregate persistence fails, previously
executed scientific operations are not rolled back.

The CLI returns a nonzero exit code when
workflow archival fails.

### Retrieval

    from memory.workflow_memory import WorkflowMemory

    archive = WorkflowMemory(
        "memory/scientific_memory.db"
    )

    report = archive.load(run_id)

Retrieval uses read-only SQLite access and
verifies the stored report checksum.

The archive schema must already exist.

New permanent tests: 11.
Total permanent tests: 327.

## EXP 026-C — Operational Qualification

Protocol:

    benchmarks/exp_026_operational_validation.py

The protocol uses actual CLI subprocesses
inside an isolated temporary source workspace.

The existing Python environment is reused.

Existing production scientific databases
are not copied into the qualification workspace.

### Observed results

| Control | Result |
|---|---:|
| Successful CLI workflows | 2/2 |
| Steps in successful workflows | 6/6 |
| Controlled failed workflows | 2/2 |
| Invalid CLI requests rejected | 2/2 |
| Archived workflow reports | 4/4 |
| Verified experiment links | 9/9 |
| Verified experiment payloads | 9/9 |
| SQLite integrity | PASS |
| Foreign key errors | 0 |
| Temporary experiment records | 10 |
| Production scientific memory preserved | PASS |
| Reproducible plan fingerprint | PASS |
| Distinct workflow run identifiers | PASS |
| Read-only planning and catalog access | PASS |
| Previous experimental evidence | PASS |
| System fingerprint verification | PASS |

### Cross-instrument scientific consistency

The reference workflow connects NumPy matrix
computation, SciPy regression and NumPy
descriptive statistics.

| Metric | Observed result |
|---|---:|
| Regression slope | 2.2 |
| R squared | approximately 0.968 |
| Residual mean | 0 |
| Residual sample variance | 0.4 |
| Residual population variance | 0.32 |
| RMSE squared | 0.32 |

### Quantum non-regression

- Scientific task: GHZ.
- Qubits: 26.
- Shots: 4096.
- Device: GPU.
- Validation: PASS.

Quantum execution remains independent of the
current mathematical workflow contract.

## Software validation

| Phase | New tests | Total tests |
|---|---:|---:|
| EXP 025 baseline | - | 302 |
| EXP 026-A | 14 | 316 |
| EXP 026-B | 11 | 327 |
| EXP 026-C | 0 | 327 |

Total new permanent tests: 25.

All 327 permanent tests passed.
Python dependency verification passed.

## Architecture status

- Registered modules: 5.
- Registered tasks: 15.
- Workflow-compatible tasks: 9.
- Scientific instruments: NumPy, SciPy, SymPy and Qiskit Aer.
- Workflow interface: Python and CLI.
- Workflow memory: SQLite.
- New external dependencies: none.

## Experimental evidence

    results/exp_026_operational_validation.json

SHA-256:

    f04b453dc8d1fb1bce065ea23534e5529190d8e38a4bb6cea3b4b29fb6da9686

## Reproduction

    python -m unittest discover -s tests -q
    python -m pip check
    python -m benchmarks.exp_026_operational_validation

Run the operational protocol in a separate Git
working copy without the existing EXP 026 report.

The protocol refuses to overwrite existing evidence.

## Limitations

Workflow planning provides structural validation,
not a guarantee of scientific execution success.

Workflows remain deterministic and sequential.

Quantum tasks are not yet supported inside workflows.

Archive transactions do not roll back previously
persisted individual scientific calculations.

Earlier workflow runs are not automatically
reconstructed or archived retroactively.

The report checksum detects content changes
but is not an authentication signature.

Read-only retrieval checks report integrity and
identity but does not independently revalidate
every linked scientific experiment.

Aggregate reports are retrieved through Python.
A dedicated workflow history CLI is not implemented.

Qualification reused the existing hardware and
Python environment. Independent installation and
cross-platform qualification remain outstanding.

All scientific datasets used here are synthetic.

No autonomous scientific intelligence is claimed.

## Conclusion

EXP 026 completes the tested end-to-end path from
a structured workflow file to scientific execution,
validated dataflow and persistent workflow traceability.

It consolidates the modular architecture of
Scientific AI Engine V0.3.0.
