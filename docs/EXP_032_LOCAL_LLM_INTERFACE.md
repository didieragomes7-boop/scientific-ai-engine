# EXP 032 — Local Language Model Interface

Scientific AI Engine V0.5.0-dev

[Version française](EXP_032_LOCAL_LLM_INTERFACE_FR.md)

## Objective

Integrate the qualified local language model runtime
into the permanent Python architecture.

Preserve scientific resource control, deterministic
calculation, independent validation and memory isolation.

The language model produces structured data.
It does not authorize or execute scientific instruments.

## EXP 032-A — Request and Response Contracts

Component:

    core/llm_contract.py

Contract method:

    local_structured_generation_v1

### Request boundaries

| Property | Qualified contract |
|---|---|
| Model | Qwen3 4B Instruct |
| Requested context | 4096 tokens |
| Maximum prompt | 4096 UTF-8 bytes |
| Maximum system instruction | 2048 UTF-8 bytes |
| Default output limit | 128 tokens |
| Maximum output limit | 256 tokens |
| Temperature | 0 |
| Seed | 42 |
| Output format | JSON object |
| Streaming | Disabled |
| Keep alive | 0 |

Requests are immutable and validated before use.

Unknown request fields and invalid parameter
types are rejected.

### Response validation

The response contract rejects:

- Unexpected model identifiers.
- Incomplete or truncated generations.
- Invalid JSON and duplicate keys.
- Non-finite numeric values.
- Invalid Unicode.
- Excessive JSON size, depth or node count.
- Invalid generation metrics.

The maximum transport response is 1 MiB.
Generated JSON is limited to 16384 bytes,
eight levels of depth and 1024 value nodes.

Structural validity does not establish scientific
correctness or authorize scientific execution.

New permanent contract tests: 14.

## EXP 032-B — Local Transport and Resource Control

Component:

    core/llm_client.py

Client method:

    controlled_local_inference_v1

The client uses Python's standard HTTP library.
No additional Python dependency is required.

The endpoint is fixed to:

    http://127.0.0.1:11434

Supported operations:

| Method | Endpoint |
|---|---|
| GET | /api/version |
| GET | /api/tags |
| GET | /api/ps |
| POST | /api/generate |

HTTP redirects are not followed.

Before generation, the client evaluates the
reference model digest and available resources
using the EXP 031 inference policy.

Reference free VRAM threshold: 5558 MiB.

The client requests model unloading and checks
the resident model inventory before returning
a successful structured response.

The declared reference model digest is checked
again after generation.

An in-process lock prevents overlapping client
calls through this interface.

The lock is not a system-wide GPU reservation.

New permanent client tests: 16.

## EXP 032-C — Operational Qualification

Reference model:

    qwen3:4b-instruct-2507-q4_K_M

Reference Ollama version: 0.17.7.

Reference GPU: NVIDIA GeForce RTX 3060 Ti.

Initial free VRAM: 7249 MiB.

Initial available host memory: 7074 MiB.

### Real structured inferences

| Case | Expected result | Duration | Generation |
|---|---|---:|---:|
| English arithmetic | 108 | 4.938 s | 101.16 tokens/s |
| French dot product | 22 | 3.939 s | 107.03 tokens/s |
| Quantum Bell support | 00, 11 | 3.385 s | 108.40 tokens/s |

All three outputs passed independent expected-answer
checks.

All three model unloading checks passed.

These observations are not a general reasoning
or representative throughput benchmark.

### Controlled resource refusal

The available VRAM value was simulated at
5557 MiB, one MiB below the policy threshold.

The client blocked the request before calling
the generation operation.

Physical GPU memory was not deliberately saturated.

### Quantum GPU compatibility

Following local inference, the existing scientific
engine executed two quantum simulations.

| Task | Qubits | Shots | Duration |
|---|---:|---:|---:|
| Bell state | 2 | 4096 | 261.695 ms |
| GHZ | 26 | 4096 | 794.633 ms |

Both simulations passed independent validation.

Both scientific records were verified in an
isolated temporary SQLite database.

The temporary database passed SQLite integrity
verification.

These calculations were initiated by the
experimental Python protocol, not the LLM.

### Qualification summary

| Control | Result |
|---|---:|
| Permanent tests | 477/477 |
| New contract tests | 14 |
| New client tests | 16 |
| Real structured inferences | 3/3 |
| Controlled resource refusal | PASS |
| Scientific GPU executions | 2/2 |
| Temporary scientific archives | 2/2 |
| Quantum shots | 8192 |
| Maximum qualified GHZ qubits | 26 |
| Model unloading | PASS |
| Production memories preserved | PASS |
| Previous evidence preserved | PASS |
| System fingerprint | PASS |
| New Python dependencies | 0 |

## Python interface

With the reference Ollama server running,
the qualified model installed and resources available:

    from core.llm_contract import compile_request
    from core.llm_client import LocalLLMClient

    request = compile_request({
        "prompt": "Calculate 12 times 9.",
        "system": "Return a JSON object with integer answer."
    })

    report = LocalLLMClient().generate(request)

    if report["status"] == "success":
        print(report["response"]["output"])
    else:
        print(report["error"], report["preflight"])

This example performs local inference only.

No scientific instrument is automatically invoked.

## Experimental evidence

    results/exp_032_operational_validation.json

SHA-256:

    ea8323166e81b153737d500fdad23a65b100b80d96d666032bdd4c77da31369f

## Reproduction

Permanent software tests:

    python -m unittest discover -s tests -q

Operational qualification:

    python -m benchmarks.exp_032_operational_validation

Use a separate working copy without the existing
EXP 032 qualification report.

The reference runtime, model digest, hardware
and system fingerprint must match.

Previous experimental reports must remain unchanged.

## Limitations

- Qualified for the reference local configuration.
- Three simple structured inference cases.
- No general scientific reasoning qualification.
- Byte limits do not guarantee tokenized context fit.
- Fixed local HTTP endpoint is not server authentication.
- The declared digest is not independent weight attestation.
- The resource policy does not reserve memory.
- The lock applies only within a Python process.
- External applications can change resource availability.
- Socket timeouts are not absolute end-to-end deadlines.
- Server-side cancellation is not guaranteed after timeout.
- No simultaneous LLM and scientific GPU qualification.
- No automatic scientific instrument execution.
- No physical quantum processor qualification.
- No documentary RAG integration yet.

## Conclusion

The local language model is now accessible
through a permanent, resource-controlled
Python interface.

Scientific execution remains independent
of language model generation.

Next experiment:

EXP 033 — Scientific Retrieval-Augmented Generation.
