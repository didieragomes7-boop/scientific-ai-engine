# EXP 031 — Local Intelligence Foundation

Scientific AI Engine V0.5.0-dev

[Version française](EXP_031_LOCAL_INTELLIGENCE_FOUNDATION_FR.md)

## Objective

Establish a qualified local language model runtime
alongside the existing scientific computing engine.

Preserve deterministic scientific execution,
independent validation and existing memory systems.

This experiment introduces local inference
qualification and an advisory resource policy.

It does not yet connect language model outputs
to scientific task execution.

## EXP 031-A — Hardware and Runtime Audit

Reference environment:

| Component | Configuration |
|---|---|
| Operating system | Ubuntu under WSL2 |
| CPU | Intel Core i5-11400F |
| Physical cores | 6 |
| Logical threads | 12 |
| WSL2 RAM | 7.7 GiB |
| GPU | NVIDIA GeForce RTX 3060 Ti |
| GPU memory | 8192 MiB |
| Python | 3.12.3 |
| Ollama | 0.17.7 |
| Qiskit Aer GPU | 0.18.4 |

CPU and GPU scientific simulation remain available.

The existing Python environment is preserved.

## EXP 031-B — Local Inference Qualification

Reference model:

    qwen3:4b-instruct-2507-q4_K_M

| Property | Observed value |
|---|---|
| Architecture | Qwen3 |
| Parameters | 4.0 billion |
| Model format | GGUF |
| Quantization | Q4_K_M |
| Downloaded size | 2497293803 bytes |
| Model license reported by Ollama | Apache 2.0 |
| Requested context length | 4096 tokens |
| Local endpoint | http://127.0.0.1:11434 |

Model digest:

    0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0

The model was downloaded through Ollama.
Inference requests were sent to the local API.

### Structured inference results

| Case | Expected | Observed | Duration | Generation |
|---|---:|---:|---:|---:|
| English arithmetic | 56 | 56 | 48.203 s | 31.61 tokens/s |
| French dot product | 10 | 10 | 0.383 s | 106.58 tokens/s |

Both responses satisfied the requested JSON structure.

These are two individual observations, not a
representative language model performance benchmark.

### GPU memory observations

| Indicator | Observed value |
|---|---:|
| Free VRAM before inference | 7326 MiB |
| Free VRAM with model loaded | 4031 MiB |
| Model memory reported by Ollama | 3571659904 bytes |
| Model VRAM reported by Ollama | 3571659904 bytes |

Ollama reported full GPU placement.

Model unloading was verified before scientific
GPU simulation.

### Scientific GPU compatibility

A two-qubit Bell circuit was simulated using
Qiskit Aer GPU after model unloading.

Shots: 1024.

| Outcome | Count |
|---|---:|
| 00 | 526 |
| 11 | 498 |

GPU execution and shot conservation passed.

This establishes sequential compatibility,
not concurrent execution or physical QPU operation.

Z-basis correlations alone do not certify entanglement.

## EXP 031-C — Inference Resource Policy

Component:

    infrastructure/inference_policy.py

Policy:

    sequential_local_inference_v1

The policy evaluates immutable resource snapshots
against the qualified reference configuration.

### Reference memory budget

| Component | MiB |
|---|---:|
| Observed model VRAM, rounded upward | 3407 |
| Additional margin | 512 |
| GPU reserve, rounded upward | 1639 |
| Required free VRAM | 5558 |
| Minimum available host RAM | 3072 |

The GPU reserve is 20 percent of total VRAM,
rounded upward to a whole MiB.

The policy requires the qualified GPU,
runtime version, model digest and context length.

Any resident Ollama model blocks eligibility.

Scientific handoff requires an idle model inventory.

The existing scientific engine must still perform
its own fresh resource feasibility checks.

### Operational resource inventory

| Indicator | Observed value |
|---|---:|
| Free GPU memory | 7207 MiB |
| Available host memory | 7251 MiB |
| Resident models | 0 |
| Inference preflight | eligible |

### Qualification

| Control | Result |
|---|---:|
| New permanent tests | 12 |
| Total permanent tests | 447/447 |
| Controlled resource cases | 8/8 |
| Scientific handoff cases | 2/2 |
| Dependency integrity | PASS |
| Production memories preserved | PASS |
| Reference inference evidence | PASS |

## Experimental evidence

Runtime probe:

    results/exp_031_runtime_probe.json

SHA-256:

    56b66ccbfc8e14eb54765d1009d8c02ce74877d064818f1803e2418178fae021

Resource qualification:

    results/exp_031_resource_validation.json

SHA-256:

    2980773fbdd68d4ee94d504cbf892500f37097dac4c082e1a1aee95c925d7146

## Reproduction

Permanent tests:

    python -m unittest discover -s tests -q

Resource qualification:

    python -m benchmarks.exp_031_resource_validation

Use a separate working copy without the existing
resource qualification report.

The reference Ollama server must be running locally,
with the qualified model installed and no resident models.

The original runtime probe must remain unchanged.

EXP 031-B was executed using a standalone terminal
probe; the recorded evidence is retained in JSON.

## Limitations

- Only one model, runtime and GPU configuration qualified.
- Two structured inference cases only.
- No general scientific reasoning benchmark.
- Resource policy is advisory.
- Memory is not reserved by the policy.
- Concurrent LLM and scientific execution not qualified.
- No automatic scientific tool execution.
- No semantic retrieval or RAG integration yet.
- No physical quantum computer execution.
- Model weights are managed outside the Git repository.
- No new Python dependency.
- No independent cross-platform qualification.

## Conclusion

EXP 031 establishes the local intelligence foundation
without modifying the existing scientific engine.

Next experiment:

EXP 032 — Local Language Model Interface.
