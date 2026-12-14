import json
import re
import sqlite3
import subprocess
import sys

from contextlib import nullcontext
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import core.tool_execution as tools

from core.engine import ScientificEngine
from core.llm_client import LocalLLMClient
from core.session_contract import compile_session_request

from infrastructure.inference_policy import REFERENCE_MODEL

from infrastructure.system_fingerprint import SystemFingerprint

from knowledge.storage import KnowledgeStorage
from knowledge.retrieval import KnowledgeRetriever
from knowledge.importer import KnowledgeImporter
from knowledge.source_bundle import parse_bundle

from memory.scientific_memory import ScientificMemory

from benchmarks.exp_030_operational_validation import (
    verify_expected_result,
    verify_persisted_record
)

from benchmarks.exp_034_operational_validation import scientific_cases

from benchmarks.exp_035_operational_validation import (
    ROOT,
    checksum,
    production_snapshot,
    assert_idle
)

from benchmarks.exp_036_operational_validation import verify_database

from benchmarks.exp_038_operational_validation import (
    Qualification,
    CORPUS,
    DIRECT,
    step,
    verify_baseline as verify_exp038_baseline
)


PREVIOUS = ROOT / "results/exp_038_operational_validation.json"

PREVIOUS_SHA256 = (
    "3abbae3a6b4e0465e14a8dc34db7a76e4"
    "847a4bb3dfc50a937c5ae53ec7a590b"
)

DESTINATION = ROOT / "results/exp_039_operational_validation.json"

SOURCE_FILES = (
    "core/tool_execution.py",
    "core/scientific_session.py",
    "core/intent_engine.py",
    "core/scientific_orchestrator.py",
    "tests/test_proposal_lifecycle.py",
    "tests/test_operational_failures.py",
    "benchmarks/exp_039_operational_validation.py"
)


def verify_baseline():

    baseline = verify_exp038_baseline()

    assert checksum(PREVIOUS) == PREVIOUS_SHA256

    report = json.loads(
        PREVIOUS.read_text(encoding="utf-8")
    )

    assert report["permanent_tests_passed"] == 666

    assert report["operational_validation_passed"] is True

    return baseline


def source_snapshot():

    return {
        name: checksum(ROOT / name)
        for name in SOURCE_FILES
    }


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
        r"^Ran 692 tests in ",
        output,
        re.MULTILINE
    )

    subprocess.run(
        [sys.executable, "-m", "pip", "check"],
        cwd=ROOT,
        check=True,
        timeout=60
    )


