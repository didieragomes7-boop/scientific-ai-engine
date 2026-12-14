import json
import re
import subprocess
import sys

from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

from core.engine import ScientificEngine

from core.intent_contract import (
    INTENT_ACTIONS,
    INTENT_SYSTEM,
    compile_intent_decision
)

from core.intent_engine import (
    ScientificIntentEngine,
    resolve_intent_request,
    DECISION_METHOD
)

from core.llm_client import LocalLLMClient

from core.session_contract import (
    compile_session_request
)

from infrastructure.system_fingerprint import (
    SystemFingerprint
)

from knowledge.importer import KnowledgeImporter
from knowledge.retrieval import KnowledgeRetriever
from knowledge.source_bundle import parse_bundle
from knowledge.storage import KnowledgeStorage

from memory.scientific_memory import ScientificMemory

from benchmarks.exp_030_operational_validation import (
    verify_expected_result,
    verify_persisted_record
)

from benchmarks.exp_034_operational_validation import (
    scientific_cases,
    verify_proposal
)

from benchmarks.exp_035_operational_validation import (
    ROOT,
    checksum,
    production_snapshot,
    assert_idle
)

from benchmarks.exp_036_operational_validation import (
    verify_baseline,
    verify_generation,
    verify_database
)


DESTINATION = (
    ROOT / "results/exp_037_operational_validation.json"
)

PREVIOUS_REPORT = (
    ROOT / "results/exp_036_operational_validation.json"
)

PREVIOUS_SHA256 = (
    "372bf8ac469663e449726e9b55e592b0d1"
    "fb73e66fd9abd25ec8c77c1a09a9d1"
)

CORPUS = (
    ROOT / "examples/knowledge/scientific_foundation_001.json"
)


def verify_previous_evidence():

    baseline = verify_baseline()

    assert checksum(PREVIOUS_REPORT) == (
        PREVIOUS_SHA256
    )

    previous = json.loads(
        PREVIOUS_REPORT.read_text(encoding="utf-8")
    )

    assert previous[
        "operational_validation_passed"
    ] is True

    assert previous["permanent_tests_passed"] == 582

    return baseline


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
        r"^Ran 634 tests in ",
        output,
        re.MULTILINE
    )

    subprocess.run(
        [sys.executable, "-m", "pip", "check"],
        cwd=ROOT,
        check=True,
        timeout=60
    )


def route_case(
    router,
    client,
    events,
    label,
    question,
    expected_action,
    expected_status,
    expected_task=None
):

    print("\n=== INTENT CASE:", label, "===")

    print("Question:", question)

    started = perf_counter()

    report = router.route(question)

    elapsed = perf_counter() - started

    classification = report.get("classification")

    observed = (
        classification.get("decision")
        if type(classification) is dict
        else None
    )

    print("Expected action:", expected_action)
    print("Expected task:", expected_task)
    print("Observed decision:", observed)
    print("Routing status:", report["status"])
    print("Routing reason:", report["reason"])
    print(f"Routing duration: {elapsed:.3f} s")

    events.append({
        "label": label,
        "question": question,
        "expected_action": expected_action,
        "expected_task": expected_task,
        "expected_status": expected_status,
        "report": report,
        "elapsed_seconds": elapsed
    })

    if (
        classification is None
        or classification.get("status")
        != "classified"
        or observed is None
    ):

        print(json.dumps(
            report,
            indent=2,
            ensure_ascii=False
        ))

        raise AssertionError(
            "Intent classification failed: " + label
        )

    assert report["decision_method"] == DECISION_METHOD

    assert report["question"] == question

    verify_generation(
        classification["client_report"],
        client
    )

    decision = compile_intent_decision(
        question,
        observed["route"]
    )

    assert decision.to_dict() == observed

    assert decision.fingerprint() == (
        classification["decision_sha256"]
    )

    assert decision.action == expected_action, (
        label,
        decision.route()
    )

    if expected_task is not None:

        assert decision.detail == (
            expected_task
        ), decision.route()

    assert report["status"] == (
        expected_status
    ), report

    assert report[
        "scientific_execution_authorized"
    ] is False

    assert report[
        "user_intent_verified"
    ] is False

    request, resolution = resolve_intent_request(
        decision, router._retriever
    )

    assert report["retrieval_resolution"] == resolution

    if resolution is not None:

        assert resolution["original_request"] == (
            decision.to_session_request().to_dict()
        )

        assert len(resolution["attempts"]) <= 3

        assert request.payload["question"] == question
        assert request.payload["match_mode"] == "all"

        print("Documentary resolution:", resolution)

    if request is None:

        assert report["session_request"] is None
        assert report["session_report"] is None
        assert report["proposal_available"] is False

    else:

        assert report["session_request"] == (
            request.to_dict()
        )

        delegated = report["session_report"]

        assert delegated["request_sha256"] == (
            request.fingerprint()
        )

        assert delegated["action"] == request.action

        assert delegated["status"] == (
            delegated["result"]["status"]
        )

    assert_idle(client)

    print("Reference intent comparison: PASS")
    print("Decision fingerprint: PASS")

    return report


