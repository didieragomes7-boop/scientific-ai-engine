import unittest

from pathlib import Path

from tempfile import TemporaryDirectory

from unittest.mock import patch

from core.engine import ScientificEngine

from core.llm_client import LocalLLMClient

from core.llm_contract import compile_request

from core.scientific_session import (
    ScientificSession
)

from core.session_contract import (
    compile_session_request
)

from infrastructure.inference_policy import (
    InferenceResources,
    REFERENCE_GPU,
    REFERENCE_MODEL,
    REFERENCE_RUNTIME
)

from knowledge.storage import KnowledgeStorage

from knowledge.retrieval import KnowledgeRetriever

from knowledge.rag import compile_rag_request

from memory.scientific_memory import (
    ScientificMemory
)


class TestScientificSession(unittest.TestCase):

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

        self.retriever = KnowledgeRetriever(
            KnowledgeStorage(
                root / "knowledge.db"
            )
        )

        self.client = LocalLLMClient()

        self.session = ScientificSession(
            self.engine,
            self.retriever,
            self.client
        )

        self.generation = self.enterContext(
            patch.object(
                self.client, "generate"
            )
        )

        self.generation.return_value = (
            self.client_report({
                "status": "proposed",
                "proposal": {
                    "task": "bell_state",
                    "arguments": {
                        "qubits": 2,
                        "shots": 4096,
                        "device": "CPU"
                    }
                }
            })
        )

        self.compute = self.enterContext(
            patch.object(
                self.engine,
                "execute",
                return_value={
                    "task": "bell_state",
                    "status": "success",
                    "result": {"example": 1},
                    "validation": {
                        "passed": True
                    },
                    "memory_id": 1
                }
            )
        )

        resources = InferenceResources(
            gpu_name=REFERENCE_GPU,
            gpu_total_mib=8192,
            gpu_free_mib=7200,
            host_available_mib=7000,
            runtime_version=REFERENCE_RUNTIME,
            loaded_models=()
        )

        self.resource_probe = self.enterContext(
            patch(
                "core.tool_execution.collect_resources",
                return_value=resources
            )
        )

    def client_report(self, output):

        return {
            "status": "success",
            "model": REFERENCE_MODEL,
            "generation_attempted": True,
            "generation_completed": True,
            "model_idle_verified": True,
            "reference_digest_rechecked": True,
            "scientific_execution_authorized":
                False,
            "scientific_execution_performed":
                False,
            "error": None,
            "preflight": {
                "status": "eligible"
            },
            "handoff": {
                "status": "eligible"
            },
            "response": {
                "status": "structured",
                "model": REFERENCE_MODEL,
                "structure_validated": True,
                "scientific_correctness_validated":
                    False,
                "scientific_execution_authorized":
                    False,
                "tool_execution_performed":
                    False,
                "output": output
            }
        }

    def request(self, action, payload):

        return compile_session_request({
            "schema_version": 1,
            "action": action,
            "payload": payload
        })

    def dispatch(self, action, payload):

        request = self.request(
            action, payload
        )

        report = self.session.dispatch(
            request
        )

        self.assertEqual(
            report["action"], action
        )

        self.assertEqual(
            report["request_sha256"],
            request.fingerprint()
        )

        return report

    def propose(self):

        report = self.dispatch(
            "propose",
            {
                "question": (
                    "Simulate Bell with 2 qubits, "
                    "4096 shots on CPU."
                )
            }
        )

        self.assertEqual(
            report["status"], "proposed"
        )

        return report["result"]

    def approval(self, proposal):

        return {
            "proposal_id":
                proposal["proposal_id"],
            "approved_sha256":
                proposal["proposal_sha256"],
            "approved": True
        }

    def test_shared_client(self):

        self.assertIs(
            self.session._client,
            self.client
        )

        self.assertIs(
            self.session._rag.client,
            self.client
        )

        self.assertIs(
            self.session._tools.client,
            self.client
        )

        self.generation.assert_not_called()
        self.compute.assert_not_called()

    def test_generate_dispatch(self):

        raw = self.client_report({
            "answer": 45
        })

        self.generation.return_value = raw

        report = self.dispatch(
            "generate",
            {"prompt": "Calculate 17 + 28."}
        )

        self.assertEqual(
            report["status"], "success"
        )

        self.assertEqual(
            report["result"], raw
        )

        self.assertTrue(
            report["delegation_attempted"]
        )

        self.generation.assert_called_once_with(
            compile_request({
                "prompt": "Calculate 17 + 28."
            })
        )

        self.compute.assert_not_called()

    def test_rag_without_documents(self):

        report = self.dispatch(
            "rag",
            {
                "question": "Explain Bell states.",
                "search_text": "quantum"
            }
        )

        self.assertEqual(
            report["status"], "blocked"
        )

        self.assertEqual(
            report["reason"],
            "no_matching_documents"
        )

        self.generation.assert_not_called()
        self.compute.assert_not_called()

    def test_rag_dispatch_preserves_report(self):

        payload = {
            "question": "Explain Bell states.",
            "search_text": "quantum"
        }

        raw = {
            "status": "answered",
            "response": {
                "answer": "Bell states",
                "citations": ["S1"]
            }
        }

        with patch.object(
            self.session._rag,
            "answer",
            return_value=raw
        ) as answer:

            report = self.dispatch(
                "rag", payload
            )

            answer.assert_called_once_with(
                compile_rag_request(payload)
            )

        self.assertEqual(
            report["status"], "answered"
        )

        self.assertEqual(
            report["result"], raw
        )

        self.compute.assert_not_called()

    def test_proposal_pending_boundary(self):

        proposal = self.propose()

        self.assertFalse(
            proposal["execution_invoked"]
        )

        second = self.dispatch(
            "propose",
            {"question": "Another calculation."}
        )

        self.assertEqual(
            second["status"], "blocked"
        )

        self.assertEqual(
            second["reason"],
            "pending_proposal_exists"
        )

        self.generation.assert_called_once()
        self.compute.assert_not_called()

    def test_authorized_execution_and_replay(self):

        proposal = self.propose()

        payload = self.approval(proposal)

        report = self.dispatch(
            "execute", payload
        )

        self.assertEqual(
            report["status"], "success"
        )

        result = report["result"]

        self.assertTrue(
            result["authorization_consumed"]
        )

        self.assertTrue(
            result["execution_invoked"]
        )

        self.compute.assert_called_once_with(
            "bell_state",
            qubits=2,
            shots=4096,
            device="CPU",
            precision="double"
        )

        replay = self.dispatch(
            "execute", payload
        )

        self.assertEqual(
            replay["status"], "blocked"
        )

        self.assertEqual(
            replay["reason"],
            "no_pending_proposal"
        )

        self.assertEqual(
            self.compute.call_count, 1
        )

        self.generation.assert_called_once()

    def test_wrong_digest(self):

        proposal = self.propose()

        payload = self.approval(proposal)

        payload["approved_sha256"] = "0" * 64

        report = self.dispatch(
            "execute", payload
        )

        self.assertEqual(
            report["status"], "blocked"
        )

        self.assertEqual(
            report["reason"],
            "proposal_digest_mismatch"
        )

        self.compute.assert_not_called()

    def test_execution_without_proposal(self):

        report = self.dispatch(
            "execute",
            {
                "proposal_id": "a" * 32,
                "approved_sha256": "b" * 64,
                "approved": True
            }
        )

        self.assertEqual(
            report["status"], "blocked"
        )

        self.assertEqual(
            report["reason"],
            "no_pending_proposal"
        )

        self.generation.assert_not_called()
        self.compute.assert_not_called()

    def test_discard(self):

        proposal = self.propose()

        payload = {
            "proposal_id":
                proposal["proposal_id"]
        }

        wrong = self.dispatch(
            "discard",
            {"proposal_id": "0" * 32}
        )

        self.assertEqual(
            wrong["status"], "blocked"
        )

        discarded = self.dispatch(
            "discard", payload
        )

        self.assertEqual(
            discarded["status"], "discarded"
        )

        self.assertTrue(
            discarded["result"]["discarded"]
        )

        repeated = self.dispatch(
            "discard", payload
        )

        self.assertEqual(
            repeated["status"], "blocked"
        )

        execute = self.dispatch(
            "execute",
            self.approval(proposal)
        )

        self.assertEqual(
            execute["reason"],
            "no_pending_proposal"
        )

        self.compute.assert_not_called()

    def test_separate_session_proposals(self):

        proposal = self.propose()

        other = ScientificSession(
            self.engine,
            self.retriever,
            self.client
        )

        request = self.request(
            "execute",
            self.approval(proposal)
        )

        report = other.dispatch(request)

        self.assertEqual(
            report["status"], "blocked"
        )

        self.assertEqual(
            report["reason"],
            "no_pending_proposal"
        )

        self.compute.assert_not_called()

        original = self.session.dispatch(
            request
        )

        self.assertEqual(
            original["status"], "success"
        )

        self.compute.assert_called_once()

    def test_invalid_request_not_delegated(self):

        with self.assertRaises(TypeError):

            self.session.dispatch({
                "action": "execute"
            })

        with self.assertRaises(ValueError):

            self.request(
                "execute",
                {
                    "proposal_id": "a" * 32,
                    "approved_sha256": "b" * 64,
                    "approved": False
                }
            )

        self.generation.assert_not_called()
        self.compute.assert_not_called()

    def test_session_busy(self):

        self.assertTrue(
            self.session._lock.acquire(
                blocking=False
            )
        )

        try:

            report = self.dispatch(
                "generate",
                {"prompt": "Test"}
            )

            self.assertEqual(
                report["status"], "blocked"
            )

            self.assertEqual(
                report["reason"],
                "session_busy"
            )

            self.assertFalse(
                report["delegation_attempted"]
            )

            self.assertIsNone(
                report["result"]
            )

        finally:

            self.session._lock.release()

        self.generation.assert_not_called()
        self.compute.assert_not_called()

    def test_exception_releases_session_lock(self):

        self.generation.side_effect = (
            RuntimeError("Simulated failure")
        )

        with self.assertRaises(RuntimeError):

            self.dispatch(
                "generate",
                {"prompt": "Test"}
            )

        self.assertFalse(
            self.session._lock.locked()
        )

        self.generation.side_effect = None

        self.generation.return_value = {
            "status": "success"
        }

        report = self.dispatch(
            "generate",
            {"prompt": "Second request"}
        )

        self.assertEqual(
            report["status"], "success"
        )

        self.compute.assert_not_called()

    def test_child_error_preserved(self):

        self.generation.return_value = {
            "status": "error",
            "error": {
                "stage": "generation",
                "type": "TimeoutError"
            }
        }

        report = self.dispatch(
            "generate",
            {"prompt": "Test"}
        )

        self.assertEqual(
            report["status"], "error"
        )

        self.assertEqual(
            report["result"]["error"],
            {
                "stage": "generation",
                "type": "TimeoutError"
            }
        )

        self.compute.assert_not_called()

    def test_invalid_child_report_rejected(self):

        for raw in (
            None,
            [],
            {},
            {"status": "unknown"},
            {"status": []},
            {"status": "proposed"}
        ):

            with self.subTest(raw=raw):

                self.generation.return_value = raw

                with self.assertRaises(
                    RuntimeError
                ):

                    self.dispatch(
                        "generate",
                        {"prompt": "Test"}
                    )

                self.assertFalse(
                    self.session._lock.locked()
                )

        self.compute.assert_not_called()


if __name__ == "__main__":

    unittest.main()
