import json
import re
import subprocess
import sys

from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

from core.engine import ScientificEngine

from core.intent_contract import compile_intent_decision

from core.intent_engine import apply_parameter_policy

from core.llm_client import LocalLLMClient

from core.orchestration_contract import (
    MAX_STEPS,
    compile_scientific_plan
)

from core.scientific_orchestrator import (
    ScientificOrchestrator,
    ORCHESTRATION_METHOD
)

from core.session_contract import compile_session_request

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
    verify_generation,
    verify_database
)

from benchmarks.exp_037_operational_validation import (
    verify_previous_evidence,
    verify_documentary_result
)


PREVIOUS = ROOT / "results/exp_037_operational_validation.json"

PREVIOUS_SHA256 = (
    "b3d099263945fb7c91415de6332d0ea6b"
    "06434a8d3fa14a75ff30eb66ceb557f"
)

DESTINATION = ROOT / "results/exp_038_operational_validation.json"

CORPUS = (
    ROOT / "examples/knowledge/scientific_foundation_001.json"
)

DIRECT = "What is 17 + 28?"

DOCUMENTARY = (
    "According to the local CERN summary on "
    "quark-gluon plasma, what is the name of "
    "the phenomenon of jets losing energy? "
    "Return only the phenomenon name."
)

ABSTENTION = (
    "According to the local CERN summary on "
    "quark-gluon plasma, what exact number "
    "of LHC experiments studying this medium "
    "is stated in the document?"
)

MISSING_SHOTS = (
    "Simulate a GHZ state with 3 qubits on GPU. "
    "No shot count is specified."
)


def verify_baseline():

    baseline = verify_previous_evidence()

    assert checksum(PREVIOUS) == PREVIOUS_SHA256

    previous = json.loads(
        PREVIOUS.read_text(encoding="utf-8")
    )

    assert previous["operational_validation_passed"] is True
    assert previous["permanent_tests_passed"] == 634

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
        r"^Ran 666 tests in ",
        output,
        re.MULTILINE
    )

    subprocess.run(
        [sys.executable, "-m", "pip", "check"],
        cwd=ROOT,
        check=True,
        timeout=60
    )


def step(identifier, question, action, task=None):

    return {
        "step_id": identifier,
        "question": question,
        "expected_action": action,
        "expected_task": task
    }