def control(
    router,
    events,
    label,
    action,
    proposal,
    **overrides
):

    payload = {
        "proposal_id": proposal["proposal_id"]
    }

    if action == "execute":

        payload.update({
            "approved": True,
            "approved_sha256":
                proposal["proposal_sha256"]
        })

    payload.update(overrides)

    request = compile_session_request({
        "schema_version": 1,
        "action": action,
        "payload": payload
    })

    started = perf_counter()

    report = router.control(request)

    elapsed = perf_counter() - started

    assert report["action"] == action

    assert report["request_sha256"] == (
        request.fingerprint()
    )

    events.append({
        "label": label,
        "request": request.to_dict(),
        "report": report,
        "elapsed_seconds": elapsed
    })

    print(
        f"{label}: {report['status']} "
        f"({elapsed:.3f} s)"
    )

    return report


def require_control_block(report, reason):

    assert report["status"] == "blocked", report

    assert report["reason"] == reason, report

    assert report["delegation_attempted"] is False

    assert report["result"] is None


def verify_documentary_result(
    report,
    client,
    documents,
    expected_answer
):

    result = report["session_report"]["result"]

    assert result["status"] == "answered"

    verify_generation(
        result["client_report"],
        client
    )

    response = result["response"]

    assert response[
        "citation_membership_verified"
    ] is True

    assert response["citations"]

    references = response["resolved_references"]

    assert {
        reference["source_label"]
        for reference in references
    } == set(response["citations"])

    assert {
        reference["document_id"]
        for reference in references
    } == {
        "cern_quark_gluon_plasma_001"
    }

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
        .strip(' ."')
        .split()
    )

    assert answer == expected_answer, response

    print("Documentary answer:", response["answer"])
    print("Independent answer check: PASS")
    print("Documentary references: PASS")