class FaultQualification(Qualification):

    def __init__(self, *args):

        super().__init__(*args)

        self.fault_results = []
        self.control_count = 0

    def prepare_program(self, label, case, negative=True):

        steps = [
            step(
                case["task"],
                case["question"],
                "propose",
                case["task"]
            )
        ]

        if negative:

            steps.append(
                step("unreachable", DIRECT, "generate")
            )

        runner = self.build(label, steps)

        before = self.counts()

        state = self.advance(
            runner, "awaiting_approval", 0
        )

        assert self.counts() == (
            before[0] + 2,
            before[1],
            before[2]
        )

        pending, expected = self.verify_pending(
            state, case
        )

        return runner, pending, expected

    def approval(self, runner, pending):

        request = compile_session_request({
            "schema_version": 1,
            "action": "execute",
            "payload": {
                "proposal_id": pending["proposal_id"],
                "approved_sha256": pending["proposal_sha256"],
                "approved": True
            }
        })

        context = {
            key: pending[key]
            for key in (
                "run_id", "plan_sha256", "step_id"
            )
        }

        self.control_count += 1

        return runner.control(request, **context)

    def verify_terminal(self, runner, pending=None):

        before = self.counts()

        state = runner.snapshot()

        assert state["status"] in (
            "completed", "interrupted"
        )

        rejected = runner.advance()

        assert rejected["command_rejected"] == (
            "advance_not_available"
        )

        if pending is not None:

            replay = self.approval(runner, pending)

            assert replay["command_rejected"] == (
                "no_pending_review"
            )

            assert replay["status"] == state["status"]

        assert self.counts() == before

        assert runner.snapshot() == state

        assert not tools.INFERENCE_LOCK.locked()

        assert_idle(self.client)

        return state

    def verify_failure(
        self,
        runner,
        pending,
        state,
        reason,
        manual_review,
        before,
        execution_delta,
        archive_delta,
        category=None
    ):

        assert state["status"] == "interrupted", state

        assert state["reason"] == reason, state

        assert state["manual_review_required"] is manual_review

        assert state["completed_steps"] == 0
        assert state["pending_review"] is None

        assert len(state["events"]) == 1

        assert state["automatic_execution_authorized"] is False

        assert self.counts() == (
            before[0],
            before[1] + execution_delta,
            before[2] + archive_delta
        )

        event = state["events"][0]

        if category is not None:

            assessment = event["failure_assessment"]

            assert assessment["category"] == category

            assert assessment["automatic_retry_authorized"] is False

            assert assessment["manual_review_required"] is manual_review

            if category == "unknown_outcome":

                assert assessment["execution_invoked"] is None

            else:

                assert assessment["execution_invoked"] is (
                    execution_delta > 0
                )

                assert assessment["authorization_consumed"] is True

        self.verify_terminal(runner, pending)

        print(
            reason,
            "| Executions:", execution_delta,
            "| Archives:", archive_delta,
            "| Manual review:", manual_review,
            "| Replay: BLOCKED",
            "| PASS"
        )

    def save_case(self, label, runner, injection, before):

        state = runner.snapshot()

        after = self.counts()

        self.programs[label] = state

        self.fault_results.append({
            "label": label,
            "injection": injection,
            "status": state["status"],
            "reason": state["reason"],
            "manual_review_required":
                state["manual_review_required"],
            "client_generation_calls": after[0] - before[0],
            "engine_execution_calls": after[1] - before[1],
            "archive_delta": after[2] - before[2],
            "passed": True
        })

    def expiry_case(self, case):

        label = "expired_approval"

        start = self.counts()

        runner, pending, _ = self.prepare_program(
            label, case
        )

        authoritative = (
            runner._router._session._tools._pending
        )

        assert authoritative is not None

        before = self.counts()

        with patch(
            "core.tool_execution.monotonic",
            return_value=authoritative.expires_at
        ):

            state = self.approval(runner, pending)

        self.verify_failure(
            runner, pending, state,
            "proposal_expired",
            False, before, 0, 0
        )

        event = state["events"][0]

        assert event["control_report"] is None

        assert event["review_refresh"]["status"] == "expired"

        assert runner._router._candidate is None

        assert runner._router._session._tools._pending is None

        self.save_case(
            label, runner, "monotonic_clock", start
        )

    def resource_cases(self, case):

        scenarios = (
            ("insufficient_host_ram", "host_ram"),
            ("scientific_handoff_blocked", "resident_model"),
            ("inference_busy", "inference_lock"),
            ("resource_handoff_failed", "resource_probe")
        )

        for reason, injection in scenarios:

            start = self.counts()

            runner, pending, _ = self.prepare_program(
                reason, case
            )

            before = self.counts()

            resources = tools.collect_resources(
                self.client.transport
            )

            if injection == "host_ram":

                fault = patch.object(
                    tools,
                    "collect_resources",
                    return_value=replace(
                        resources,
                        host_available_mib=1024
                    )
                )

            elif injection == "resident_model":

                fault = patch.object(
                    tools,
                    "collect_resources",
                    return_value=replace(
                        resources,
                        loaded_models=(REFERENCE_MODEL,)
                    )
                )

            elif injection == "inference_lock":

                fault = tools.INFERENCE_LOCK

            else:

                fault = patch.object(
                    tools,
                    "collect_resources",
                    side_effect=RuntimeError(
                        "Injected resource probe failure"
                    )
                )

            with fault:

                state = self.approval(runner, pending)

            self.verify_failure(
                runner, pending, state,
                reason, False, before, 0, 0,
                category="pre_execution_failure"
            )

            assert runner._router._candidate is None

            assert (
                runner._router._session._tools._pending
                is None
            )

            self.save_case(
                reason, runner, injection, start
            )

    def transport_case(self, case):

        label = "model_transport_unavailable"

        start = self.counts()

        runner = self.build(
            label,
            [
                step(
                    case["task"],
                    case["question"],
                    "propose",
                    case["task"]
                ),
                step("unreachable", DIRECT, "generate")
            ]
        )

        with patch.object(
            self.client.transport,
            "generate",
            side_effect=ConnectionError(
                "Injected Ollama transport failure"
            )
        ) as failed_transport:

            state = self.advance(
                runner, "interrupted", 0
            )

            failed_transport.assert_called_once()

        assert state["reason"] == "step_error"

        assert state["manual_review_required"] is True

        report = state["events"][0]["route_report"]

        assert report["reason"] == "inference_failed"

        client_report = report["classification"]["client_report"]

        assert client_report["error"]["stage"] == "generation"

        assert client_report["error"]["type"] == "ConnectionError"

        assert client_report["generation_completed"] is False

        assert self.counts() == (
            start[0] + 1,
            start[1],
            start[2]
        )

        self.verify_terminal(runner)

        self.save_case(
            label, runner, "transport_exception", start
        )

        print("Model transport failure: PASS")

    def persistence_case(self, case):

        label = "sqlite_persistence_failure"

        start = self.counts()

        runner, pending, expected = self.prepare_program(
            label, case
        )

        before = self.counts()

        # Real calculation, injected failure at the save boundary.

        with patch.object(
            self.memory,
            "save",
            side_effect=sqlite3.OperationalError(
                "Injected SQLite write failure"
            )
        ) as failed_save:

            state = self.approval(runner, pending)

            failed_save.assert_called_once()

        self.verify_failure(
            runner, pending, state,
            "authorized_execution_failed",
            True, before, 1, 0,
            category="persistence_failure"
        )

        self.computation.assert_called_with(
            expected.task,
            **expected.engine_options()
        )

        result = state["events"][0]["control_report"]["result"]

        assert result["scientific_validation_passed"] is True

        assert result["persistence_receipt_verified"] is False

        record = result["scientific_record"]

        assert "memory_error" in record

        assert "memory_id" not in record

        verify_expected_result(
            case["task"], record["result"]
        )

        self.save_case(
            label, runner, "sqlite_save_exception", start
        )

    def receipt_case(self, case):

        label = "contradictory_execution_receipt"

        start = self.counts()

        runner, pending, expected = self.prepare_program(
            label, case
        )

        before = self.counts()

        original = runner._router.control

        def inconsistent_receipt(request):

            receipt = original(request)

            assert receipt["status"] == "success"

            # Corrupt the returned receipt only.
            # The actual scientific database remains untouched.

            receipt["result"]["status"] = "error"

            return receipt

        with patch.object(
            runner._router,
            "control",
            side_effect=inconsistent_receipt
        ):

            state = self.approval(runner, pending)

        self.verify_failure(
            runner, pending, state,
            "control_outcome_unknown",
            True, before, 1, 1,
            category="unknown_outcome"
        )

        self.computation.assert_called_with(
            expected.task,
            **expected.engine_options()
        )

        record = state["events"][0]["control_report"][
            "result"
        ]["scientific_record"]

        # Independent evidence confirms what really happened.
        # The orchestrator must still reject the inconsistent receipt.

        verify_expected_result(
            case["task"], record["result"]
        )

        verify_persisted_record(
            self.memory, record
        )

        self.save_case(
            label, runner, "receipt_status_corruption", start
        )

    def recovery_case(self, case):

        label = "fresh_healthy_ghz_program"

        start = self.counts()

        runner, pending, expected = self.prepare_program(
            label, case, negative=False
        )

        before = self.counts()

        state = self.approval(runner, pending)

        assert state["status"] == "completed", state

        assert state["completed_steps"] == 1

        assert state["manual_review_required"] is False

        assert state["pending_review"] is None

        assert self.counts() == (
            before[0],
            before[1] + 1,
            before[2] + 1
        )

        result = state["events"][0]["control_report"]["result"]

        for key in (
            "authorization_accepted",
            "authorization_consumed",
            "scientific_execution_authorized",
            "execution_invoked",
            "scientific_validation_passed",
            "persistence_receipt_verified"
        ):

            assert result[key] is True, key

        record = result["scientific_record"]

        self.computation.assert_called_with(
            expected.task,
            **expected.engine_options()
        )

        verify_expected_result(
            case["task"], record["result"]
        )

        verify_persisted_record(
            self.memory, record
        )

        self.verify_terminal(runner, pending)

        self.save_case(
            label, runner, "none", start
        )

        print("Fresh healthy GHZ program: PASS")

    def run(self):

        cases = scientific_cases()

        matrix = next(
            case for case in cases
            if case["task"] == "matrix_multiply"
        )

        ghz = next(
            case for case in cases
            if case["task"] == "ghz"
        )

        self.expiry_case(matrix)

        self.resource_cases(matrix)

        self.transport_case(matrix)

        self.persistence_case(matrix)

        self.receipt_case(matrix)

        self.recovery_case(ghz)

        assert len(self.programs) == 9

        assert len(self.fault_results) == 9

        assert self.counts() == (17, 3, 2)

        assert self.control_count == 16

        assert sum(
            state["status"] == "interrupted"
            for state in self.programs.values()
        ) == 8

        assert sum(
            state["status"] == "completed"
            for state in self.programs.values()
        ) == 1


