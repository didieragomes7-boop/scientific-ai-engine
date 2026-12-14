import json
import re
import sqlite3
import subprocess
import sys

from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

from core.engine import ScientificEngine
from core.llm_client import LocalLLMClient

from core.session_contract import (
    ACTIONS,
    compile_session_request,
    parse_session_request
)

from core.scientific_session import (
    ScientificSession,
    SESSION_METHOD
)

from core.tool_execution import TOOL_SYSTEM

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
    verify_evidence,
    assert_idle
)


DESTINATION = (
    ROOT / "results/exp_036_operational_validation.json"
)

RELEASE = (
    ROOT / "results/release_v0.5.0_validation.json"
)

RELEASE_SHA256 = (
    "cc5a4d59eba3efd534c330cf864502700"
    "3aa093abbad8e06e87196821b191541"
)

CORPUS = (
    ROOT
    / "examples/knowledge/scientific_foundation_001.json"
)


def verify_baseline():

    assert verify_evidence()

    assert checksum(RELEASE) == RELEASE_SHA256

    assert len(TOOL_SYSTEM.encode("utf-8")) == 2022

    release = json.loads(
        RELEASE.read_text(encoding="utf-8")
    )

    assert release[
        "release_qualification_passed"
    ] is True

    assert release["permanent_tests_passed"] == 554

    return release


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
        r"^Ran 582 tests in ",
        output,
        re.MULTILINE
    )

    subprocess.run(
        [sys.executable, "-m", "pip", "check"],
        cwd=ROOT,
        check=True,
        timeout=60
    )


def dispatch(
    session,
    events,
    action,
    payload,
    label="primary"
):

    request = compile_session_request({
        "schema_version": 1,
        "action": action,
        "payload": payload
    })

    serialized = json.dumps(
        request.to_dict(),
        ensure_ascii=False,
        allow_nan=False
    ).encode("utf-8")

    parsed = parse_session_request(serialized)

    assert parsed == request

    started = perf_counter()

    report = session.dispatch(parsed)

    elapsed = perf_counter() - started

    assert report["session_method"] == SESSION_METHOD

    assert report["action"] == action

    assert report["request_sha256"] == (
        request.fingerprint()
    )

    assert report["delegation_attempted"] is True

    assert type(report["result"]) is dict

    assert report["status"] == (
        report["result"]["status"]
    )

    events.append({
        "session": label,
        "request": request.to_dict(),
        "report": report,
        "elapsed_seconds": elapsed
    })

    print(
        f"{label}/{action}: "
        f"{report['status']} "
        f"({elapsed:.3f} s)"
    )

    return report["result"]


def verify_generation(report, client):

    assert report["status"] == "success", report

    for key in (
        "generation_attempted",
        "generation_completed",
        "model_idle_verified",
        "reference_digest_rechecked"
    ):

        assert report[key] is True, key

    assert report[
        "scientific_execution_authorized"
    ] is False

    assert report[
        "scientific_execution_performed"
    ] is False

    assert report["response"][
        "structure_validated"
    ] is True

    assert_idle(client)


def require_blocked(report, reason):

    assert report["status"] == "blocked", report

    assert report["reason"] == reason, report

    assert report.get(
        "execution_invoked", False
    ) is False


def approval(proposal):

    return {
        "proposal_id": proposal["proposal_id"],
        "approved_sha256":
            proposal["proposal_sha256"],
        "approved": True
    }


def verify_database(path, table, count):

    assert table in (
        "experiments",
        "knowledge_documents"
    )

    with closing(
        sqlite3.connect(
            path.resolve().as_uri() + "?mode=ro",
            uri=True
        )
    ) as connection:

        assert connection.execute(
            "PRAGMA integrity_check"
        ).fetchall() == [("ok",)]

        assert connection.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0] == count


