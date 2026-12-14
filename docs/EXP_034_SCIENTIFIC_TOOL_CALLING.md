# EXP 034 — Controlled Scientific Tool Calling

Scientific AI Engine V0.5.0-dev

[Version française](EXP_034_SCIENTIFIC_TOOL_CALLING_FR.md)

## Objective

Connect the qualified local language model to existing
scientific instruments through bounded tool proposals,
explicit authorization, resource checks, independent
scientific validation and scientific memory.

The language model proposes calculations.
The deterministic scientific engine performs them.

## EXP 034-A — Scientific Tool Contracts

Component:

    core/tool_contract.py

Method:

    controlled_scientific_tool_proposal_v1

Six tasks are exposed through a restricted catalog.

| Task | Instrument |
|---|---|
| bell_state | Qiskit Aer |
| ghz | Qiskit Aer |
| matrix_multiply | NumPy |
| linear_regression | SciPy |
| symbolic_differentiate | SymPy |
| symbolic_integrate | SymPy |

Proposals contain a task identifier and its arguments.
Unknown tasks, unexpected fields and invalid parameters
are rejected.

Proposals are immutable and identified by a canonical
SHA-256 fingerprint.

The fingerprint is an identifier, not an authorization.

### Initial tool policy

| Property | Limit |
|---|---|
| Bell state | 2 qubits |
| Standard GHZ | 2 to 20 qubits |
| Extended GHZ | 22, 24 or 26 qubits |
| Quantum shots | 1024 to 4096 |
| Extended GHZ configuration | GPU, 4096 shots |
| Quantum precision | Double |
| Matrix dimensions | Up to 8 by 8 |
| Regression observations | 3 to 32 |
| Polynomial degree | Up to 16 |

Polynomial coefficients are ordered from constant
term to highest degree.

The tool policy does not reduce the capabilities
of the existing direct scientific engine interface.

Permanent contract tests: 16.

## EXP 034-B — Controlled Execution

Component:

    core/tool_execution.py

Method:

    authorized_scientific_tool_execution_v1

The controller separates tool selection and execution.

### Selection

The local language model receives the scientific request
and the restricted tool catalog.

A response must contain a proposed tool with valid
arguments or an unsupported status.

Successful selection creates a pending proposal.

No scientific execution occurs during proposal generation.

### Authorization

Execution requires:

- A matching pending proposal identifier.
- A matching proposal fingerprint.
- An explicit approved=True parameter from trusted code.

One pending proposal is allowed per controller.

Proposals expire after 300 seconds and may be discarded.

Accepted authorization is consumed before execution.
A new proposal is required for another attempt.

The authorization interface is not user authentication.

### Resource handoff

The controller acquires the shared in-process
inference lock and checks current resources.

Resident language models block scientific execution.

Minimum available host memory: 3072 MiB.

The underlying scientific engine retains its independent
quantum resource and scientific validation controls.

A successful execution requires a successful scientific
record, passed validation and a valid persistence receipt.

Permanent execution tests after correction: 26.

## EXP 034-C — Operational Qualification

Reference runtime: Ollama 0.17.7.

Reference model:

    qwen3:4b-instruct-2507-q4_K_M

Reference GPU: NVIDIA GeForce RTX 3060 Ti.

### Initial selection failure

The original operational run stopped at the first
matrix multiplication request.

The model incorrectly returned:

    {"status":"unsupported","reason":"Missing or unsupported scientific parameters."}

The requested operation was supported and complete.

No proposal was created and no scientific calculation
was authorized or executed.

The initial run did not produce a successful report.

### EXP 034-C.1 — Tool Selection Hardening

The system prompt was revised to include examples
for all six exposed scientific tasks.

The example parameters differ from the qualification
parameters.

Two permanent regression tests were added:

- Verify the presence of all six tool examples.
- Verify that the observed false refusal cannot
  lead to scientific execution.

The original matrix selection was successfully
requalified before the full operational rerun.

Argument validation, authorization controls and
scientific acceptance criteria remained unchanged.

### Final operational results

