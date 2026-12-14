# Scientific AI Engine

**Version 0.5.0 — Local Intelligence Integration**

Author: Didier Alves Gomes

[Version française](README_FR.md)

## Overview

Scientific AI Engine is an experimental scientific computing
framework designed to plan, execute, validate, benchmark and
store computational experiments.

Its long-term objective is to combine scientific instruments,
mathematical reasoning, resource management and artificial
intelligence within a unified architecture.

The current version combines a deterministic scientific
engine with a qualified local language model, scientific
RAG and explicitly authorized scientific tool calling.
It does not provide unrestricted scientific autonomy.

## Current capabilities

- CPU and NVIDIA GPU quantum simulation.
- Automatic CPU/GPU device selection.
- Hardware and memory resource assessment.
- Explicit CPU thread configuration.
- Single and double precision simulation.
- Scientific workload estimation.
- Execution planning without simulation.
- Statistical sampling preflight.
- Scientific result validation.
- SQLite experiment history.
- Evidence-based performance memory.
- Hardware and software fingerprinting.
- Controlled computational scaling.
- Reproducible experimental benchmarks.

## Scientific modular capabilities

Version 0.3.0 introduces five registered modules,
15 registered tasks and nine workflow-compatible tasks.

| Module | Registered tasks |
|---|---:|
| Quantum computing | 4 |
| Mathematical computing | 7 |
| Scientific data analysis | 2 |
| Computational infrastructure | 1 |
| Scientific memory | 1 |

Integrated scientific instruments:

- NumPy: matrix computation and statistics.
- SciPy: linear systems, numerical integration and regression.
- SymPy: exact symbolic polynomial computation.
- Qiskit Aer: CPU and GPU quantum simulation.

Scientific workflows support ordered execution,
validated result transmission, fail-fast behavior,
deterministic plan fingerprints and SQLite archival.

## Architecture

| Component | Function |
|---|---|
| Scientific Engine | Task coordination |
| Module Registry | Registered scientific capabilities |
| Module Runtime | Scientific execution bindings |
| Workflow Compiler | Structural workflow validation |
| Workflow Executor | Sequential execution and dataflow |
| Workflow CLI | Controlled JSON interface |
| Mathematical Computing | Numerical and symbolic computation |
| Data Analysis | Statistics and linear regression |
| Workflow Memory | Aggregate reports and experiment links |
| Workload Estimator | Mathematical workload estimation |
| Execution Planner | Pre-execution feasibility assessment |
| Resource Manager | Hardware and memory assessment |
| Decision Engine | CPU/GPU device selection |
| Scaling Policy | Controlled computational extension |
| Quantum Engine | Qiskit Aer simulation |
| Scientific Validator | Mathematical and statistical validation |
| Scientific Memory | Experiment persistence |
| Performance Memory | Experimental performance knowledge |
| Evidence Validator | Verification of benchmark evidence |
| Compatibility Guard | System compatibility verification |
| Admissibility Guard | Recommendation qualification |
| Knowledge Memory | Scientific document persistence |
| Knowledge Retriever | Deterministic lexical retrieval |
| Source Bundle | Curated collection contract |
| Knowledge Importer | Atomic document imports |
| Scientific Context | Task-to-reference association |
| Contextual Scientific Engine | Calculations with background references |

## Local intelligence architecture

| Component | Function |
|---|---|
| Inference Policy | Local model resource qualification |
| Local LLM Interface | Bounded structured generation |
| Scientific RAG | Documentary retrieval and citation control |
| Tool Proposal Contract | Immutable scientific proposals |
| Controlled Scientific Tools | Explicit single-use authorization |

Reference runtime: Ollama 0.17.7.

Reference model: qwen3:4b-instruct-2507-q4_K_M.

Six scientific tasks can be proposed through the LLM.
The existing direct computational interface is preserved.

See [V0.5.0 release documentation](docs/RELEASE_V0.5.0.md).

## Installation

Reference environment:

- Python 3.12.3.
- Linux / Ubuntu under WSL2.
- Intel Core i5-11400F.
- NVIDIA GeForce RTX 3060 Ti, 8 GiB.

### CPU environment

    python3.12 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    python -m pip check

### GPU environment

Use a separate Python environment.

The GPU environment requires a compatible NVIDIA driver
and CUDA software configuration.

Install the shared dependencies without the CPU-only
Qiskit Aer distribution, followed by the GPU requirements.

    python3.12 -m venv .venv-gpu
    source .venv-gpu/bin/activate

    (
        set -e
        shared=$(mktemp)
        trap 'rm -f "$shared"' EXIT
        grep -v '^qiskit-aer==' requirements.txt > "$shared"
        python -m pip install -r "$shared" -r requirements-gpu.txt
    )

    python -m pip check

Check available simulation devices:

    python -c 'from qiskit_aer import AerSimulator; print(AerSimulator().available_devices())'

The CPU-only and GPU Aer distributions should not be
installed together in the same environment.

Fresh installation on other systems has not yet been
qualified.

## Reconstruct performance memory

    python -m memory.profile_importer

The tracked experimental profiles reconstruct three
profiles containing 28 performance entries.

Historical entries are retained for traceability.
Only compatible and admissible evidence can support
adaptive execution recommendations.

## Usage

Hardware assessment:

    python main.py resource_scan

Bell state simulation:

    python main.py bell_state --device CPU

Quantum rotation:

    python main.py rotation --theta 60 --shots 4096

Adaptive execution:

    python main.py ghz --device AUTO --qubits 20 --shots 4096

Explicit CPU thread limit:

    python main.py ghz --device CPU --qubits 20 --shots 4096 --cpu-threads 6

Scientific workload planning:

    python main.py superposition --qubits 12 --shots 20480 --plan

Extended GHZ planning:

    python main.py ghz --device AUTO --qubits 26 --shots 4096 --plan

Extended GHZ execution:

    python main.py ghz --device AUTO --qubits 26 --shots 4096

Experiment history:

    python main.py history

## Modular task interface

List registered capabilities:

    python main.py --list-modules

Matrix multiplication:

    python main.py matrix_multiply --inputs '{"a":[[1,2]],"b":[[3],[4]]}'

Linear system:

    python main.py linear_solve --inputs '{"a":[[2,1],[1,3]],"b":[4,7]}'

Exact polynomial integration:

    python main.py symbolic_integrate --inputs '{"coefficients":[0,0,1]}'

Descriptive statistics:

    python main.py descriptive_statistics --inputs '{"values":[98,100,102]}'

Linear regression:

    python main.py linear_regression --inputs '{"x":[0,1,2,3,4],"y":[1,3,4,7,10]}'

## Scientific workflows

Compile a workflow without executing instruments:

    python main.py --workflow examples/workflows/scientific_dataflow.json --plan

Execute and archive a workflow:

    python main.py --workflow examples/workflows/scientific_dataflow.json

Workflows contain between one and eight steps.

The workflow JSON file is limited to 128 KiB.
Individual step inputs are limited to 64 KiB.

References may transmit validated results from
preceding steps into subsequent scientific inputs.

Workflow planning does not instantiate the engine
or create a scientific database.

Execution returns a unique run identifier,
a deterministic plan fingerprint, individual
scientific records and an archival receipt.

Exit codes:

- 0: successful planning or archived execution.
- 1: scientific failure or archival failure.
- 2: invalid CLI request or workflow contract.

Read an archived workflow through Python:

    from memory.workflow_memory import WorkflowMemory
    archive = WorkflowMemory("memory/scientific_memory.db")
    report = archive.load(run_id)

Use a run identifier returned by an archived execution.
The archive schema must already exist.

## Scientific knowledge system

Version 0.4.0 introduces an independent scientific
documentary memory and deterministic knowledge retrieval.

Capabilities:

- Immutable scientific document contracts.
- Source metadata and SHA-256 integrity checks.
- Unicode-aware lexical search.
- Deterministic coverage and weighted ranking.
- Source category filters.
- Curated scientific source bundles.
- Publisher-domain admission policy.
- Atomic and idempotent collection imports.
- Transaction rollback on document conflicts.
- Contextual execution of six scientific tasks.

The initial collection contains five curated summaries
associated with CERN, IBM Quantum Learning, NumPy,
SciPy and SymPy.

Search capacity has been qualified with 1024 short
synthetic documents. Individual source bundles are
limited to 32 documents and 1 MiB.

### Initialize and use scientific knowledge

The following Python example intentionally initializes
the default knowledge database and imports the curated
collection. It is not imported automatically at startup.

The contextual calculation also writes its scientific
record to the default scientific memory.

    from pathlib import Path

    from knowledge.source_bundle import parse_bundle
    from knowledge.storage import KnowledgeStorage
    from knowledge.importer import KnowledgeImporter
    from knowledge.query import compile_query
    from knowledge.retrieval import KnowledgeRetriever

    bundle = parse_bundle(
        Path(
            "examples/knowledge/scientific_foundation_001.json"
        ).read_bytes()
    )

    storage = KnowledgeStorage()
    receipt = KnowledgeImporter(storage).import_bundle(bundle)

    retriever = KnowledgeRetriever(storage)
    result = retriever.search(
        compile_query({"text": "quantum"})
    )

    from core.engine import ScientificEngine
    from knowledge.context import compile_context
    from knowledge.integration import ContextualScientificEngine

    engine = ContextualScientificEngine(
        ScientificEngine(),
        retriever
    )

    report = engine.execute(
        compile_context({"task": "bell_state"}),
        device="CPU",
        qubits=2,
        shots=4096
    )

References provide background information only.
They do not replace independent scientific validation.

The ordinary scientific interface remains available
without documentary context.

## Computational limits

The base quantum execution limit is 20 qubits.

Extended execution is restricted to:

- GHZ circuits.
- 22, 24 or 26 qubits.
- Double precision.
- 4096 shots.
- Native CPU configuration.
- Verified conservative memory budgets.

The extended memory policy requires:

    required_bytes = 3 * statevector_bytes + 512 * 1024**2

The existing 20 percent memory reserve is retained.

GPU extended execution also requires sufficient host RAM.

These limits do not establish general-purpose simulation
capacity at 26 qubits.

## Scientific validation

Supported quantum experiments:

- Bell state.
- Uniform superposition.
- GHZ state.
- Single-qubit Ry rotation.

The current uniform superposition validation method
requires at least five expected observations per outcome:

    minimum_shots = 5 * 2**qubits

With a maximum of one million shots, this criterion
can be satisfied up to 17 qubits.

Planning reports may suggest corrected shot counts.
Parameter corrections are not applied automatically.

## Release validation

| Indicator | Result |
|---|---:|
| Permanent software tests | 554/554 |
| Additional tests since V0.4.0 | 119 |
| Registered modules | 5 |
| Registered tasks | 15 |
| Workflow-compatible tasks | 9 |
| Scientific instruments | 4 |
| LLM-controlled tasks | 6 |
| Scientific documents | 5 |
| Real model inferences in RC | 15/15 |
| Scientific executions in RC | 10/10 |
| Verified scientific archives | 10/10 |
| Simulated quantum shots | 12288 |
| Maximum qualified GHZ qubits | 26 |
| Production memory preservation | PASS |
| Previous experimental evidence | PASS |

[Release V0.5.0 documentation](docs/RELEASE_V0.5.0.md)

[Release V0.5.0 validation report](results/release_v0.5.0_validation.json)

[Historical V0.4.0 validation report](results/release_v0.4.0_validation.json)

The release candidate was qualified from a clean Git
source archive using the existing Python environment.

Fresh installation and independent cross-platform
qualification remain outstanding.