class Qualification:

    def __init__(
        self,
        engine,
        retriever,
        client,
        memory,
        documents,
        generation,
        computation
    ):

        self.engine = engine
        self.retriever = retriever
        self.client = client
        self.memory = memory
        self.documents = documents
        self.generation = generation
        self.computation = computation

        self.programs = {}
        self.commands = []
        self.executions = []
        self.routes = []
        self.current = None

    def build(self, label, steps):

        plan = compile_scientific_plan({
            "schema_version": 1,
            "objective": label,
            "steps": steps
        })

        runner = ScientificOrchestrator(
            plan,
            self.engine,
            self.retriever,
            self.client
        )

        self.current = runner

        state = runner.snapshot()

        assert state["status"] == "ready"
        assert state["completed_steps"] == 0
        assert state["events"] == []
        assert state["plan_sha256"] == plan.fingerprint()
        assert state["total_steps"] == len(steps)
        assert state["automatic_execution_authorized"] is False

        print("\n=== PROGRAM:", label, "===")
        print("Run ID:", state["run_id"])
        print("Plan SHA256:", state["plan_sha256"])
        print("Steps:", len(steps))

        return runner

    def counts(self):

        return (
            self.generation.call_count,
            self.computation.call_count,
            len(self.memory.history(limit=100))
        )

    def advance(self, runner, expected_state, completed):

        before = self.counts()

        started = perf_counter()

        state = runner.advance()

        elapsed = perf_counter() - started

        after = self.counts()

        print(
            "Advance:",
            state["status"],
            "| Completed:",
            state.get("completed_steps"),
            "| Duration:",
            round(elapsed, 3),
            "s"
        )

        assert after[1:] == before[1:], (
            "Unexpected calculation or archive before approval"
        )

        assert state["status"] == expected_state, state["reason"]
        assert state["completed_steps"] == completed
        assert state["automatic_execution_authorized"] is False

        assert_idle(self.client)

        return state

    def verify_route(self, event, action, task=None):

        report = event["route_report"]

        classification = report["classification"]

        assert classification["status"] == "classified"

        verify_generation(
            classification["client_report"],
            self.client
        )

        question = report["question"]

        original = compile_intent_decision(
            question,
            classification["client_report"][
                "response"
            ]["output"]
        )

        assert original.to_dict() == (
            classification["model_decision"]
        )

        assert original.fingerprint() == (
            classification["model_decision_sha256"]
        )

        decision, policy = apply_parameter_policy(original)

        assert decision.to_dict() == classification["decision"]
        assert decision.fingerprint() == classification["decision_sha256"]
        assert policy == classification["decision_policy"]

        assert decision.action == action

        if task is not None:
            assert decision.detail == task

        assert report["scientific_execution_authorized"] is False

        self.routes.append({
            "step_id": event["step_id"],
            "action": action,
            "task": task,
            "route_status": report["status"],
            "decision_sha256": decision.fingerprint()
        })

        print(
            "Verified intent:",
            event["step_id"],
            action,
            task
        )

        return report, decision

    def control(
        self,
        runner,
        pending,
        action="execute",
        reject=None,
        context_overrides=None,
        payload_overrides=None
    ):

        context = {
            key: pending[key]
            for key in ("run_id", "plan_sha256", "step_id")
        }

        payload = {
            "proposal_id": pending["proposal_id"]
        }

        if action == "execute":

            payload.update({
                "approved": True,
                "approved_sha256": pending["proposal_sha256"]
            })

        context.update(context_overrides or {})
        payload.update(payload_overrides or {})

        request = compile_session_request({
            "schema_version": 1,
            "action": action,
            "payload": payload
        })

        before = self.counts()

        started = perf_counter()

        state = runner.control(request, **context)

        elapsed = perf_counter() - started

        after = self.counts()

        self.commands.append({
            "context": context,
            "request": request.to_dict(),
            "request_sha256": request.fingerprint(),
            "status": state["status"],
            "reason": state["reason"],
            "command_rejected": state["command_rejected"],
            "elapsed_seconds": elapsed,
            "inference_delta": after[0] - before[0],
            "execution_delta": after[1] - before[1],
            "archive_delta": after[2] - before[2]
        })

        print(
            "Control:",
            action,
            "| State:",
            state["status"],
            "| Rejected:",
            state["command_rejected"],
            "| Duration:",
            round(elapsed, 3),
            "s"
        )

        assert after[0] == before[0]

        if reject is not None:

            assert state["command_rejected"] == reject
            assert after == before

        else:

            assert state["command_rejected"] is None

            if action == "execute":

                assert after[1] == before[1] + 1
                assert after[2] == before[2] + 1

            else:

                assert after == before

        assert_idle(self.client)

        return state

    def verify_pending(self, state, case):

        pending = state["pending_review"]

        assert pending["run_id"] == state["run_id"]
        assert pending["plan_sha256"] == state["plan_sha256"]
        assert pending["step_id"] == case["task"]
        assert pending["task"] == case["task"]
        assert pending["approval_required"] is True

        report, _ = self.verify_route(
            state["events"][-1],
            "propose",
            case["task"]
        )

        result = report["session_report"]["result"]

        expected = verify_proposal(result, case)

        verify_generation(
            result["client_report"],
            self.client
        )

        assert pending["proposal"] == expected.to_dict()
        assert pending["proposal_sha256"] == expected.fingerprint()
        assert pending["proposal_id"] == result["proposal_id"]

        print("Independent proposal comparison: PASS")

        return pending, expected

    def successful_program(self):

        cases = scientific_cases()

        steps = [
            step("direct", DIRECT, "generate"),
            step("documentary", DOCUMENTARY, "rag")
        ]

        steps.extend(
            step(
                case["task"],
                case["question"],
                "propose",
                case["task"]
            )
            for case in cases
        )

        assert len(steps) == MAX_STEPS == 8

        runner = self.build("multidisciplinary_program", steps)

        state = self.advance(
            runner, "awaiting_approval", 2
        )

        assert len(state["events"]) == 3

        direct, _ = self.verify_route(
            state["events"][0], "generate"
        )

        direct_result = direct["session_report"]["result"]

        verify_generation(direct_result, self.client)

        output = direct_result["response"]["output"]

        assert output == {"answer": 45}
        assert type(output["answer"]) is int

        documentary, _ = self.verify_route(
            state["events"][1], "rag"
        )

        verify_documentary_result(
            documentary,
            self.client,
            self.documents,
            "jet quenching"
        )

        assert self.counts() == (6, 0, 0)

        print("Direct and documentary stages: PASS")

        previous_pending = None

        for index, case in enumerate(cases):

            if index > 0:

                state = self.advance(
                    runner,
                    "awaiting_approval",
                    index + 2
                )

            pending, expected = self.verify_pending(
                state, case
            )

            assert self.computation.call_count == index

            # Repeated advance must not execute or infer.

            before = self.counts()

            repeated = runner.advance()

            assert repeated["command_rejected"] == (
                "advance_not_available"
            )

            assert repeated["pending_review"] == pending
            assert self.counts() == before

            if index == 0:

                for field, wrong in (
                    ("run_id", "0" * 32),
                    ("plan_sha256", "0" * 64),
                    ("step_id", "wrong_step")
                ):

                    rejected = self.control(
                        runner,
                        pending,
                        reject="review_context_mismatch",
                        context_overrides={field: wrong}
                    )

                    assert rejected["pending_review"] == pending

                for field, wrong, reason in (
                    (
                        "proposal_id",
                        "0" * 32,
                        "proposal_identity_mismatch"
                    ),
                    (
                        "approved_sha256",
                        "0" * 64,
                        "proposal_digest_mismatch"
                    )
                ):

                    rejected = self.control(
                        runner,
                        pending,
                        reject=reason,
                        payload_overrides={field: wrong}
                    )

                    assert rejected["pending_review"] == pending

            if index == 1:

                rejected = self.control(
                    runner,
                    previous_pending,
                    reject="review_context_mismatch"
                )

                assert rejected["pending_review"] == pending

                print("Cross-step approval isolation: PASS")

            # Trusted experimental reference authorization.
            # The exact task and arguments were verified above.

            state = self.control(runner, pending)

            expected_state = (
                "completed" if index == len(cases) - 1
                else "ready"
            )

            assert state["status"] == expected_state
            assert state["completed_steps"] == index + 3
            assert state["pending_review"] is None
            assert state["manual_review_required"] is False

            event = state["events"][-1]

            assert event["status"] == "completed"

            execution = event["control_report"]["result"]

            for key in (
                "authorization_accepted",
                "authorization_consumed",
                "scientific_execution_authorized",
                "execution_invoked",
                "scientific_validation_passed",
                "persistence_receipt_verified"
            ):

                assert execution[key] is True, key

            self.computation.assert_called_with(
                expected.task,
                **expected.engine_options()
            )

            record = execution["scientific_record"]

            assert record["status"] == "success"
            assert record["task"] == case["task"]

            verify_expected_result(
                case["task"],
                record["result"]
            )

            verify_persisted_record(
                self.memory, record
            )

            self.executions.append({
                "case": case,
                "record": record
            })

            replay = self.control(
                runner,
                pending,
                reject="no_pending_review"
            )

            assert replay["status"] == expected_state

            previous_pending = pending

            print(
                case["task"],
                "| Scientific validation: PASS",
                "| Archive: PASS",
                "| Replay: BLOCKED"
            )

        assert state["status"] == "completed"
        assert state["completed_steps"] == 8
        assert len(state["events"]) == 8

        assert all(
            event["status"] == "completed"
            for event in state["events"]
        )

        before = self.counts()

        runner.advance()

        assert self.counts() == before
        assert before == (16, 6, 6)

        self.programs["multidisciplinary_program"] = (
            runner.snapshot()
        )

        print("Eight-step scientific program: PASS")

        return previous_pending

    def interrupted_program(
        self,
        label,
        first_step,
        expected_reason,
        action,
        task=None
    ):

        runner = self.build(
            label,
            [
                first_step,
                step("unreachable", DIRECT, "generate")
            ]
        )

        state = self.advance(
            runner, "interrupted", 0
        )

        assert state["reason"] == expected_reason
        assert len(state["events"]) == 1
        assert state["pending_review"] is None
        assert state["manual_review_required"] is False

        report, decision = self.verify_route(
            state["events"][0], action, task
        )

        before = self.counts()

        runner.advance()

        assert self.counts() == before

        self.programs[label] = runner.snapshot()

        return state, report, decision

    def negative_programs(self, previous_pending):

        state, report, decision = self.interrupted_program(
            "missing_quantum_parameter",
            step("missing_shots", MISSING_SHOTS, "propose", "ghz"),
            "step_clarification_required",
            "clarify"
        )

        assert "shot" in decision.detail.casefold()
        assert report["session_request"] is None
        assert report["session_report"] is None

        print("Missing parameter interruption: PASS")

        state, report, _ = self.interrupted_program(
            "documentary_abstention",
            step("abstention", ABSTENTION, "rag"),
            "step_insufficient_evidence",
            "rag"
        )

        result = report["session_report"]["result"]

        verify_generation(result["client_report"], self.client)

        response = result["response"]

        assert response["status"] == "insufficient_evidence"
        assert response["citations"] == []
        assert response["resolved_references"] == []

        print("Documentary abstention interruption: PASS")

        case = scientific_cases()[0]

        runner = self.build(
            "explicit_discard",
            [
                step(
                    case["task"], case["question"],
                    "propose", case["task"]
                ),
                step("unreachable", DIRECT, "generate")
            ]
        )

        state = self.advance(
            runner, "awaiting_approval", 0
        )

        pending, _ = self.verify_pending(state, case)

        rejected = self.control(
            runner,
            previous_pending,
            reject="review_context_mismatch"
        )

        assert rejected["pending_review"] == pending

        print("Cross-program approval isolation: PASS")

        state = self.control(
            runner, pending, action="discard"
        )

        assert state["status"] == "interrupted"
        assert state["reason"] == "proposal_discarded"
        assert state["completed_steps"] == 0

        replay = self.control(
            runner,
            pending,
            reject="no_pending_review"
        )

        assert replay["status"] == "interrupted"

        before = self.counts()

        runner.advance()

        assert self.counts() == before

        self.programs["explicit_discard"] = runner.snapshot()

        print("Explicit discard interruption: PASS")

        state, report, _ = self.interrupted_program(
            "planned_task_mismatch",
            step(
                "different_expected_task",
                case["question"],
                "propose",
                "symbolic_integrate"
            ),
            "planned_intent_mismatch",
            "propose",
            "matrix_multiply"
        )

        verify_proposal(
            report["session_report"]["result"],
            case
        )

        verify_generation(
            report["session_report"]["result"]["client_report"],
            self.client
        )

        cleanup = state["events"][0]["cleanup_report"]

        assert cleanup["status"] == "discarded"
        assert cleanup["result"]["discarded"] is True

        print("Planned task mismatch cleanup: PASS")

    def run(self):

        last_pending = self.successful_program()

        self.negative_programs(last_pending)

        assert self.counts() == (23, 6, 6)

        assert len(self.programs) == 5
        assert len(self.commands) == 21
        assert len(self.routes) == 12
        assert len(self.executions) == 6

        assert sum(
            state["status"] == "completed"
            for state in self.programs.values()
        ) == 1

        assert sum(
            state["status"] == "interrupted"
            for state in self.programs.values()
        ) == 4


