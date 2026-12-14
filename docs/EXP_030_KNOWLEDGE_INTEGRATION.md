# EXP 030 — Scientific Knowledge Integration

Scientific AI Engine V0.4.0-dev

[Version française](EXP_030_KNOWLEDGE_INTEGRATION_FR.md)

## Objective

Integrate deterministic documentary retrieval
with validated scientific calculations.

Keep documentary background, computational
results and scientific validation independent.

Preserve the existing scientific execution
engine, instruments and memory architecture.

## EXP 030-A — Scientific Context Contract

Component:

    knowledge/context.py

Association method:

    task_context_mapping_v1

The context contract provides immutable requests,
registry consistency checks and deterministic
task-to-query associations.

| Scientific task | Instrument | Documentary query |
|---|---|---|
| bell_state | Qiskit Aer | bell states |
| ghz | Qiskit Aer | ghz state |
| matrix_multiply | NumPy | matrix multiplication |
| linear_regression | SciPy | linear regression |
| symbolic_differentiate | SymPy | symbolic differentiation |
| symbolic_integrate | SymPy | symbolic integration |

Six registered tasks have configured contexts.

Context retrieval uses ALL matching mode,
the documentation source category and a
default limit of three references.

Maximum context limit: five references.

Reference role:

    background_only

Context planning performs no retrieval,
calculation or database mutation.

New permanent tests: 12.
Total permanent tests: 424.

## EXP 030-B — Contextual Scientific Execution

Component:

    knowledge/integration.py

Integration method:

    contextual_scientific_execution_v1

The contextual execution layer composes
the existing ScientificEngine and the
documentary KnowledgeRetriever.

Document retrieval precedes scientific execution.

References never modify calculation parameters
or replace scientific validation.

| Condition | Integrated status |
|---|---|
| Valid calculation and persistence | success |
| No matching reference | context_unavailable |
| Calculation or validation failure | calculation_failed |
| Scientific persistence failure | persistence_failed |

Corrupted documentary data raises an error
before invoking the scientific engine.

Unknown execution options and unsupported
context requests are rejected.

The ordinary scientific execution interface
remains available without documentary context.

### Python interface

    from core.engine import ScientificEngine
    from knowledge.context import compile_context
    from knowledge.retrieval import KnowledgeRetriever
    from knowledge.integration import ContextualScientificEngine

    engine = ScientificEngine()
    retriever = KnowledgeRetriever()

    integration = ContextualScientificEngine(
        engine, retriever
    )

    report = integration.execute(
        compile_context({"task": "bell_state"}),
        device="CPU",
        qubits=2,
        shots=4096
    )

The selected knowledge database must contain
matching references for contextual execution.

New permanent tests: 11.
Total permanent tests: 435.

## EXP 030-C — Integrated Qualification

Protocol:

    benchmarks/exp_030_operational_validation.py

The experiment initializes a temporary knowledge
database with five curated scientific summaries
and a separate temporary scientific memory.

### Observed execution measurements

| Scientific task | Instrument | Device | Duration |
|---|---|---|---:|
| matrix_multiply | NumPy | CPU | 4.916 ms |
| linear_regression | SciPy | CPU | 346.727 ms |
| symbolic_differentiate | SymPy | CPU | 35.225 ms |
| symbolic_integrate | SymPy | CPU | 6.066 ms |
| bell_state | Qiskit Aer | CPU | 86.833 ms |
| ghz | Qiskit Aer | GPU | 1060.797 ms |

Cumulative observed duration: 1540.564 ms.

These are individual integrated execution
measurements, including documentary retrieval,
not isolated instrument benchmarks.

### Scientific results

- Matrix product: [[19, 22], [43, 50]].
- Linear regression: slope 2.2, intercept 0.6.
- Regression coefficient of determination: 0.968.
- Exact derivative: 2 + 6x.
- Exact primitive: x + x^2/2 + x^3/3, with C = 0.
- Bell simulation: 2 qubits, 4096 CPU shots.
- GHZ simulation: 26 qubits, 4096 GPU shots.

### Qualification summary

| Control | Observed result |
|---|---:|
| Contextual calculations | 6/6 |
| Qualified instruments | 4/4 |
| Expected scientific results | 6/6 |
| Independent validation | 6/6 |
| Documentary reference integrity | 6/6 |
| Verified scientific archives | 7/7 |
| Total simulated quantum shots | 8192 |
| Maximum simulated qubits | 26 |
| Controlled failure boundaries | 3/3 |
| SQLite integrity | PASS |
| Knowledge memory read-only | PASS |
| Production memories preserved | PASS |
| System fingerprint verification | PASS |
| Previous experimental evidence | PASS |

Missing context and corrupted context are
blocked without creating scientific records.

Invalid matrix dimensions produce a controlled
calculation error archived in scientific memory.

The temporary scientific database contains
six successful experiments and one failure.

## Software validation

| Phase | New tests | Total |
|---|---:|---:|
| EXP 029 baseline | - | 412 |
| EXP 030-A | 12 | 424 |
| EXP 030-B | 11 | 435 |
| EXP 030-C | 0 | 435 |

New permanent tests: 23.
Total additions since V0.3.0: 108.

All 435 permanent tests passed.
Python dependency verification passed.

Registered modules: 5.
Registered tasks: 15.
Contextualized tasks: 6.
Integrated scientific instruments: 4.

No new external dependency.

## Experimental evidence

    results/exp_030_operational_validation.json

SHA-256:

    66bd3957e3af35e63f7dbfca1b83536692c6ed953de542f5baf57f06917a4378

## Reproduction

    python -m unittest discover -s tests -q
    python -m benchmarks.exp_030_operational_validation

Use a separate working copy without the
existing EXP 030 qualification report.

The reference GPU execution requires the
previously qualified 26-qubit configuration.

Existing experimental evidence is not overwritten.

## Limitations

- Context associations cover six of fifteen tasks.
- Documentary retrieval remains lexical.
- References are curated background summaries.
- The engine does not authenticate external sources.
- References do not establish scientific correctness.
- Combined reports are returned by the integration
  interface but are not automatically archived.
- The qualification JSON preserves integrated reports.
- Scientific calculation records retain existing
  independent persistence behavior.
- Qualification databases are temporary.
- The default knowledge database remains unchanged.
- Quantum execution is classical simulation.
- Z-basis correlations alone do not certify entanglement.
- No language model or autonomous scientific reasoning.

## Conclusion

EXP 030 establishes a deterministic interface
combining scientific knowledge, validated
calculations and traceable references.

Next milestone:

Scientific AI Engine V0.4.0 stable release.