def qualify(
    session,
    other,
    client,
    memory,
    documents,
    events,
    generation,
    computation
):

    print("\n=== DIRECT GENERATION ===")

    direct = dispatch(
        session,
        events,
        "generate",
        {
            "prompt": (
                "Calculate 17 plus 28. "
                "Return an integer in the answer field."
            ),
            "system": (
                "Return only a JSON object with "
                "exactly one key named answer."
            )
        }
    )

    verify_generation(direct, client)

    assert direct["response"]["output"] == {
        "answer": 45
    }

    assert type(
        direct["response"]["output"]["answer"]
    ) is int

    computation.assert_not_called()

    assert memory.history(limit=100) == []

    executions = []

    for index, case in enumerate(scientific_cases()):

        print(
            "\n=== SESSION TOOL:",
            case["task"],
            "==="
        )

        history = memory.history(limit=100)

        calls = computation.call_count

        proposal = dispatch(
            session,
            events,
            "propose",
            {"question": case["question"]}
        )

        print("Expected:", {
            "task": case["task"],
            "arguments": case["arguments"]
        })

        print("Observed:", proposal.get("plan"))

        expected = verify_proposal(
            proposal, case
        )

        assert computation.call_count == calls

        assert memory.history(limit=100) == history

        assert_idle(client)

        payload = approval(proposal)

        if index == 0:

            print("\n=== SESSION ISOLATION ===")

            blocked = dispatch(
                other,
                events,
                "execute",
                payload,
                label="secondary"
            )

            require_blocked(
                blocked,
                "no_pending_proposal"
            )

            generations_before = (
                generation.call_count
            )

            blocked = dispatch(
                session,
                events,
                "propose",
                {"question": "Another calculation."}
            )

            require_blocked(
                blocked,
                "pending_proposal_exists"
            )

            assert generation.call_count == (
                generations_before
            )

            wrong_id = {
                **payload,
                "proposal_id": "0" * 32
            }

            assert wrong_id["proposal_id"] != (
                payload["proposal_id"]
            )

            blocked = dispatch(
                session,
                events,
                "execute",
                wrong_id
            )

            require_blocked(
                blocked,
                "proposal_identity_mismatch"
            )

            wrong_digest = {
                **payload,
                "approved_sha256": "0" * 64
            }

            blocked = dispatch(
                session,
                events,
                "execute",
                wrong_digest
            )

            require_blocked(
                blocked,
                "proposal_digest_mismatch"
            )

            assert computation.call_count == calls

            assert memory.history(
                limit=100
            ) == history

            print("\n=== INTERLEAVED SESSION RAG ===")

            rag = dispatch(
                session,
                events,
                "rag",
                {
                    "question": (
                        "Using both supplied documents, name "
                        "the entangled two-qubit state examples "
                        "and the phenomenon of jet energy loss. "
                        "Give the two names in that order, "
                        "separated by a semicolon."
                    ),
                    "search_text": "quantum",
                    "limit": 2
                }
            )

            assert rag["status"] == "answered", rag

            verify_generation(
                rag["client_report"],
                client
            )

            assert rag["reference_count"] == 2

            response = rag["response"]

            assert response[
                "citation_membership_verified"
            ] is True

            assert set(response["citations"]) == {
                "S1", "S2"
            }

            references = response[
                "resolved_references"
            ]

            assert {
                ref["document_id"]
                for ref in references
            } == {
                "ibm_quantum_entanglement_001",
                "cern_quark_gluon_plasma_001"
            }

            for ref in references:

                document = documents[
                    ref["document_id"]
                ]

                assert ref["document_sha256"] == (
                    document.fingerprint()
                )

                assert ref["content_sha256"] == (
                    document.content_sha256()
                )

                assert ref["source_url"] == (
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

            assert parts[1] == "jet quenching"

            print("RAG answer:", response["answer"])

            assert computation.call_count == calls

            assert memory.history(
                limit=100
            ) == history

            print("Session isolation: PASS")
            print("Interleaved RAG: PASS")

        # Approval originates from the independent
        # experimental reference, not the model.

        assert payload["approved_sha256"] == (
            expected.fingerprint()
        )

        execution = dispatch(
            session,
            events,
            "execute",
            payload
        )

        assert execution["status"] == (
            "success"
        ), execution

        assert computation.call_count == calls + 1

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

        assert execution["proposal_sha256"] == (
            expected.fingerprint()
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

        replay = dispatch(
            session,
            events,
            "execute",
            payload
        )

        require_blocked(
            replay,
            "no_pending_proposal"
        )

        assert computation.call_count == calls + 1

        assert len(
            memory.history(limit=100)
        ) == len(history) + 1

        assert_idle(client)

        executions.append({
            "case": case,
            "proposal": proposal,
            "execution": execution,
            "replay": replay,
            "independent_result_verified": True,
            "persisted_record_verified": True,
            "passed": True
        })

        print("Independent scientific result: PASS")
        print("SQLite readback: PASS")
        print("Authorization replay blocked: PASS")

    assert len(executions) == 6

    assert computation.call_count == 6

    history = memory.history(limit=100)

    print("\n=== REAL PROPOSAL DISCARD ===")

    case = scientific_cases()[0]

    proposal = dispatch(
        session,
        events,
        "propose",
        {"question": case["question"]}
    )

    verify_proposal(proposal, case)

    payload = {
        "proposal_id": proposal["proposal_id"]
    }

    discarded = dispatch(
        session,
        events,
        "discard",
        payload
    )

    assert discarded["status"] == "discarded"

    assert discarded["discarded"] is True

    repeated = dispatch(
        session,
        events,
        "discard",
        payload
    )

    require_blocked(
        repeated,
        "proposal_not_available"
    )

    rejected = dispatch(
        session,
        events,
        "execute",
        approval(proposal)
    )

    require_blocked(
        rejected,
        "no_pending_proposal"
    )

    print("Discarded proposal cannot execute: PASS")

    print("\n=== UNSUPPORTED SCIENTIFIC REQUEST ===")

    unsupported = dispatch(
        session,
        events,
        "propose",
        {
            "question": (
                "Calculate the eigenvalues of the "
                "matrix [[1,0],[0,2]]. "
                "The requested operation is an "
                "eigenvalue calculation."
            )
        }
    )

    assert unsupported["status"] == (
        "unsupported"
    ), unsupported

    assert unsupported["proposal_id"] is None
    assert unsupported["plan"] is None
    assert unsupported["execution_invoked"] is False

    verify_generation(
        unsupported["client_report"],
        client
    )

    print("\n=== DOCUMENTARY ABSTENTION ===")

    abstention = dispatch(
        session,
        events,
        "rag",
        {
            "question": (
                "What exact number of LHC experiments "
                "studying quark-gluon plasma is stated "
                "in the supplied document? "
                "If no number is stated, use "
                "insufficient_evidence."
            ),
            "search_text": "quark gluon plasma"
        }
    )

    assert abstention["status"] == (
        "insufficient_evidence"
    ), abstention

    verify_generation(
        abstention["client_report"],
        client
    )

    assert abstention["response"]["citations"] == []

    assert abstention["response"][
        "resolved_references"
    ] == []

    assert abstention["response"]["answer"].strip()

    print("\n=== MISSING DOCUMENTARY CONTEXT ===")

    generations_before = generation.call_count

    missing = dispatch(
        session,
        events,
        "rag",
        {
            "question": "Explain the unknown concept.",
            "search_text": "nonexistentkeyword"
        }
    )

    require_blocked(
        missing,
        "no_matching_documents"
    )

    assert generation.call_count == (
        generations_before
    )

    assert computation.call_count == 6

    assert memory.history(limit=100) == history

    print("Missing context blocked before inference: PASS")

    return executions


def main():

    assert __debug__

    if DESTINATION.exists():

        raise FileExistsError(DESTINATION)

    baseline = verify_baseline()

    before = production_snapshot()

    corpus_before = checksum(CORPUS)

    fingerprint = SystemFingerprint()

    system_before = fingerprint.generate()

    assert system_before == (
        baseline["system_fingerprint"]
    )

    print("=== PERMANENT SOFTWARE TESTS ===")

    events = []

    try:

        run_regression_tests()

        assert production_snapshot() == before

        client = LocalLLMClient()

        initial = assert_idle(client)

        print(json.dumps(initial, indent=4))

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
                doc.document_id: doc
                for doc in bundle.documents
            }

            knowledge_before = checksum(
                knowledge_path
            )

            retriever = KnowledgeRetriever(storage)

            session = ScientificSession(
                engine,
                retriever,
                client
            )

            other = ScientificSession(
                engine,
                retriever,
                client
            )

            assert session._client is client
            assert session._rag.client is client
            assert session._tools.client is client

            assert other._tools is not session._tools

            assert memory.history(limit=100) == []

            # Spies count actual calls.
            # No inference or computation is replaced.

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
                    session,
                    other,
                    client,
                    memory,
                    documents,
                    events,
                    generation,
                    computation
                )

                inference_count = (
                    generation.call_count
                )

                execution_count = (
                    computation.call_count
                )

                assert inference_count == 11

                assert execution_count == 6

            assert not session._lock.locked()
            assert not other._lock.locked()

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

        verify_baseline()

        print("Production memories preserved: PASS")
        print("Historical evidence preserved: PASS")

    assert fingerprint.generate() == system_before

    action_counts = Counter(
        event["request"]["action"]
        for event in events
    )

    assert set(action_counts) == ACTIONS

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
        "experiment": "EXP 036-C",
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "session_method": SESSION_METHOD,
        "baseline_release": "v0.5.0",
        "baseline_release_sha256": RELEASE_SHA256,
        "permanent_tests_passed": 582,
        "new_permanent_tests": 28,
        "system_fingerprint": system_before,
        "model": baseline["model"],
        "model_digest": baseline["model_digest"],
        "runtime_version": baseline["runtime_version"],
        "initial_resources": initial,
        "final_resources": final,
        "qualified_session_actions": len(action_counts),
        "action_counts": dict(action_counts),
        "session_dispatches": len(events),
        "session_events": events,
        "real_model_inferences": inference_count,
        "qualified_tools": 6,
        "qualified_instruments": len(instruments),
        "scientific_executions": executions,
        "validated_scientific_executions": execution_count,
        "verified_scientific_archives": 6,
        "knowledge_documents": 5,
        "quantum_shots": shots,
        "maximum_qualified_ghz_qubits": 26,
        "shared_client_verified": True,
        "separate_session_proposals_verified": True,
        "request_fingerprints_verified": True,
        "request_json_roundtrip_verified": True,
        "interleaved_rag_verified": True,
        "discard_verified": True,
        "single_use_authorization_verified": True,
        "missing_context_blocked": True,
        "knowledge_read_only_verified": True,
        "sqlite_integrity_verified": True,
        "production_memories_preserved": True,
        "previous_evidence_preserved": True,
        "fingerprint_verified": True,
        "model_idle_verified": True,
        "experimental_reference_approval_used": True,
        "interactive_human_approval_performed": False,
        "general_user_intent_verified": False,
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

    print("\n=== FINAL SESSION QUALIFICATION ===")
    print("Permanent software tests: 582/582")
    print("Unified session actions: 5/5")
    print("Session dispatches:", len(events))
    print("Action counts:", dict(action_counts))
    print("Real model inferences: 11/11")
    print("Scientific tools: 6/6")
    print("Scientific instruments: 4/4")
    print("Scientific executions: 6/6")
    print("Scientific archives: 6/6")
    print("Quantum shots: 8192")
    print("Maximum GHZ qubits: 26")
    print("Request fingerprints: PASS")
    print("Session isolation: PASS")
    print("Multi-source RAG: PASS")
    print("Proposal discard: PASS")
    print("Single-use authorization: PASS")
    print("Shared LLM client: PASS")
    print("SQLite integrity: PASS")
    print("Model unloading: PASS")
    print("System fingerprint: PASS")
    print("Report SHA256:", checksum(DESTINATION))
    print("OPERATIONAL VALIDATION: True")


if __name__ == "__main__":
    main()