## Automated tests

    python -m unittest discover -s tests -v

## Experimental documentation

Detailed experimental documentation and archived evidence
are available in the docs and results directories.

Recent experiments:

- EXP 017: Scientific reliability.
- EXP 018: CPU execution control.
- EXP 019: Scientific workload planning.
- EXP 020: Controlled computational scaling.
- [EXP 021: Module architecture](docs/EXP_021_MODULE_ARCHITECTURE.md).
- [EXP 022: Mathematical computing](docs/EXP_022_MATHEMATICAL_COMPUTING.md).
- [EXP 023: Symbolic computing](docs/EXP_023_SYMBOLIC_COMPUTING.md).
- [EXP 024: Scientific data analysis](docs/EXP_024_SCIENTIFIC_DATA_ANALYSIS.md).
- [EXP 025: Workflow orchestration](docs/EXP_025_SCIENTIFIC_WORKFLOW.md).
- [EXP 026: Workflow integration](docs/EXP_026_WORKFLOW_INTEGRATION.md).

- [EXP 027: Knowledge foundation](docs/EXP_027_KNOWLEDGE_FOUNDATION.md).
- [EXP 028: Knowledge retrieval](docs/EXP_028_KNOWLEDGE_RETRIEVAL.md).
- [EXP 029: Source acquisition](docs/EXP_029_SOURCE_ACQUISITION.md).
- [EXP 030: Knowledge integration](docs/EXP_030_KNOWLEDGE_INTEGRATION.md).

- EXP 031: Local inference foundation.
- [EXP 032: Local LLM interface](docs/EXP_032_LOCAL_LLM_INTERFACE.md).
- [EXP 033: Scientific RAG](docs/EXP_033_SCIENTIFIC_RAG.md).
- [EXP 034: Scientific tool calling](docs/EXP_034_SCIENTIFIC_TOOL_CALLING.md).
- [EXP 035: Integrated qualification](docs/EXP_035_LOCAL_INTELLIGENCE_QUALIFICATION.md).

## Limitations

- Experimental research software.
- Local LLM qualified only for tested reference requests.
- General intent and semantic grounding are not certified.
- Explicit authorization is required for LLM tool execution.
- No concurrent inference and scientific GPU qualification.
- No autonomous scientific discovery.
- No validated physical quantum computer integration.
- Hardware-specific performance measurements.
- Memory estimates do not guarantee allocation safety.
- Planning does not reserve hardware resources.
- Fixed simulator seeds do not provide independent samples.
- Z-basis correlations do not certify complete quantum states.
- No quantum advantage is claimed.
- No independent cross-platform qualification.
- Bounded numerical and symbolic input domains.
- Deterministic sequential workflows only.
- Quantum tasks are not supported inside workflows.
- Structural planning does not guarantee scientific success.
- No automatic type conversion between scientific tasks.
- No global rollback of previously persisted calculations.
- SHA-256 checksums are not authentication signatures.
- Workflow retrieval does not revalidate every linked calculation.
- No dedicated workflow history CLI.
- Synthetic validation datasets and a small curated scientific corpus.
- No industrial qualification.
- Lexical retrieval only; no semantic embeddings.
- No automatic external source acquisition or authentication.
- Six configured documentary task associations.
- Documentary references are not scientific validation evidence.
- Combined contextual reports are not automatically archived.
- The default documentary database requires explicit initialization.

## Roadmap

| Version | Objective |
|---|---|
| V0.1.0 | Scientific computing foundations |
| V0.2.0 | Resources, optimization and scientific planning |
| V0.3.0 | Multidisciplinary modular architecture |
| V0.4.0 | Scientific knowledge system |
| V0.5.0 | Local language model integration |
| V1.0 | Stable semi-autonomous scientific prototype |

The roadmap remains subject to experimental evidence
and practical scientific and industrial requirements.

## Development methodology

Developed through human-AI collaboration using ChatGPT,
with local execution, experimental verification,
scientific validation and iterative software development.