| Task | Selection time (s) | Generation (tokens/s) | Controlled execution (ms) |
|---|---:|---:|---:|
| Matrix multiplication | 4.200 | 96.69 | 56.204 |
| Linear regression | 3.976 | 96.93 | 301.725 |
| Symbolic differentiation | 3.761 | 100.56 | 74.815 |
| Symbolic integration | 3.750 | 101.93 | 54.218 |
| Bell state, CPU | 4.100 | 102.06 | 128.066 |
| GHZ 26 qubits, GPU | 4.005 | 102.55 | 781.302 |

All six proposals matched their predefined references.

The experimental protocol authorized each calculation
only after exact proposal fingerprint verification.

Combined selection time: 23.792 seconds.

Combined controlled execution time: 1396.330 ms.

Arithmetic mean generation rate: 100.12 tokens/s.

These measurements describe the six supported cases.
They exclude the unsupported request.

### Independent scientific results

Matrix multiplication:

    [[19, 22], [43, 50]]

Linear regression:

    slope = 2.2
    intercept = 0.6
    R-squared = 0.968
    residual sum of squares = 1.6

Symbolic differentiation:

    d/dx (1 + 2x + 3x^2) = 2 + 6x

Symbolic integration with integration constant zero:

    integral (1 + x + x^2) = x + x^2/2 + x^3/3

Quantum simulation:

| Task | Device | Qubits | All-zero counts | All-one counts |
|---|---|---:|---:|---:|
| Bell | CPU | 2 | 2022 | 2074 |
| GHZ | GPU | 26 | 2022 | 2074 |

Each quantum simulation used 4096 shots.

The measured Z-basis distributions passed the existing
scientific validation controls.

These distributions alone do not certify entanglement.

### Authorization and failure boundaries

| Boundary | Result |
|---|---|
| Missing approval | Blocked |
| Incorrect proposal identifier | Blocked |
| Incorrect proposal fingerprint | Blocked |
| Authorization replay | Blocked |
| Resident inference model | Blocked |

The resident model condition was simulated.

A real unsupported eigenvalue request was also
correctly refused by the model.

No scientific execution was invoked for these refusals.

### Scientific memory

Six successful scientific records were stored and
read back from an isolated temporary SQLite database.

The archive passed SQLite integrity verification.

The temporary database was removed after the experiment.
Its verified scientific records are retained in the report.

## Qualification summary

| Control | Result |
|---|---:|
| Permanent software tests | 550/550 |
| New contract tests | 16 |
| New execution tests | 26 |
| Real model inferences in final run | 7/7 |
| Exact tool proposals | 6/6 |
| Qualified instruments | 4/4 |
| Scientific executions | 6/6 |
| Temporary scientific archives | 6/6 |
| Controlled failure boundaries | 5/5 |
| Unsupported request | PASS |
| Quantum shots | 8192 |
| Maximum qualified GHZ qubits | 26 |
| Model unloading | PASS |
| Production memories preserved | PASS |
| Previous evidence preserved | PASS |
| System fingerprint | PASS |
| Additional Python dependencies | 0 |

## Experimental evidence

    results/exp_034_operational_validation.json

SHA-256:

    154fcb0529d5856ae6e7ed9c983de9b78590185326298ab3747e7b2010987d5c

The initial failed selection is documented above.
The JSON report records the successful final run.

## Reproduction

Permanent tests:

    python -m unittest discover -s tests -q

Operational qualification:

    python -u -m benchmarks.exp_034_operational_validation

Use a separate working copy without an existing
EXP 034 operational validation report.

The reference configuration and earlier experimental
evidence must match the qualified environment.

## Limitations

- Six supported requests and one unsupported request.
- General natural-language intent is not qualified.
- Prompt examples do not guarantee model compliance.
- Approval originates from predefined experimental
  references, not an interactive human approval session.
- The approval parameter is not an authentication mechanism.
- Proposal fingerprints are not cryptographic signatures.
- The process-local lock is not a system-wide GPU reservation.
- External processes may change resource availability.
- No unrestricted autonomous scientific execution.
- No simultaneous LLM and scientific GPU qualification.
- No physical quantum processor execution.
- No complete entanglement certification.

## Conclusion

The local intelligence can propose six restricted
scientific tasks that are executed by the existing
engine under controlled experimental authorization.

Next experiment:

EXP 035 — Local Intelligence Qualification.