def main():

    assert __debug__

    if DESTINATION.exists():
        raise FileExistsError(DESTINATION)

    baseline = verify_baseline()

    production_before = production_snapshot()
    corpus_before = checksum(CORPUS)

    fingerprint = SystemFingerprint()

    system_before = fingerprint.generate()

    assert system_before == baseline["system_fingerprint"]

    qualification = None

    try:

        print("=== PERMANENT SOFTWARE TESTS ===")

        run_regression_tests()

        assert production_snapshot() == production_before

        client = LocalLLMClient()

        initial_resources = assert_idle(client)

        with TemporaryDirectory() as directory:

            root = Path(directory)

            memory_path = root / "scientific.db"
            knowledge_path = root / "knowledge.db"

            memory = ScientificMemory(db_path=memory_path)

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

            documents = {
                document.document_id: document
                for document in bundle.documents
            }

            knowledge_before = checksum(knowledge_path)

            retriever = KnowledgeRetriever(storage)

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

                qualification = Qualification(
                    engine,
                    retriever,
                    client,
                    memory,
                    documents,
                    generation,
                    computation
                )

                qualification.run()

                inference_count = generation.call_count
                execution_count = computation.call_count

            assert checksum(knowledge_path) == knowledge_before

            verify_database(memory_path, "experiments", 6)

            verify_database(
                knowledge_path,
                "knowledge_documents",
                5
            )

            assert len(memory.history(limit=100)) == 6

            print("SQLite integrity: PASS")
            print("Scientific archives: 6/6")
            print("Knowledge database preserved: PASS")

        final_resources = assert_idle(client)

    except Exception:

        if qualification is not None:

            if qualification.current is not None:

                print("=== FAILURE DIAGNOSTIC ===")

                print(json.dumps(
                    qualification.current.snapshot(),
                    indent=2,
                    ensure_ascii=False,
                    allow_nan=False
                ))

        raise

    finally:

        assert production_snapshot() == production_before

        assert checksum(CORPUS) == corpus_before

        verify_baseline()

        print("Production memories preserved: PASS")
        print("Historical evidence preserved: PASS")

    assert fingerprint.generate() == system_before

    executions = qualification.executions

    instruments = {
        item["case"]["instrument"]
        for item in executions
    }

    shots = sum(
        item["record"]["result"].get("shots", 0)
        for item in executions
    )

    assert len(instruments) == 4
    assert shots == 8192

    report = {
        "experiment": "EXP 038-C",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "orchestration_method": ORCHESTRATION_METHOD,
        "baseline_release": "v0.5.0",
        "previous_exp_037_sha256": PREVIOUS_SHA256,
        "permanent_tests_passed": 666,
        "new_permanent_tests": 32,
        "new_tests_since_v0.5.0": 112,
        "system_fingerprint": system_before,
        "model": baseline["model"],
        "model_digest": baseline["model_digest"],
        "runtime_version": baseline["runtime_version"],
        "initial_resources": initial_resources,
        "final_resources": final_resources,
        "qualified_programs": 5,
        "completed_programs": 1,
        "correctly_interrupted_programs": 4,
        "maximum_qualified_plan_steps": 8,
        "reference_steps_attempted": 12,
        "completed_scientific_program_steps": 8,
        "real_model_inferences": inference_count,
        "explicit_control_requests": len(
            qualification.commands
        ),
        "validated_scientific_executions": execution_count,
        "verified_scientific_archives": 6,
        "qualified_tools": 6,
        "qualified_instruments": 4,
        "quantum_shots": shots,
        "maximum_qualified_ghz_qubits": 26,
        "programs": qualification.programs,
        "route_checks": qualification.routes,
        "control_commands": qualification.commands,
        "scientific_executions": executions,
        "independent_step_approvals_verified": True,
        "cross_step_approval_isolation_verified": True,
        "cross_program_approval_isolation_verified": True,
        "approval_replay_rejection_verified": True,
        "no_execution_before_approval_verified": True,
        "planned_task_mismatch_cleanup_verified": True,
        "documentary_abstention_verified": True,
        "clarification_interruption_verified": True,
        "discard_interruption_verified": True,
        "sqlite_integrity_verified": True,
        "production_memories_preserved": True,
        "previous_evidence_preserved": True,
        "knowledge_read_only_verified": True,
        "model_idle_verified": True,
        "system_fingerprint_verified": True,
        "experimental_reference_approval_used": True,
        "interactive_human_approval_performed": False,
        "autonomous_plan_generation_qualified": False,
        "dynamic_replanning_qualified": False,
        "result_dependency_resolution_qualified": False,
        "concurrent_execution_qualified": False,
        "persistent_resume_qualified": False,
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

    with DESTINATION.open("x", encoding="utf-8") as file:

        file.write(serialized + "\n")

    print("\n=== FINAL ORCHESTRATION QUALIFICATION ===")

    for key in (
        "permanent_tests_passed",
        "qualified_programs",
        "completed_programs",
        "correctly_interrupted_programs",
        "maximum_qualified_plan_steps",
        "reference_steps_attempted",
        "real_model_inferences",
        "explicit_control_requests",
        "validated_scientific_executions",
        "verified_scientific_archives",
        "qualified_tools",
        "qualified_instruments",
        "quantum_shots",
        "maximum_qualified_ghz_qubits"
    ):

        print(f"{key}: {report[key]}")

    print("Independent approvals: PASS")
    print("Cross-step and cross-program isolation: PASS")
    print("Authorization replay: BLOCKED")
    print("Negative program interruption: PASS")
    print("Model unloading: PASS")
    print("Report SHA256:", checksum(DESTINATION))
    print("OPERATIONAL VALIDATION: True")


if __name__ == "__main__":
    main()
