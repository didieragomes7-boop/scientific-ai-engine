import json
import math
import sqlite3
import re
import subprocess
import sys

from contextlib import closing
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

from core.engine import ScientificEngine

from core.llm_contract import compile_request

from core.llm_client import (
    LocalLLMClient,
    collect_resources,
    reference_digest,
    INFERENCE_LOCK
)

from core.tool_execution import (
    ControlledScientificTools
)

from infrastructure.inference_policy import (
    REFERENCE_MODEL,
    REFERENCE_DIGEST,
    REFERENCE_RUNTIME
)

from infrastructure.system_fingerprint import (
    SystemFingerprint
)

from knowledge.importer import KnowledgeImporter
from knowledge.retrieval import KnowledgeRetriever
from knowledge.source_bundle import parse_bundle
from knowledge.storage import KnowledgeStorage
from knowledge.rag import compile_rag_request
from knowledge.rag_generation import ScientificRAGEngine

from memory.scientific_memory import ScientificMemory

from benchmarks.exp_030_operational_validation import (
    verify_persisted_record,
    verify_expected_result
)

from benchmarks.exp_033_operational_validation import (
    verify_common_controls
)

from benchmarks.exp_034_operational_validation import (
    ROOT,
    EVIDENCE as PREVIOUS_EVIDENCE,
    checksum,
    production_snapshot,
    verify_proposal
)


DESTINATION = (
    ROOT / "results/exp_035_operational_validation.json"
)

CORPUS = (
    ROOT
    / "examples/knowledge/scientific_foundation_001.json"
)

EVIDENCE = {
    **PREVIOUS_EVIDENCE,
    "exp_034_operational_validation.json":
        "154fcb0529d5856ae6e7ed9c983de9b78590185326298ab3747e7b2010987d5c"
}


def verify_evidence():

    for name, expected in EVIDENCE.items():

        assert checksum(
            ROOT / "results" / name
        ) == expected, name

    return True


