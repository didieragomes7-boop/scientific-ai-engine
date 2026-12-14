# Scientific AI Engine V0.5.0

## Local Intelligence Integration

Author: Didier Alves Gomes

[Version française](RELEASE_V0.5.0_FR.md)

## Release objective

V0.5.0 integrates a qualified local language model,
scientific knowledge retrieval and controlled scientific
tool calling into the existing computational framework.

The language model proposes operations.
The scientific engine performs and validates calculations.

## Development experiments

| Experiment | Capability |
|---|---|
| EXP 031 | Local inference and resource handoff |
| EXP 032 | Controlled structured LLM interface |
| EXP 033 | Scientific RAG and citation validation |
| EXP 034 | Controlled scientific tool calling |
| EXP 035 | Integrated intelligence qualification |

## Qualified configuration

- Python 3.12.3.
- Ubuntu under WSL2.
- Intel Core i5-11400F.
- NVIDIA GeForce RTX 3060 Ti, 8 GiB.
- Ollama 0.17.7.
- Qwen3 model: qwen3:4b-instruct-2507-q4_K_M.
- Requested context: 4096 tokens.
- Final scientific tool system prompt: 2022 UTF-8 bytes.

The local model is accessed through a bounded
loopback HTTP interface.

Scientific execution and model inference are qualified
sequentially, not concurrently.

## Scientific architecture

The existing five modules, 15 registered tasks and
nine workflow-compatible tasks remain available.

Four scientific instruments are integrated:

- Qiskit Aer.
- NumPy.
- SciPy.
- SymPy.

Six tasks are exposed through the controlled LLM
tool proposal catalog:

| Task | Instrument |
|---|---|
| bell_state | Qiskit Aer |
| ghz | Qiskit Aer |
| matrix_multiply | NumPy |
| linear_regression | SciPy |
| symbolic_differentiate | SymPy |
| symbolic_integrate | SymPy |

Tool proposals are immutable and fingerprinted.

Execution requires explicit authorization from trusted
caller code, matching proposal identity and digest.

Authorization is single-use and expires after 300 seconds.

The controller checks current resources and model
residency before invoking the scientific engine.

The engine retains its independent scientific
validation and persistence controls.

## Scientific knowledge

The initial scientific corpus contains five curated
summaries associated with CERN, IBM Quantum Learning,
NumPy, SciPy and SymPy.

RAG supports bounded documentary context, source
label resolution and insufficient-evidence responses.

The integrated experiment demonstrated two-source
retrieval while a scientific proposal was pending.

Documentary references do not replace independent
computational validation.

## Release qualification

| Indicator | Result |
|---|---:|
| Permanent software tests | 554/554 |
| Additional tests since V0.4.0 | 119 |
| V0.5.0 development experiments | 5/5 |
| Real model inferences in RC | 15/15 |
| Scientific instruments | 4/4 |
| LLM-controlled tool tasks | 6/6 |
| Scientific executions in RC | 10/10 |
| Verified scientific archives | 10/10 |
| Simulated quantum shots | 12288 |
| Maximum qualified GHZ qubits | 26 |
| SQLite integrity | PASS |
| Production memory preservation | PASS |
| Previous experimental evidence | PASS |
| Model unloading | PASS |
| Clean versioned source qualification | PASS |

## Final tool requalification performance

| Task | Selection (s) | Controlled execution (ms) |
|---|---:|---:|
| Matrix multiplication | 3.955 | 55.674 |
| Linear regression | 3.901 | 315.433 |
| Symbolic differentiation | 3.790 | 76.103 |
| Symbolic integration | 3.725 | 59.688 |
| Bell state, CPU | 3.854 | 139.551 |
| GHZ 26 qubits, GPU | 3.895 | 764.431 |

Arithmetic mean generation rate: approximately
101.22 tokens per second across the six selections.

These measurements are hardware-specific observations,
not general performance guarantees.

## Qualified source

Commit:

    f5e46d2b14758059d55efae062f4f996154c207f

Tree:

    182f3de150aac7f4b9037309a84846fe77257f0e

Release evidence:

[Release qualification report](../results/release_v0.5.0_validation.json)

SHA-256:

    cc5a4d59eba3efd534c330cf8645027003aa093abbad8e06e87196821b191541

The publication commit adds documentation and archived
qualification evidence to the qualified source.

## Limitations

- Experimental research software.
- General natural-language intent is not certified.
- General semantic grounding is not certified.
- External source authenticity is not verified.
- Authorization is not user authentication.
- Interactive human approval has not been qualified.
- The process-local lock is not a system-wide reservation.
- No concurrent LLM and scientific GPU qualification.
- No unrestricted autonomous scientific execution.
- No physical quantum processor qualification.
- No complete entanglement certification.
- No independent fresh installation qualification.
- No independent cross-platform qualification.
- No industrial certification.

The clean source qualification reused the existing
validated Python environment and reference hardware.

## Next milestone

V1.0 — Stable Semi-Autonomous Scientific Engine.

Further scientific instruments remain a subsequent
development objective.
