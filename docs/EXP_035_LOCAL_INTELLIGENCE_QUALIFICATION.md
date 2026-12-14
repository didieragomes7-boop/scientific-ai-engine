# EXP 035 — Integrated Local Intelligence Qualification

Scientific AI Engine V0.5.0-dev

[Version française](EXP_035_LOCAL_INTELLIGENCE_QUALIFICATION_FR.md)

## Objective

Qualify the local intelligence, documentary retrieval,
scientific tool selection, controlled authorization,
computational execution and scientific memory within
one sequential experimental session.

The experiment uses one shared LocalLLMClient and
one ControlledScientificTools instance.

No new scientific instrument or Python dependency
is introduced.

## Reference configuration

- GPU: NVIDIA GeForce RTX 3060 Ti.
- Runtime: Ollama 0.17.7.
- Model: qwen3:4b-instruct-2507-q4_K_M.
- Requested model context: 4096 tokens.
- Scientific corpus: five curated summaries.
- Scientific instruments: Qiskit Aer, NumPy, SciPy and SymPy.

## EXP 035-A — Initial integrated qualification

The initial run successfully completed direct inference,
multi-source RAG, four scientific calculations and their
archive readback checks.

The final incomplete-request test failed because the
model proposed a GHZ simulation without the mandatory
shots argument.

The argument validator rejected this proposal.

No scientific execution was authorized for that request.

The operational qualification report was not created.

## EXP 035-A.1 — Missing parameter handling

The tool selection prompt was strengthened with:

- An explicit requirement for all mandatory arguments.
- A prohibition against inventing a missing shot count.
- An example of an incomplete Bell-state request.

Two permanent regression tests were added.

The original incomplete GHZ request was successfully
requalified with the following output:

    {"status":"unsupported","reason":"Missing required shot count."}

However, the full rerun exposed a symbolic tool
selection mismatch.

## EXP 035-A.2 — Symbolic regression diagnosis

The diagnostic protocol exposed the precise mismatch.

Expected task:

    symbolic_differentiate

Observed task:

    symbolic_integrate

The polynomial coefficients were correct in both cases:

    [2, -3, 4, 1]

The proposal was structurally valid but did not match
the intended mathematical operation.

The experimental reference comparison rejected it.
No symbolic calculation was authorized.

Detailed mismatch diagnostics were added to the
EXP 035 operational protocol.

## EXP 035-A.3 — Symbolic intent correction

The tool selection prompt was strengthened with explicit
French and English distinctions between differentiation
and integration.

Two additional permanent tests were introduced:

- Verify symbolic operation disambiguation instructions.
- Verify that approval of a different proposal fingerprint
  cannot authorize the observed intent mismatch.

Scientific argument validators, authorization controls
and independent acceptance criteria remained unchanged.

The final system prompt occupies 2022 UTF-8 bytes out
of the permitted 2048-byte budget.

### Real selection regression qualification

| Case | Result |
|---|---|
| Symbolic differentiation | PASS |
| Symbolic integration | PASS |
| Bell state selection | PASS |
| Missing shot count | PASS |
| Unsupported eigenvalue calculation | PASS |

All five real selection checks succeeded.

No scientific execution was performed during this
selection regression qualification.

These five checks were performed separately from
the eight inferences in the final integrated report.

## Final integrated qualification

### Direct inference

The model returned:

    {"answer":45}

Elapsed time: 3.601 seconds.

### Multi-source scientific RAG

The system retrieved two curated documents attributed
to IBM Quantum Learning and CERN.

Observed answer:

    Bell states; jet quenching

Both source labels were resolved and checked against
the original local documentary records.

Elapsed time: 3.984 seconds.

The RAG inference was performed while a scientific
matrix multiplication proposal was pending.

The pending proposal was preserved. No calculation
was invoked before authorization.

### Scientific execution results

| Task | Selection (s) | Controlled execution (ms) |
|---|---:|---:|
| Matrix multiplication | 4.185 | 57.617 |
| Linear regression | 4.148 | 312.947 |
| Symbolic differentiation | 4.086 | 79.078 |
| GHZ 26 qubits, GPU | 4.145 | 780.937 |

Combined selection time: 16.564 seconds.

Mean selection time: 4.141 seconds.

Combined controlled execution time: 1230.579 ms.

The values are derived from the displayed rounded
experimental timings.

### Independent reference results

Matrix multiplication:

    [[7, -1], [3, 15]]

Linear regression:

    slope = 3.2
    intercept = 1.7
    residual sum of squares = 1.8
    R-squared = 1 - 1.8/53

Symbolic differentiation:

    d/dx (2 - 3x + 4x^2 + x^3)
    = -3 + 8x + 3x^2

Quantum simulation:

    GHZ state
    26 qubits
    GPU
    double precision
    4096 shots

The GHZ simulation passed the existing independent
scientific validation and reference checks.

### Authorization and memory

Each calculation was authorized only after matching
the predefined experimental reference fingerprint.

Missing approval, incorrect fingerprints and
authorization replay were blocked.

Four successful scientific records were stored and
read back from an isolated temporary SQLite database.

The temporary documentary database remained unchanged.

Both databases passed SQLite integrity verification.

### Refusal and abstention

- Documentary insufficiency: correctly identified.
- Missing scientific shot count: correctly identified.
- Missing documentary context: blocked before generation.

## Qualification summary

| Control | Result |
|---|---:|
| Permanent software tests | 554/554 |
| New permanent tests | 4 |
| Separate real selection regression checks | 5/5 |
| Final integrated model inferences | 8/8 |
| Scientific instruments | 4/4 |
| Scientific executions | 4/4 |
| New computational reference cases | 3/3 |
| Scientific archive readback | 4/4 |
| Documentary corpus | 5 documents |
| Multi-source RAG | PASS |
| RAG during pending proposal | PASS |
| Single-use authorization | PASS |
| Quantum shots | 4096 |
| Maximum qualified GHZ qubits | 26 |
| Shared LLM client | PASS |
| Model unloading | PASS |
| Production memories preserved | PASS |
| Previous experimental evidence preserved | PASS |
| System fingerprint | PASS |
| Additional Python dependencies | 0 |

## Experimental evidence

Final report:

    results/exp_035_operational_validation.json

SHA-256:

    6c30b37b7ef54dee6084f7ca97e60ef222cbdb85823414be93d70ab766f33333

The final JSON report records the successful integrated
run. The preceding failures and separate selection
regression checks are documented from terminal evidence.

The raw diagnostic logs are not included in this commit.

## Reproduction

Permanent tests:

    python -m unittest discover -s tests -q

Integrated operational qualification:

    python -u -m benchmarks.exp_035_operational_validation

Use a separate working copy without an existing EXP 035
report, on the qualified reference configuration.

Earlier experimental evidence must remain intact.

## Limitations

- Qualification covers the tested reference requests.
- Prompt instructions do not guarantee general model compliance.
- General user intent and semantic grounding are not certified.
- External source authenticity is not independently verified.
- Authorization originates from predefined experimental references.
- Interactive human approval was not tested.
- Execution is sequential, not concurrent.
- The in-process lock does not reserve GPU resources system-wide.
- Quantum execution uses a simulator, not a physical QPU.
- The Z-basis checks alone do not certify entanglement.
- No unrestricted autonomous scientific execution.

## Conclusion

The local intelligence, scientific knowledge system,
controlled tool selection, scientific execution and
memory have been jointly qualified in a single
sequential experimental session.

All five development experiments of V0.5.0 are now
operationally qualified.

The next milestone is the V0.5.0 release qualification.
