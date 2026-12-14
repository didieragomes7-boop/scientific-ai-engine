# EXP 036 — Unified Scientific Interface

Scientific AI Engine V1.0-dev

Author: Didier Alves Gomes

[Version française](EXP_036_UNIFIED_SCIENTIFIC_INTERFACE_FR.md)

## Objective

Unify local model inference, scientific knowledge
retrieval and controlled scientific execution behind
a common versioned request and session interface.

The scientific algorithms qualified in V0.5.0
remain unchanged.

## EXP 036-A — Unified Request Contract

Implementation:

    core/session_contract.py

The request envelope contains:

- Schema version.
- Explicit action.
- Validated action-specific payload.

Supported actions:

| Action | Function |
|---|---|
| generate | Direct structured local inference |
| rag | Scientific documentary retrieval |
| propose | Scientific tool proposal |
| execute | Explicitly authorized scientific execution |
| discard | Cancellation of a pending proposal |

Requests are immutable, canonically serialized and
identified by deterministic SHA-256 fingerprints.

The contract reuses existing LLM, RAG and tool
selection validators.

Execution requests require an explicit Boolean
approval, proposal identifier and proposal digest.

Request fingerprints do not replace proposal
authorization fingerprints.

Thirteen permanent contract tests were introduced.

## EXP 036-B — Scientific Session Controller

Implementation:

    core/scientific_session.py

ScientificSession provides one dispatch interface
for all five supported actions.

A shared LocalLLMClient is used by direct generation,
ScientificRAGEngine and ControlledScientificTools.

The controller preserves delegated reports and
does not replace their scientific validation,
resource checks or authorization controls.

Each session owns its pending scientific proposals.

A nonblocking instance lock prevents overlapping
dispatches within the same session.

Unexpected exceptions propagate without automatic
execution retries.

Fifteen additional permanent tests were introduced.

Total permanent tests after EXP 036-B: 582.

## EXP 036-C — Operational Qualification

The operational protocol uses actual local inference
and actual computational execution.

Software spies count calls without replacing
the underlying inference or computation.

Scientific and documentary databases are isolated
in temporary directories.

The reference configuration remains:

- Python 3.12.3.
- Ubuntu under WSL2.
- NVIDIA GeForce RTX 3060 Ti.
- Ollama 0.17.7.
- qwen3:4b-instruct-2507-q4_K_M.
- Five curated scientific documents.

### Session interactions

| Action | Dispatches |
|---|---:|
| generate | 1 |
| propose | 9 |
| execute | 16 |
| rag | 3 |
| discard | 2 |
| Total | 31 |

Thirteen interactions were correctly blocked.

Eleven real model inferences were performed.

Six scientific calculations were authorized,
executed, independently checked and read back
from temporary scientific memory.

### Scientific results and performance

| Task | Selection (s) | Execution (ms) |
|---|---:|---:|
| Matrix multiplication | 4.160 | 65 |
| Linear regression | 4.527 | 348 |
| Symbolic differentiation | 4.187 | 76 |
| Symbolic integration | 4.161 | 82 |
| Bell state, CPU | 4.233 | 136 |
| GHZ 26 qubits, GPU | 3.945 | 792 |

Timings are rounded terminal observations.

Direct model inference: 5.030 seconds.

Multi-source RAG: 3.950 seconds.

The RAG answer was:

    Bell states; jet quenching

Both documentary references were verified against
the corresponding local records.

### Controlled boundaries

- Cross-session proposal execution blocked.
- Second proposal blocked while one is pending.
- Incorrect proposal identity blocked.
- Incorrect proposal fingerprint blocked.
- Authorization replay blocked.
- Discarded proposal cannot execute.
- Unsupported scientific operation refused.
- Documentary insufficiency recognized.
- Missing documentary context blocked before inference.
- RAG preserves a pending scientific proposal.

## Qualification summary

| Indicator | Result |
|---|---:|
| Permanent software tests | 582/582 |
| New permanent tests | 28 |
| Unified session actions | 5/5 |
| Session dispatches | 31/31 |
| Real model inferences | 11/11 |
| Scientific tools | 6/6 |
| Scientific instruments | 4/4 |
| Scientific executions | 6/6 |
| Scientific archives | 6/6 |
| Quantum shots | 8192 |
| Maximum qualified GHZ qubits | 26 |
| SQLite integrity | PASS |
| Shared local client | PASS |
| Session proposal isolation | PASS |
| Request fingerprints | PASS |
| Production memory preservation | PASS |
| Previous experimental evidence | PASS |
| Model unloading | PASS |
| Additional dependencies | 0 |

## Experimental evidence

Report:

    results/exp_036_operational_validation.json

SHA-256:

    372bf8ac469663e449726e9b55e592b0d1fb73e66fd9abd25ec8c77c1a09a9d1

Stable baseline:

    v0.5.0
    d4f342ec4625c1c035e59908178c455abf90493a

## Reproduction

Permanent software tests:

    python -m unittest discover -s tests -q

Operational qualification:

    python -u -m benchmarks.exp_036_operational_validation

Run the operational protocol in a separate working
copy on the qualified reference configuration,
without an existing EXP 036 report.

Existing experimental evidence must remain intact.

## Limitations

- The action is explicitly selected by the caller.
- Automatic intent recognition is not yet integrated.
- General language-model intent is not certified.
- Session proposal isolation is not user authentication.
- Session locking is local to a Python instance.
- Shared components are qualified sequentially.
- Approvals originate from experimental references.
- Interactive human approval remains unqualified.
- No persistent session recovery is implemented.
- No physical quantum processor is used.
- Z-basis measurements alone do not certify entanglement.
- No unrestricted autonomous scientific execution.

## Conclusion

The unified scientific request and session interfaces
have been operationally qualified without modifying
the scientific algorithms of the V0.5.0 baseline.

The next experiment is EXP 037:
Scientific Intent and Decision.
