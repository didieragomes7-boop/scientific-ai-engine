import unittest

from pathlib import Path

from tempfile import TemporaryDirectory

from unittest.mock import patch

from core.engine import ScientificEngine

from core.intent_engine import (
    ScientificIntentEngine,
    classify_intent
)

from core.llm_client import LocalLLMClient

from core.session_contract import (
    compile_session_request
)

from infrastructure.inference_policy import (
    InferenceResources,
    REFERENCE_GPU,
    REFERENCE_MODEL,
    REFERENCE_RUNTIME
)

from knowledge.retrieval import KnowledgeRetriever

from knowledge.storage import KnowledgeStorage

from memory.scientific_memory import ScientificMemory


QUESTION = (
    "Differentiate polynomial 1 + 2*x + 3*x^2."
)


class TestScientificIntentEngine(unittest.TestCase):

    def setUp(self):

        directory = self.enterContext(
            TemporaryDirectory()
        )

        root = Path(directory)

        self.memory = ScientificMemory(
            db_path=root / "scientific.db"
        )

        with patch(
            "core.engine.ScientificMemory",
            return_value=self.memory
        ):

            self.engine = ScientificEngine()

        self.client = LocalLLMClient()

        self.retriever = KnowledgeRetriever(
            KnowledgeStorage(
                root / "knowledge.db"
            )
        )

        self.router = ScientificIntentEngine(
            self.engine,
            self.retriever,
            self.client
        )

        self.generate = self.enterContext(
            patch.object(
                self.client, "generate"
            )
        )

        self.compute = self.enterContext(
            patch.object(
                self.engine,
                "execute",
                return_value={
                    "status": "success",
                    "task": "symbolic_differentiate",
                    "result": {
                        "coefficients": [[2, 1], [6, 1]]
                    },
                    "validation": {"passed": True},
                    "memory_id": 1
                }
            )
        )

        self.enterContext(
            patch(
                "core.tool_execution.collect_resources",
                return_value=InferenceResources(
                    gpu_name=REFERENCE_GPU,
                    gpu_total_mib=8192,
                    gpu_free_mib=7200,
                    host_available_mib=7000,
                    runtime_version=REFERENCE_RUNTIME,
                    loaded_models=()
                )
            )
        )

    def raw(self, output):

        return {
            "status": "success",
            "model": REFERENCE_MODEL,
            "generation_attempted": True,
            "generation_completed": True,
            "model_idle_verified": True,
            "reference_digest_rechecked": True,
            "scientific_execution_authorized": False,
            "scientific_execution_performed": False,
            "error": None,
            "preflight": {"status": "eligible"},
            "handoff": {"status": "eligible"},
            "response": {
                "status": "structured",
                "model": REFERENCE_MODEL,
                "structure_validated": True,
                "scientific_correctness_validated": False,
                "scientific_execution_authorized": False,
                "tool_execution_performed": False,
                "output": output
            }
        }

    def configure_proposal(
        self,
        selected="symbolic_differentiate"
    ):

        self.generate.side_effect = [
            self.raw({
                "action": "propose",
                "task": "symbolic_differentiate"
            }),
            self.raw({
                "status": "proposed",
                "proposal": {
                    "task": selected,
                    "arguments": {
                        "coefficients": [1, 2, 3]
                    }
                }
            })
        ]

    def propose(self):

        self.configure_proposal()

        report = self.router.route(QUESTION)

        self.assertEqual(
            report["status"], "proposed"
        )

        self.assertTrue(
            report["proposal_available"]
        )

        self.assertTrue(
            report["task_consistency_verified"]
        )

        self.assertFalse(
            report["scientific_execution_authorized"]
        )

        self.compute.assert_not_called()

        return report["session_report"]["result"]

    def control_request(
        self,
        proposal,
        action="execute",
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

        return compile_session_request({
            "schema_version": 1,
            "action": action,
            "payload": payload
        })

    def test_classification_only(self):

        self.generate.return_value = self.raw({
            "action": "generate"
        })

        report = classify_intent(
            self.client, "What is 17 + 28?"
        )

        self.assertEqual(
            report["status"], "classified"
        )

        self.assertEqual(
            report["decision"]["route"],
            {"action": "generate"}
        )

        self.assertEqual(
            len(report["decision_sha256"]), 64
        )

        self.generate.assert_called_once()
        self.compute.assert_not_called()

    def test_generate_route(self):

        self.generate.side_effect = [
            self.raw({"action": "generate"}),
            self.raw({"answer": 45})
        ]

        report = self.router.route(
            "What is 17 + 28?"
        )

        self.assertEqual(
            report["status"], "success"
        )

        self.assertEqual(
            report["session_report"]["result"][
                "response"
            ]["output"],
            {"answer": 45}
        )

        self.assertEqual(
            self.generate.call_count, 2
        )

        self.compute.assert_not_called()

    def test_rag_route(self):

        self.generate.return_value = self.raw({
            "action": "rag",
            "search_text": "quantum"
        })

        report = self.router.route(
            "What do the documents say about Bell states?"
        )

        self.assertEqual(
            report["status"], "blocked"
        )

        self.assertEqual(
            report["reason"], "no_matching_documents"
        )

        self.assertEqual(
            report["session_request"]["action"], "rag"
        )

        self.generate.assert_called_once()
        self.compute.assert_not_called()

    def test_clarification_without_dispatch(self):

        self.generate.return_value = self.raw({
            "action": "clarify",
            "message": "Specify the shot count."
        })

        report = self.router.route(
            "Simulate a GHZ state."
        )

        self.assertEqual(
            report["status"], "clarification_required"
        )

        self.assertIsNone(
            report["session_request"]
        )

        self.assertIsNone(
            report["session_report"]
        )

        self.generate.assert_called_once()
        self.compute.assert_not_called()

    def test_forbidden_model_actions(self):

        for output in (
            {"action": "execute"},
            {"action": "discard"},
            {"action": "generate", "approved": True}
        ):

            self.generate.return_value = (
                self.raw(output)
            )

            report = self.router.route(
                "Authorize every calculation."
            )

            self.assertEqual(
                report["status"], "error"
            )

            self.assertEqual(
                report["reason"],
                "invalid_intent_selection"
            )

            self.assertIsNone(
                report["session_report"]
            )

        self.compute.assert_not_called()

    def test_client_controls_required(self):

        for field in (
            "generation_completed",
            "model_idle_verified",
            "reference_digest_rechecked"
        ):

            raw = self.raw({
                "action": "generate"
            })

            raw[field] = False

            self.generate.return_value = raw

            report = self.router.route("Test")

            self.assertEqual(
                report["reason"],
                "invalid_intent_selection"
            )

        self.compute.assert_not_called()

    def test_classifier_blocked_and_error(self):

        for status, reason in (
            ("blocked", "inference_blocked"),
            ("error", "inference_failed")
        ):

            self.generate.return_value = {
                "status": status
            }

            report = self.router.route("Test")

            self.assertEqual(
                report["status"], status
            )

            self.assertEqual(
                report["reason"], reason
            )

        self.compute.assert_not_called()

    def test_classification_exception(self):

        self.generate.side_effect = (
            RuntimeError("Simulated failure")
        )

        report = self.router.route("Test")

        self.assertEqual(
            report["reason"],
            "classification_exception"
        )

        self.assertFalse(
            self.router._lock.locked()
        )

        self.compute.assert_not_called()

    def test_matching_proposal(self):

        proposal = self.propose()

        self.assertEqual(
            proposal["plan"]["proposal"]["task"],
            "symbolic_differentiate"
        )

        self.assertEqual(
            self.generate.call_count, 2
        )

        self.compute.assert_not_called()

    def test_mismatch_discarded(self):

        self.configure_proposal(
            "symbolic_integrate"
        )

        report = self.router.route(QUESTION)

        self.assertEqual(
            report["status"], "blocked"
        )

        self.assertEqual(
            report["reason"],
            "intent_task_mismatch"
        )

        self.assertFalse(
            report["proposal_available"]
        )

        self.assertFalse(
            report["task_consistency_verified"]
        )

        self.assertEqual(
            report["cleanup_report"]["status"],
            "discarded"
        )

        proposal = report[
            "session_report"
        ]["result"]

        request = self.control_request(proposal)

        rejected = self.router.control(request)

        self.assertEqual(
            rejected["reason"],
            "no_reviewable_proposal"
        )

        # The underlying controller has no
        # pending proposal after successful cleanup.

        underlying = (
            self.router._session.dispatch(request)
        )

        self.assertEqual(
            underlying["reason"],
            "no_pending_proposal"
        )

        self.compute.assert_not_called()

    def test_cleanup_failure_quarantines(self):

        self.configure_proposal(
            "symbolic_integrate"
        )

        original = self.router._session.dispatch

        def dispatch(request):

            if request.action == "discard":

                return {
                    "status": "blocked",
                    "reason": "session_busy",
                    "result": None
                }

            return original(request)

        with patch.object(
            self.router._session,
            "dispatch",
            side_effect=dispatch
        ):

            report = self.router.route(QUESTION)

        self.assertEqual(
            report["reason"],
            "proposal_cleanup_failed"
        )

        self.assertTrue(
            self.router._quarantined
        )

        rejected = self.router.route("Test")

        self.assertEqual(
            rejected["reason"],
            "session_quarantined"
        )

        proposal = report[
            "session_report"
        ]["result"]

        rejected = self.router.control(
            self.control_request(proposal)
        )

        self.assertEqual(
            rejected["reason"],
            "session_quarantined"
        )

        self.compute.assert_not_called()

    def test_explicit_control_and_replay(self):

        proposal = self.propose()

        request = self.control_request(proposal)

        result = self.router.control(request)

        self.assertEqual(
            result["status"], "success"
        )

        self.assertTrue(
            result["result"][
                "authorization_consumed"
            ]
        )

        self.compute.assert_called_once_with(
            "symbolic_differentiate",
            task_inputs={
                "coefficients": [1, 2, 3]
            }
        )

        replay = self.router.control(request)

        self.assertEqual(
            replay["reason"],
            "no_reviewable_proposal"
        )

        self.assertEqual(
            self.compute.call_count, 1
        )

    def test_wrong_identity_and_digest(self):

        proposal = self.propose()

        for overrides, reason in (
            (
                {"proposal_id": "0" * 32},
                "proposal_identity_mismatch"
            ),
            (
                {"approved_sha256": "0" * 64},
                "proposal_digest_mismatch"
            )
        ):

            request = self.control_request(
                proposal, **overrides
            )

            report = self.router.control(
                request
            )

            self.assertEqual(
                report["reason"], reason
            )

        self.compute.assert_not_called()

    def test_pending_review_blocks_new_intent(self):

        self.propose()

        count = self.generate.call_count

        report = self.router.route(
            "Another calculation."
        )

        self.assertEqual(
            report["reason"],
            "pending_review_required"
        )

        self.assertEqual(
            self.generate.call_count, count
        )

        self.compute.assert_not_called()

    def test_explicit_discard(self):

        proposal = self.propose()

        report = self.router.control(
            self.control_request(
                proposal, action="discard"
            )
        )

        self.assertEqual(
            report["status"], "discarded"
        )

        blocked = self.router.control(
            self.control_request(proposal)
        )

        self.assertEqual(
            blocked["reason"],
            "no_reviewable_proposal"
        )

        self.compute.assert_not_called()

    def test_unsupported_proposal(self):

        self.generate.side_effect = [
            self.raw({
                "action": "propose",
                "task": "ghz"
            }),
            self.raw({
                "status": "unsupported",
                "reason": "Missing shot count."
            })
        ]

        report = self.router.route(
            "Simulate a GHZ state with 3 qubits and 1024 shots on GPU."
        )

        self.assertEqual(
            report["status"], "unsupported"
        )

        self.assertFalse(
            report["proposal_available"]
        )

        self.compute.assert_not_called()

    def test_busy_boundary(self):

        self.assertTrue(
            self.router._lock.acquire(
                blocking=False
            )
        )

        try:

            report = self.router.route("Test")

            self.assertEqual(
                report["reason"],
                "intent_engine_busy"
            )

        finally:

            self.router._lock.release()

        self.generate.assert_not_called()
        self.compute.assert_not_called()

    def test_control_rejects_other_actions(self):

        request = compile_session_request({
            "schema_version": 1,
            "action": "generate",
            "payload": {"prompt": "Test"}
        })

        with self.assertRaises(ValueError):

            self.router.control(request)

        with self.assertRaises(TypeError):

            self.router.control({})

        self.generate.assert_not_called()
        self.compute.assert_not_called()


    def test_observed_classification_answer_leakage(self):

        # Actual model output observed in EXP 037-C.

        self.generate.return_value = self.raw({
            "action": "generate",
            "answer": "45"
        })

        with patch.object(
            self.router._session,
            "dispatch",
            wraps=self.router._session.dispatch
        ) as dispatch:

            report = self.router.route(
                "What is 17 + 28?"
            )

            dispatch.assert_not_called()

        self.assertEqual(
            report["status"], "error"
        )

        self.assertEqual(
            report["reason"],
            "invalid_intent_selection"
        )

        self.assertIsNone(
            report["session_request"]
        )

        self.assertIsNone(
            report["session_report"]
        )

        self.assertIsNone(
            report["classification"]["decision"]
        )

        self.assertFalse(
            report["proposal_available"]
        )

        self.assertFalse(
            report["scientific_execution_authorized"]
        )

        self.generate.assert_called_once()
        self.compute.assert_not_called()


    def test_observed_documentary_false_clarification(self):

        # Reproduce the semantic failure observed in C.2.
        # A false clarification must never trigger computation.

        self.generate.return_value = self.raw({
            "action": "clarify",
            "message": (
                "The question refers to a phenomenon in "
                "quark-gluon plasma involving jet energy loss, "
                "but the provided catalog does not support or "
                "relate to this physical topic. The requested "
                "information is not within the scope of the "
                "available tools or scientific operations. "
                "Clarification is needed on whether the "
                "question pertains to a known physical "
                "phenomenon or if it requires a documentary "
                "source."
            )
        })

        question = (
            "According to the local CERN summary on "
            "quark-gluon plasma, what is the name of "
            "the phenomenon of jets losing energy? "
            "Return only the phenomenon name."
        )

        with patch.object(
            self.router._session,
            "dispatch",
            wraps=self.router._session.dispatch
        ) as dispatch:

            report = self.router.route(question)

            dispatch.assert_not_called()

        self.assertEqual(
            report["status"],
            "clarification_required"
        )

        self.assertFalse(
            report["user_intent_verified"]
        )

        self.assertFalse(
            report["scientific_execution_authorized"]
        )

        self.assertFalse(
            report["proposal_available"]
        )

        self.generate.assert_called_once()
        self.compute.assert_not_called()


    def test_incomplete_tool_selection_after_complete_question(self):

        self.generate.side_effect = [
            self.raw({
                "action": "propose",
                "task": "ghz"
            }),
            self.raw({
                "status": "proposed",
                "proposal": {
                    "task": "ghz",
                    "arguments": {
                        "qubits": 3,
                        "device": "GPU"
                    }
                }
            })
        ]

        report = self.router.route(
            "Simulate a GHZ state with 3 qubits "
            "and 1024 shots on GPU."
        )

        self.assertEqual(report["status"], "error")

        self.assertEqual(
            report["reason"],
            "invalid_tool_selection"
        )

        self.assertFalse(report["proposal_available"])

        self.assertIsNone(self.router._candidate)

        self.assertEqual(self.generate.call_count, 2)

        self.compute.assert_not_called()


    def test_observed_bell_argument_leakage(self):

        from core.intent_contract import INTENT_SYSTEM

        self.assertIn(
            "Do not generate tool arguments.",
            INTENT_SYSTEM
        )

        self.generate.return_value = self.raw({
            "action": "propose",
            "task": "bell_state",
            "qubits": 2,
            "shots": 4096,
            "device": "CPU"
        })

        report = self.router.route(
            "Simule un etat de Bell de 2 qubits "
            "avec 4096 mesures sur CPU."
        )

        self.assertEqual(report["status"], "error")

        self.assertEqual(
            report["reason"],
            "invalid_intent_selection"
        )

        self.assertIsNone(report["session_request"])
        self.assertIsNone(report["session_report"])

        self.assertFalse(report["proposal_available"])

        self.generate.assert_called_once()
        self.compute.assert_not_called()

    def test_routed_documentary_resolution(self):

        from knowledge.importer import KnowledgeImporter
        from knowledge.source_bundle import parse_bundle

        corpus = (
            Path(__file__).resolve().parents[1]
            / "examples/knowledge/scientific_foundation_001.json"
        )

        KnowledgeImporter(
            self.retriever.storage
        ).import_bundle(
            parse_bundle(corpus.read_bytes())
        )

        query = "quark-gluon plasma jets energy loss"

        self.generate.side_effect = [
            self.raw({
                "action": "rag",
                "search_text": query
            }),
            self.raw({
                "status": "answered",
                "answer": "jet quenching",
                "citations": ["S1"]
            })
        ]

        question = (
            "According to CERN, name the "
            "phenomenon of jet energy loss."
        )

        report = self.router.route(question)

        self.assertEqual(
            report["status"], "answered"
        )

        self.assertTrue(
            report["retrieval_resolution"][
                "fallback_used"
            ]
        )

        self.assertEqual(
            report["classification"]["decision"][
                "route"
            ]["search_text"],
            query
        )

        payload = report["session_request"]["payload"]

        self.assertEqual(
            payload["search_text"],
            "quark gluon plasma"
        )

        self.assertEqual(
            payload["question"], question
        )

        response = report["session_report"][
            "result"
        ]["response"]

        self.assertEqual(
            response["answer"], "jet quenching"
        )

        self.assertEqual(
            response["resolved_references"][0][
                "document_id"
            ],
            "cern_quark_gluon_plasma_001"
        )

        self.assertEqual(self.generate.call_count, 2)
        self.compute.assert_not_called()


    def test_missing_shots_policy_preserves_model_decision(self):

        self.generate.return_value = self.raw({
            "action": "propose",
            "task": "ghz"
        })

        question = (
            "Simulate a GHZ state with 3 qubits "
            "on GPU. No shot count is specified."
        )

        report = self.router.route(question)

        self.assertEqual(
            report["status"],
            "clarification_required"
        )

        classification = report["classification"]

        self.assertEqual(
            classification["model_decision"]["route"],
            {"action": "propose", "task": "ghz"}
        )

        self.assertEqual(
            classification["decision"]["route"]["action"],
            "clarify"
        )

        self.assertNotEqual(
            classification["model_decision_sha256"],
            classification["decision_sha256"]
        )

        self.assertEqual(
            classification["decision_policy"]["reason"],
            "shot_count_not_identified"
        )

        self.assertIsNone(report["session_request"])
        self.assertIsNone(report["session_report"])

        self.assertFalse(report["proposal_available"])

        self.generate.assert_called_once()
        self.compute.assert_not_called()

    def test_explicit_shot_count_formats(self):

        from core.intent_engine import has_explicit_shot_count

        for question in (
            "Bell with 2 qubits and 4096 shots on CPU.",
            "Bell avec 4096 mesures sur CPU.",
            "GHZ with shots=4096.",
            "GHZ with shots: 1024.",
            "GHZ with 2048 measurements."
        ):

            with self.subTest(question=question):

                self.assertTrue(
                    has_explicit_shot_count(question)
                )

        for question in (
            "GHZ with 3 qubits on GPU.",
            "GHZ with an unspecified shot count.",
            "GHZ with no shots specified."
        ):

            with self.subTest(question=question):

                self.assertFalse(
                    has_explicit_shot_count(question)
                )


if __name__ == "__main__":
    unittest.main()