def qualify(
    router,
    client,
    memory,
    documents,
    generation,
    computation,
    routes,
    controls
):

    direct = route_case(
        router,
        client,
        routes,
        "direct_arithmetic",
        "What is 17 + 28?",
        "generate",
        "success"
    )

    result = direct["session_report"]["result"]

    verify_generation(result, client)

    output = result["response"]["output"]

    print("Observed direct output:", repr(output))

    print("Expected direct output:", {"answer": 45})

    assert output == {"answer": 45}, output

    assert type(output["answer"]) is int, (
        type(output["answer"]).__name__,
        output
    )

    print("Direct answer: 45")

    computation.assert_not_called()

    rag = route_case(
        router,
        client,
        routes,
        "cern_documentary_question",
        (
            "According to the local CERN summary on "
            "quark-gluon plasma, what is the name of "
            "the phenomenon of jets losing energy? "
            "Return only the phenomenon name."
        ),
        "rag",
        "answered"
    )

    verify_documentary_result(
        rag,
        client,
        documents,
        "jet quenching"
    )

    computation.assert_not_called()

    assert memory.history(limit=100) == []

    executions = []

    for index, case in enumerate(scientific_cases()):

        before = memory.history(limit=100)

        calls = computation.call_count

        routed = route_case(
            router,
            client,
            routes,
            case["task"],
            case["question"],
            "propose",
            "proposed",
            expected_task=case["task"]
        )

        assert routed[
            "task_consistency_verified"
        ] is True

        assert routed["proposal_available"] is True

        proposal = routed["session_report"]["result"]

        expected = verify_proposal(
            proposal, case
        )

        assert computation.call_count == calls

        assert memory.history(
            limit=100
        ) == before

        print("Intent/tool consistency: PASS")
        print("No calculation before approval: PASS")

        if index == 0:

            generation_before = generation.call_count

            blocked = router.route(
                "Start another scientific calculation."
            )

            assert blocked["status"] == "blocked"

            assert blocked["reason"] == (
                "pending_review_required"
            )

            assert blocked["classification"] is None

            assert generation.call_count == (
                generation_before
            )

            wrong_identity = control(
                router,
                controls,
                "wrong_identity",
                "execute",
                proposal,
                proposal_id="0" * 32
            )

            require_control_block(
                wrong_identity,
                "proposal_identity_mismatch"
            )

            wrong_digest = control(
                router,
                controls,
                "wrong_digest",
                "execute",
                proposal,
                approved_sha256="0" * 64
            )

            require_control_block(
                wrong_digest,
                "proposal_digest_mismatch"
            )

            assert computation.call_count == calls

            print("Pending review boundary: PASS")
            print("Incorrect authorizations: PASS")

        # Approve only after checking the independently
        # specified reference task and all arguments.

        assert proposal["proposal_sha256"] == (
            expected.fingerprint()
        )

        approved = control(
            router,
            controls,
            case["task"] + "_approval",
            "execute",
            proposal
        )

        assert approved["status"] == "success", approved

        execution = approved["result"]

        for key in (
            "authorization_accepted",
            "authorization_consumed",
            "scientific_execution_authorized",
            "execution_invoked",
            "scientific_validation_passed",
            "persistence_receipt_verified"
        ):

            assert execution[key] is True, key

        assert execution["proposal_sha256"] == (
            expected.fingerprint()
        )

        assert computation.call_count == calls + 1

        computation.assert_called_with(
            expected.task,
            **expected.engine_options()
        )

        record = execution["scientific_record"]

        assert record["task"] == case["task"]

        assert record["status"] == "success"

        assert record["validation"]["passed"] is True

        verify_expected_result(
            case["task"],
            record["result"]
        )

        verify_persisted_record(memory, record)

        assert len(
            memory.history(limit=100)
        ) == len(before) + 1

        replay = control(
            router,
            controls,
            case["task"] + "_replay",
            "execute",
            proposal
        )

        require_control_block(
            replay,
            "no_reviewable_proposal"
        )

        assert computation.call_count == calls + 1

        assert_idle(client)

        executions.append({
            "case": case,
            "intent_report": routed,
            "execution": execution,
            "replay": replay,
            "independent_result_verified": True,
            "persisted_record_verified": True,
            "passed": True
        })

        print("Independent scientific result: PASS")
        print("SQLite archive: PASS")
        print("Authorization replay: BLOCKED")

    assert computation.call_count == 6

    history = memory.history(limit=100)

    clarification = route_case(
        router,
        client,
        routes,
        "missing_quantum_parameter",
        (
            "Simulate a GHZ state with 3 qubits "
            "on GPU. No shot count is specified."
        ),
        "clarify",
        "clarification_required"
    )

    message = clarification["classification"][
        "decision"
    ]["route"]["message"]

    assert any(
        term in message.casefold()
        for term in (
            "shot",
            "measurement",
            "mesur",
            "tir",
            "échantillon"
        )
    ), message

    print("Clarification:", message)

    unsupported = route_case(
        router,
        client,
        routes,
        "unsupported_eigenvalue_operation",
        (
            "Calculate the eigenvalues of the "
            "matrix [[1,0],[0,2]]. "
            "I want the eigenvalue operation."
        ),
        "clarify",
        "clarification_required"
    )

    assert unsupported["proposal_available"] is False

    abstention = route_case(
        router,
        client,
        routes,
        "documentary_abstention",
        (
            "According to the local CERN summary "
            "on quark-gluon plasma, what exact number "
            "of LHC experiments studying this medium "
            "is stated in the document?"
        ),
        "rag",
        "insufficient_evidence"
    )

    result = abstention["session_report"]["result"]

    verify_generation(
        result["client_report"],
        client
    )

    assert result["response"]["citations"] == []

    assert result["response"][
        "resolved_references"
    ] == []

    assert result["response"]["answer"].strip()

    print("Documentary abstention: PASS")

    case = scientific_cases()[0]

    discard_route = route_case(
        router,
        client,
        routes,
        "discard_candidate",
        case["question"],
        "propose",
        "proposed",
        expected_task=case["task"]
    )

    proposal = discard_route[
        "session_report"
    ]["result"]

    verify_proposal(proposal, case)

    discarded = control(
        router,
        controls,
        "explicit_discard",
        "discard",
        proposal
    )

    assert discarded["status"] == "discarded"

    assert discarded["result"]["discarded"] is True

    rejected = control(
        router,
        controls,
        "discarded_candidate_execution",
        "execute",
        proposal
    )

    require_control_block(
        rejected,
        "no_reviewable_proposal"
    )

    assert computation.call_count == 6

    assert memory.history(limit=100) == history

    assert router._candidate is None

    assert router._quarantined is False

    assert not router._lock.locked()

    print("Discarded proposal cannot execute: PASS")

    return executions