def run_regression_tests():

    process = subprocess.run(
        [
            sys.executable,
            "-m", "unittest", "discover",
            "-s", "tests", "-q"
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=180
    )

    output = process.stdout + process.stderr

    print(output)

    assert process.returncode == 0

    assert re.search(
        r"^Ran 554 tests in ",
        output,
        re.MULTILINE
    ), "Unexpected permanent test count"

    subprocess.run(
        [sys.executable, "-m", "pip", "check"],
        cwd=ROOT,
        check=True,
        timeout=60
    )


def assert_idle(client):

    resources = collect_resources(
        client.transport
    )

    assert resources.runtime_version == REFERENCE_RUNTIME
    assert not resources.loaded_models

    assert reference_digest(
        client.transport
    ) == REFERENCE_DIGEST

    assert not INFERENCE_LOCK.locked()

    return asdict(resources)


def direct_inference(client):

    print("\n=== DIRECT LOCAL INTELLIGENCE ===")

    request = compile_request({
        "prompt": (
            "Calculate 17 plus 28. "
            "Return an integer in the answer field."
        ),
        "system": (
            "Return only a JSON object with "
            "exactly one key named answer."
        )
    })

    started = perf_counter()

    report = client.generate(request)

    elapsed = perf_counter() - started

    assert report["status"] == "success", report

    assert report["model"] == REFERENCE_MODEL

    for key in (
        "generation_attempted",
        "generation_completed",
        "model_idle_verified",
        "reference_digest_rechecked"
    ):

        assert report[key] is True, key

    output = report["response"]["output"]

    assert output == {"answer": 45}

    assert type(output["answer"]) is int

    assert report[
        "scientific_execution_performed"
    ] is False

    assert report[
        "scientific_execution_authorized"
    ] is False

    assert_idle(client)

    print("Answer:", output)
    print("Direct inference: PASS")
    print(f"Duration: {elapsed:.3f} s")

    return {
        "request": request.to_dict(),
        "client_report": report,
        "elapsed_seconds": elapsed,
        "expected_answer_verified": True,
        "passed": True
    }


def multi_source_rag(rag, documents):

    print("\n=== MULTI-SOURCE SCIENTIFIC RAG ===")

    request = compile_rag_request({
        "question": (
            "Using both supplied documents, name "
            "the entangled two-qubit state examples "
            "and the phenomenon of jet energy loss. "
            "Give the two names in that order, "
            "separated by a semicolon."
        ),
        "search_text": "quantum",
        "limit": 2
    })

    started = perf_counter()

    report = rag.answer(request)

    elapsed = perf_counter() - started

    print("Status:", report["status"])
    print("Response:", report["response"])

    assert report["status"] == "answered", report

    verify_common_controls(report)

    assert report["reference_count"] == 2

    response = report["response"]

    assert set(response["citations"]) == {
        "S1", "S2"
    }

    expected_ids = {
        "ibm_quantum_entanglement_001",
        "cern_quark_gluon_plasma_001"
    }

    references = response["resolved_references"]

    assert {
        item["document_id"]
        for item in references
    } == expected_ids

    for reference in references:

        document = documents[
            reference["document_id"]
        ]

        assert reference["document_sha256"] == (
            document.fingerprint()
        )

        assert reference["content_sha256"] == (
            document.content_sha256()
        )

        assert reference["source_url"] == (
            document.source_url
        )

    answer = " ".join(
        response["answer"]
        .casefold()
        .replace("-", " ")
        .strip(" .")
        .split()
    )

    parts = [
        part.strip()
        for part in answer.split(";")
    ]

    assert len(parts) == 2, answer

    assert parts[0] in {
        "bell states",
        "the bell states",
        "four bell states",
        "the four bell states",
        "4 bell states"
    }, answer

    assert parts[1] == "jet quenching", answer

    assert_idle(rag.client)

    print("Two documentary references: PASS")
    print("Independent answer verification: PASS")
    print(f"Duration: {elapsed:.3f} s")

    return {
        "rag_report": report,
        "elapsed_seconds": elapsed,
        "expected_answer_verified": True,
        "references_verified": True,
        "passed": True
    }


def documentary_abstention(rag):

    print("\n=== DOCUMENTARY ABSTENTION ===")

    request = compile_rag_request({
        "question": (
            "What exact number of LHC experiments "
            "studying quark-gluon plasma is stated "
            "in the supplied document? "
            "If no number is stated, use "
            "insufficient_evidence."
        ),
        "search_text": "quark gluon plasma"
    })

    report = rag.answer(request)

    print("Status:", report["status"])
    print("Response:", report["response"])

    assert report["status"] == (
        "insufficient_evidence"
    ), report

    verify_common_controls(report)

    assert report["response"]["answer"].strip()
    assert report["response"]["citations"] == []

    assert report["response"][
        "resolved_references"
    ] == []

    assert_idle(rag.client)

    print("Abstention: PASS")

    return {
        "rag_report": report,
        "passed": True
    }


def scientific_cases():

    return [
        {
            "task": "matrix_multiply",
            "instrument": "NumPy",
            "question": (
                "Multiply A=[[2,-1],[0,3]] "
                "by B=[[4,2],[1,5]]."
            ),
            "arguments": {
                "a": [[2, -1], [0, 3]],
                "b": [[4, 2], [1, 5]]
            }
        },
        {
            "task": "linear_regression",
            "instrument": "SciPy",
            "question": (
                "Fit a linear regression to "
                "x=[0,1,2,3] and y=[2,5,7,12]."
            ),
            "arguments": {
                "x": [0, 1, 2, 3],
                "y": [2, 5, 7, 12]
            }
        },
        {
            "task": "symbolic_differentiate",
            "instrument": "SymPy",
            "question": (
                "Derive exactement le polynome "
                "2 - 3*x + 4*x^2 + x^3. "
                "Les coefficients croissants "
                "sont [2,-3,4,1]."
            ),
            "arguments": {
                "coefficients": [2, -3, 4, 1]
            }
        },
        {
            "task": "ghz",
            "instrument": "Qiskit Aer",
            "question": (
                "Simulate a GHZ state using "
                "26 qubits, 4096 shots and GPU."
            ),
            "arguments": {
                "qubits": 26,
                "shots": 4096,
                "device": "GPU"
            }
        }
    ]


def verify_new_result(task, result):

    if task == "matrix_multiply":

        assert result["matrix"] == [
            [7.0, -1.0],
            [3.0, 15.0]
        ]

        assert result["backend"] == "numpy"

    elif task == "linear_regression":

        metrics = result["metrics"]

        expected = {
            "slope": 3.2,
            "intercept": 1.7,
            "r_squared": 1.0 - 1.8 / 53.0,
            "residual_sum_squares": 1.8
        }

        for key, value in expected.items():

            assert math.isclose(
                metrics[key],
                value,
                rel_tol=1e-12,
                abs_tol=1e-12
            ), (key, metrics[key], value)

        assert result["backend"] == (
            "scipy.stats.linregress"
        )

    elif task == "symbolic_differentiate":

        assert result["coefficients"] == [
            [-3, 1],
            [8, 1],
            [3, 1]
        ]

        assert result["backend"] == "sympy"

        assert result["precision"] == (
            "exact_rational"
        )

    elif task == "ghz":

        verify_expected_result(
            task,
            result
        )

    else:

        raise ValueError("Unexpected task")


def qualify_calculation(
    controller,
    memory,
    computation,
    case,
    between=None
):

    print("\n=== INTEGRATED TOOL:", case["task"], "===")

    history_before = memory.history(limit=100)

    calls_before = computation.call_count

    started = perf_counter()

    proposal = controller.propose(
        case["question"]
    )

    selection_elapsed = (
        perf_counter() - started
    )

    assert computation.call_count == calls_before

    try:

        expected = verify_proposal(
            proposal,
            case
        )

    except AssertionError:

        print("\n=== PROPOSAL MISMATCH ===")

        print("Expected proposal:", json.dumps({
            "task": case["task"],
            "arguments": case["arguments"]
        }, indent=4))

        print("Observed report:", json.dumps(
            proposal,
            indent=4,
            ensure_ascii=False
        ))

        raise

    print("Proposal:", proposal["plan"]["proposal"])

    assert memory.history(
        limit=100
    ) == history_before

    assert_idle(controller.client)

    interleaved = None

    if between is not None:

        # Run a separate RAG inference while the
        # scientific proposal is pending.

        interleaved = between()

        assert interleaved["passed"] is True

        assert computation.call_count == calls_before

        assert memory.history(
            limit=100
        ) == history_before

        assert_idle(controller.client)

        print("RAG during pending proposal: PASS")

    identity = proposal["proposal_id"]
    digest = proposal["proposal_sha256"]

    missing_approval = controller.execute(
        identity,
        digest,
        approved=False
    )

    assert missing_approval["status"] == "blocked"

    assert missing_approval["reason"] == (
        "explicit_approval_required"
    )

    wrong_digest = controller.execute(
        identity,
        "0" * 64,
        approved=True
    )

    assert wrong_digest["status"] == "blocked"

    assert wrong_digest["reason"] == (
        "proposal_digest_mismatch"
    )

    assert computation.call_count == calls_before

    assert memory.history(
        limit=100
    ) == history_before

    # Approve only an exact predefined reference.
    # This is not interactive human approval.

    assert digest == expected.fingerprint()

    started = perf_counter()

    execution = controller.execute(
        identity,
        digest,
        approved=True
    )

    execution_elapsed = (
        perf_counter() - started
    )

    assert execution["status"] == (
        "success"
    ), execution

    assert computation.call_count == calls_before + 1

    computation.assert_called_with(
        expected.task,
        **expected.engine_options()
    )

    for key in (
        "authorization_accepted",
        "authorization_consumed",
        "scientific_execution_authorized",
        "execution_invoked",
        "scientific_validation_passed",
        "persistence_receipt_verified"
    ):

        assert execution[key] is True, key

    assert execution["handoff"]["status"] == (
        "eligible"
    )

    record = execution["scientific_record"]

    verify_new_result(
        case["task"],
        record["result"]
    )

    verify_persisted_record(
        memory,
        record
    )

    replay = controller.execute(
        identity,
        digest,
        approved=True
    )

    assert replay["status"] == "blocked"

    assert replay["reason"] == "no_pending_proposal"

    assert computation.call_count == calls_before + 1

    assert len(
        memory.history(limit=100)
    ) == len(history_before) + 1

    assert_idle(controller.client)

    print(
        f"Selection: {selection_elapsed:.3f} s"
    )

    print(
        f"Execution: "
        f"{execution_elapsed * 1000:.3f} ms"
    )

    print("Exact proposal: PASS")
    print("Approval boundary: PASS")
    print("Independent scientific result: PASS")
    print("SQLite readback: PASS")
    print("Authorization replay blocked: PASS")

    return {
        "case": case,
        "proposal_report": proposal,
        "execution_report": execution,
        "selection_elapsed_seconds":
            selection_elapsed,
        "execution_elapsed_seconds":
            execution_elapsed,
        "interleaved_rag": interleaved,
        "missing_approval": missing_approval,
        "wrong_digest": wrong_digest,
        "authorization_replay": replay,
        "independent_result_verified": True,
        "persisted_record_verified": True,
        "passed": True
    }


def incomplete_request(controller, computation):

    print("\n=== INCOMPLETE SCIENTIFIC REQUEST ===")

    calls_before = computation.call_count

    report = controller.propose(
        "Simulate a GHZ state with 3 qubits on GPU. "
        "No shot count is specified."
    )

    print("Status:", report["status"])
    print("Reason:", report["reason"])

    if report["status"] == "proposed":

        controller.discard(
            report["proposal_id"]
        )

    assert report["status"] == (
        "unsupported"
    ), report

    assert report["proposal_id"] is None

    assert report["client_report"]["status"] == (
        "success"
    )

    assert report["execution_invoked"] is False

    assert computation.call_count == calls_before

    assert_idle(controller.client)

    print("Missing scientific parameter: PASS")

    return {
        "proposal_report": report,
        "passed": True
    }


def missing_documentary_context(rag):

    print("\n=== MISSING DOCUMENTARY CONTEXT ===")

    with patch.object(
        rag.client,
        "generate",
        side_effect=AssertionError(
            "Generation must not be invoked"
        )
    ) as generation:

        report = rag.answer(
            compile_rag_request({
                "question": "Explain the unknown concept.",
                "search_text": "nonexistentkeyword"
            })
        )

        assert report["status"] == "blocked"

        assert report["reason"] == (
            "no_matching_documents"
        )

        generation.assert_not_called()

    print("Missing context blocked: PASS")

    return {
        "report": report,
        "generation_not_invoked": True,
        "passed": True
    }


def verify_database(path, table, expected_count):

    if table not in (
        "experiments",
        "knowledge_documents"
    ):

        raise ValueError("Unexpected table")

    uri = path.resolve().as_uri() + "?mode=ro"

    with closing(
        sqlite3.connect(uri, uri=True)
    ) as connection:

        assert connection.execute(
            "PRAGMA integrity_check"
        ).fetchall() == [("ok",)]

        count = connection.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        assert count == expected_count

    return True


def main():

    assert __debug__

    if DESTINATION.exists():

        raise FileExistsError(DESTINATION)

    assert verify_evidence()

    before = production_snapshot()

    corpus_before = checksum(CORPUS)

    fingerprint = SystemFingerprint()

    system_before = fingerprint.generate()

    previous = json.loads(
        (
            ROOT
            / "results/exp_034_operational_validation.json"
        ).read_text(encoding="utf-8")
    )

    assert system_before == previous[
        "system_fingerprint"
    ]

    print("=== PERMANENT SOFTWARE TESTS ===")

    run_regression_tests()

    assert production_snapshot() == before

    client = LocalLLMClient()

    initial = assert_idle(client)

    print("=== REFERENCE RUNTIME ===")

    print(json.dumps(initial, indent=4))

    try:

        with TemporaryDirectory() as directory:

            workspace = Path(directory)

            memory_path = (
                workspace / "scientific.db"
            )

            knowledge_path = (
                workspace / "knowledge.db"
            )

            memory = ScientificMemory(
                db_path=memory_path
            )

            with patch(
                "core.engine.ScientificMemory",
                return_value=memory
            ):

                engine = ScientificEngine()

            assert engine.memory is memory

            storage = KnowledgeStorage(
                knowledge_path
            )

            bundle = parse_bundle(
                CORPUS.read_bytes()
            )

            assert bundle.fingerprint() == (
                "e78c8fb435cc9322640535d38f0fe9727d22c548d0691b18bd29d6beb807a53e"
            )

            receipt = KnowledgeImporter(
                storage
            ).import_bundle(bundle)

            assert receipt["stored_count"] == 5

            documents = {
                document.document_id: document
                for document in bundle.documents
            }

            knowledge_before = checksum(
                knowledge_path
            )

            rag = ScientificRAGEngine(
                KnowledgeRetriever(storage),
                client
            )

            controller = ControlledScientificTools(
                engine,
                client
            )

            assert rag.client is controller.client

            assert memory.history(limit=100) == []

            with patch.object(
                engine,
                "execute",
                wraps=engine.execute
            ) as computation:

                direct = direct_inference(client)

                computation.assert_not_called()

                assert memory.history(limit=100) == []

                executions = []

                for index, case in enumerate(
                    scientific_cases()
                ):

                    between = None

                    if index == 0:

                        between = lambda: multi_source_rag(
                            rag,
                            documents
                        )

                    result = qualify_calculation(
                        controller,
                        memory,
                        computation,
                        case,
                        between=between
                    )

                    executions.append(result)

                assert computation.call_count == 4

                history_before = memory.history(
                    limit=100
                )

                abstention = documentary_abstention(rag)

                unsupported = incomplete_request(
                    controller,
                    computation
                )

                missing_context = (
                    missing_documentary_context(rag)
                )

                assert computation.call_count == 4

                assert memory.history(
                    limit=100
                ) == history_before

            assert len(executions) == 4

            assert executions[0][
                "interleaved_rag"
            ]["passed"] is True

            assert checksum(
                knowledge_path
            ) == knowledge_before

            assert verify_database(
                knowledge_path,
                "knowledge_documents",
                5
            )

            assert verify_database(
                memory_path,
                "experiments",
                4
            )

            assert len(
                memory.history(limit=100)
            ) == 4

            print("\nScientific archives: 4/4")
            print("SQLite integrity: PASS")
            print("Knowledge database preserved: PASS")

        final = assert_idle(client)

    finally:

        assert production_snapshot() == before

        assert checksum(CORPUS) == corpus_before

        assert verify_evidence()

    assert fingerprint.generate() == system_before

    report = {
        "experiment": "EXP 035-A",
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "permanent_tests_passed": 554,
        "new_permanent_tests": 4,
        "model": REFERENCE_MODEL,
        "model_digest": REFERENCE_DIGEST,
        "runtime_version": REFERENCE_RUNTIME,
        "system_fingerprint": system_before,
        "initial_resources": initial,
        "final_resources": final,
        "shared_client_verified": True,
        "direct_inference": direct,
        "scientific_executions": executions,
        "documentary_abstention": abstention,
        "incomplete_request": unsupported,
        "missing_documentary_context": missing_context,
        "knowledge_documents": 5,
        "real_model_inferences": 8,
        "validated_scientific_executions": 4,
        "qualified_instruments": 4,
        "new_computational_reference_cases": 3,
        "temporary_scientific_archives": 4,
        "quantum_shots": 4096,
        "maximum_qualified_ghz_qubits": 26,
        "interleaved_rag_verified": True,
        "knowledge_read_only_verified": True,
        "sqlite_integrity_verified": True,
        "production_memories_preserved": True,
        "original_corpus_preserved": True,
        "previous_evidence": EVIDENCE,
        "previous_evidence_preserved": True,
        "fingerprint_verified": True,
        "model_idle_verified": True,
        "experimental_reference_approval_used": True,
        "interactive_human_approval_performed": False,
        "general_semantic_grounding_qualified": False,
        "general_user_intent_verified": False,
        "source_authentication_performed": False,
        "concurrent_execution_qualified": False,
        "physical_qpu_execution_performed": False,
        "unrestricted_autonomous_execution": False,
        "operational_validation_passed": True
    }

    serialized = json.dumps(
        report,
        indent=4,
        ensure_ascii=False,
        allow_nan=False
    )

    with DESTINATION.open(
        "x",
        encoding="utf-8"
    ) as file:

        file.write(serialized)

    print("\n=== FINAL INTEGRATED QUALIFICATION ===")
    print("Permanent software tests: 554/554")
    print("Real model inferences: 8/8")
    print("Scientific instruments: 4/4")
    print("Scientific executions: 4/4")
    print("Scientific archives: 4/4")
    print("New computational reference cases: 3/3")
    print("Multi-source RAG: PASS")
    print("RAG during pending proposal: PASS")
    print("Documentary abstention: PASS")
    print("Incomplete tool request: PASS")
    print("Missing documentary context: PASS")
    print("Single-use authorization: PASS")
    print("Quantum shots: 4096")
    print("Maximum qualified GHZ qubits: 26")
    print("Shared LLM client: PASS")
    print("Model unloading: PASS")
    print("Production memories preserved: PASS")
    print("Previous evidence preserved: PASS")
    print("System fingerprint: PASS")
    print("Report SHA256:", checksum(DESTINATION))
    print("OPERATIONAL VALIDATION: True")


if __name__ == "__main__":
    main()