def main():

    assert __debug__

    if DESTINATION.exists():
        raise FileExistsError(DESTINATION)

    baseline = verify_baseline()

    before = production_snapshot()
    source_before = source_snapshot()
    corpus_before = checksum(CORPUS)

    fingerprint = SystemFingerprint()

    system_before = fingerprint.generate()

    assert system_before == baseline["system_fingerprint"]

    qualification = None

    try:

        print("=== PERMANENT SOFTWARE TESTS ===")

        run_regression_tests()

        assert production_snapshot() == before

        client = LocalLLMClient()

        initial = assert_idle(client)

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

            storage = KnowledgeStorage(knowledge_path)

            bundle = parse_bundle(CORPUS.read_bytes())

            assert bundle.fingerprint() == (
                "e78c8fb435cc9322640535d38f0fe9727d"
                "22c548d0691b18bd29d6beb807a53e"
            )

            receipt = KnowledgeImporter(storage).import_bundle(
                bundle
            )

            assert receipt["stored_count"] == 5

            knowledge_before = checksum(knowledge_path)

            documents = {
                document.document_id: document
                for document in bundle.documents
            }

            retriever = KnowledgeRetriever(storage)

            with (
                patch.object(
                    client, "generate",
                    wraps=client.generate
                ) as generation,
                patch.object(
                    client.transport, "generate",
                    wraps=client.transport.generate
                ) as real_transport,
                patch.object(
                    engine, "execute",
                    wraps=engine.execute
                ) as computation
            ):

                qualification = FaultQualification(
                    engine,
                    retriever,
                    client,
                    memory,
                    documents,
                    generation,
                    computation
                )

                qualification.run()

                assert generation.call_count == 17

                # The injected transport failure bypasses
                # the real transport observer.

                assert real_transport.call_count == 16

                assert computation.call_count == 3

            assert checksum(knowledge_path) == knowledge_before

            verify_database(
                knowledge_path,
                "knowledge_documents",
                5
            )

            verify_database(
                memory_path,
                "experiments",
                2
            )

            archives = memory.history(limit=100)

            assert len(archives) == 2

            assert {
                item["record"]["task"]
                for item in archives
            } == {"matrix_multiply", "ghz"}

            print("Independent archive verification: PASS")

            print("SQLite integrity: PASS")

        final = assert_idle(client)

    except Exception:

        if (
            qualification is not None
            and qualification.current is not None
        ):

            print("=== FAILURE DIAGNOSTIC ===")

            print(json.dumps(
                qualification.current.snapshot(),
                indent=2,
                ensure_ascii=False,
                allow_nan=False
            ))

        raise

    finally:

        assert production_snapshot() == before

        assert source_snapshot() == source_before

        assert checksum(CORPUS) == corpus_before

        verify_baseline()

        print("Production memories preserved: PASS")
        print("Source files preserved: PASS")
        print("Historical evidence preserved: PASS")

    assert fingerprint.generate() == system_before

    report = {
        "experiment": "EXP 039-C",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "baseline_release": "v0.5.0",
        "previous_exp_038_sha256": PREVIOUS_SHA256,
        "permanent_tests_passed": 692,
        "new_permanent_tests": 26,
        "new_tests_since_v0.5.0": 138,
        "system_fingerprint": system_before,
        "model": baseline["model"],
        "model_digest": baseline["model_digest"],
        "initial_resources": initial,
        "final_resources": final,
        "qualified_programs": 9,
        "correctly_interrupted_programs": 8,
        "completed_programs": 1,
        "client_generation_calls": 17,
        "real_model_inferences": 16,
        "injected_transport_failures": 1,
        "explicit_control_requests": 16,
        "real_scientific_executions": 3,
        "verified_scientific_archives": 2,
        "completed_scientific_programs": 1,
        "fresh_healthy_program_verified": True,
        "quantum_shots": 4096,
        "maximum_qualified_ghz_qubits": 26,
        "proposal_ttl_seconds": tools.APPROVAL_TTL_SECONDS,
        "fault_results": qualification.fault_results,
        "programs": qualification.programs,
        "source_sha256": source_before,
        "sqlite_integrity_verified": True,
        "authorization_replay_rejection_verified": True,
        "automatic_retry_performed": False,
        "persistent_resume_qualified": False,
        "physical_resource_exhaustion_performed": False,
        "physical_database_corruption_performed": False,
        "physical_qpu_execution_performed": False,
        "production_memories_preserved": True,
        "previous_evidence_preserved": True,
        "knowledge_read_only_verified": True,
        "source_integrity_verified": True,
        "model_idle_verified": True,
        "system_fingerprint_verified": True,
        "experimental_reference_approval_used": True,
        "interactive_human_approval_performed": False,
        "operational_validation_passed": True
    }

    serialized = json.dumps(
        report,
        indent=4,
        ensure_ascii=False,
        allow_nan=False
    )

    with DESTINATION.open("x", encoding="utf-8") as file:

        file.write(serialized + "\n")

    print("\n=== FINAL ROBUSTNESS QUALIFICATION ===")

    for key in (
        "permanent_tests_passed",
        "qualified_programs",
        "correctly_interrupted_programs",
        "completed_programs",
        "client_generation_calls",
        "real_model_inferences",
        "injected_transport_failures",
        "explicit_control_requests",
        "real_scientific_executions",
        "verified_scientific_archives",
        "quantum_shots",
        "maximum_qualified_ghz_qubits"
    ):

        print(f"{key}: {report[key]}")

    print("Proposal lifecycle: PASS")
    print("Pre-execution failure protection: PASS")
    print("Persistence failure protection: PASS")
    print("Unknown outcome protection: PASS")
    print("Fresh healthy scientific program: PASS")
    print("Authorization replay: BLOCKED")
    print("Automatic retry: DISABLED")
    print("Model unloading: PASS")
    print("Report SHA256:", checksum(DESTINATION))
    print("OPERATIONAL VALIDATION: True")


if __name__ == "__main__":
    main()