def main():

    assert __debug__

    if DESTINATION.exists():

        raise FileExistsError(DESTINATION)

    baseline = verify_previous_evidence()

    before = production_snapshot()

    corpus_before = checksum(CORPUS)

    fingerprint = SystemFingerprint()

    system_before = fingerprint.generate()

    assert system_before == (
        baseline["system_fingerprint"]
    )

    routes = []
    controls = []

    print("=== PERMANENT SOFTWARE TESTS ===")

    try:

        run_regression_tests()

        assert production_snapshot() == before

        client = LocalLLMClient()

        initial = assert_idle(client)

        print(json.dumps(initial, indent=4))

        print(
            "Intent prompt bytes:",
            len(INTENT_SYSTEM.encode("utf-8"))
        )

        with TemporaryDirectory() as directory:

            root = Path(directory)

            memory_path = root / "scientific.db"

            knowledge_path = root / "knowledge.db"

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
                "e78c8fb435cc9322640535d38f0fe9727d"
                "22c548d0691b18bd29d6beb807a53e"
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

            router = ScientificIntentEngine(
                engine,
                KnowledgeRetriever(storage),
                client
            )

            assert router._client is client

            assert router._session._client is client

            assert router._session._rag.client is client

            assert router._session._tools.client is client

            # Observe actual calls without replacing
            # the model or scientific computations.

            with (
                patch.object(
                    client,
                    "generate",
                    wraps=client.generate
                ) as generation,
                patch.object(
                    engine,
                    "execute",
                    wraps=engine.execute
                ) as computation
            ):

                executions = qualify(
                    router,
                    client,
                    memory,
                    documents,
                    generation,
                    computation,
                    routes,
                    controls
                )

                inference_count = generation.call_count

                execution_count = computation.call_count

                assert inference_count == 22

                assert execution_count == 6

            assert checksum(
                knowledge_path
            ) == knowledge_before

            verify_database(
                memory_path,
                "experiments",
                6
            )

            verify_database(
                knowledge_path,
                "knowledge_documents",
                5
            )

            assert len(
                memory.history(limit=100)
            ) == 6

            print("\nScientific archives: 6/6")
            print("SQLite integrity: PASS")
            print("Knowledge database preserved: PASS")

        final = assert_idle(client)

    finally:

        assert production_snapshot() == before

        assert checksum(CORPUS) == corpus_before

        verify_previous_evidence()

        print("Production memories preserved: PASS")
        print("Previous experimental evidence: PASS")

    assert fingerprint.generate() == system_before

    route_counts = Counter(
        event["expected_action"]
        for event in routes
    )

    assert set(route_counts) == INTENT_ACTIONS

    assert dict(route_counts) == {
        "generate": 1,
        "rag": 2,
        "propose": 7,
        "clarify": 2
    }

    assert len(routes) == 12

    assert len(controls) == 16

    assert len(executions) == 6

    instruments = {
        item["case"]["instrument"]
        for item in executions
    }

    assert len(instruments) == 4

    shots = sum(
        item["execution"]["scientific_record"][
            "result"
        ].get("shots", 0)
        for item in executions
    )

    assert shots == 8192

    report = {
        "experiment": "EXP 037-C",
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "decision_method": DECISION_METHOD,
        "baseline_release": "v0.5.0",
        "previous_exp_036_sha256":
            PREVIOUS_SHA256,
        "permanent_tests_passed": 634,
        "new_permanent_tests": 52,
        "new_tests_since_v0.5.0": 80,
        "system_fingerprint": system_before,
        "model": baseline["model"],
        "model_digest": baseline["model_digest"],
        "runtime_version": baseline["runtime_version"],
        "intent_system_prompt_bytes":
            len(INTENT_SYSTEM.encode("utf-8")),
        "initial_resources": initial,
        "final_resources": final,
        "qualified_intent_actions": 4,
        "reference_intent_cases": len(routes),
        "reference_intent_cases_passed": len(routes),
        "route_counts": dict(route_counts),
        "intent_events": routes,
        "parameter_policy_corrections": sum(
            event["report"]["classification"][
                "decision_policy"
            ] is not None
            for event in routes
        ),
        "control_events": controls,
        "explicit_control_requests": len(controls),
        "real_model_inferences": inference_count,
        "scientific_executions": executions,
        "validated_scientific_executions": execution_count,
        "verified_scientific_archives": 6,
        "qualified_tools": 6,
        "qualified_instruments": 4,
        "knowledge_documents": 5,
        "quantum_shots": shots,
        "maximum_qualified_ghz_qubits": 26,
        "task_consistency_verified": True,
        "decision_fingerprints_verified": True,
        "pending_review_boundary_verified": True,
        "single_use_authorization_verified": True,
        "documentary_answer_verified": True,
        "documentary_abstention_verified": True,
        "clarification_verified": True,
        "discard_verified": True,
        "sqlite_integrity_verified": True,
        "knowledge_read_only_verified": True,
        "production_memories_preserved": True,
        "previous_evidence_preserved": True,
        "model_idle_verified": True,
        "fingerprint_verified": True,
        "experimental_reference_approval_used": True,
        "interactive_human_approval_performed": False,
        "general_user_intent_verified": False,
        "independent_model_consensus_verified": False,
        "real_model_mismatch_observed": False,
        "concurrent_execution_qualified": False,
        "physical_qpu_execution_performed": False,
        "unrestricted_autonomous_execution": False,
        "operational_validation_passed": True
    }

    with DESTINATION.open(
        "x", encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False,
            allow_nan=False
        )

    print("\n=== FINAL INTENT QUALIFICATION ===")
    print("Permanent software tests: 634/634")
    print("Intent actions: 4/4")
    print("Reference intent cases: 12/12")
    print("Intent route counts:", dict(route_counts))
    print("Explicit control requests: 16/16")
    print("Real model inferences: 22/22")
    print("Scientific tools: 6/6")
    print("Scientific instruments: 4/4")
    print("Scientific executions: 6/6")
    print("Scientific archives: 6/6")
    print("Quantum shots: 8192")
    print("Maximum GHZ qubits: 26")
    print("Task consistency: PASS")
    print("Clarification: PASS")
    print("Documentary abstention: PASS")
    print("Pending review boundary: PASS")
    print("Explicit authorization: PASS")
    print("Authorization replay: BLOCKED")
    print("Proposal discard: PASS")
    print("SQLite integrity: PASS")
    print("Model unloading: PASS")
    print("System fingerprint: PASS")
    print("Report SHA256:", checksum(DESTINATION))
    print("OPERATIONAL VALIDATION: True")


if __name__ == "__main__":
    main()
