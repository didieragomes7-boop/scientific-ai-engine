import json
import unittest

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from core.engine import ScientificEngine

from core.llm_client import (
    LocalLLMClient,
    INFERENCE_LOCK
)

from core.tool_execution import (
    ControlledScientificTools,
    compile_tool_request,
    APPROVAL_TTL_SECONDS
)

from infrastructure.inference_policy import (
    InferenceResources,
    REFERENCE_GPU,
    REFERENCE_MODEL,
    REFERENCE_RUNTIME
)

from memory.scientific_memory import ScientificMemory


class TestControlledScientificTools(unittest.TestCase):

    def setUp(self):

        directory = self.enterContext(
            TemporaryDirectory()
        )

        memory = ScientificMemory(
            db_path=Path(directory) / "scientific.db"
        )

        with patch(
            "core.engine.ScientificMemory",
            return_value=memory
        ):
            self.engine = ScientificEngine()

        self.client = LocalLLMClient()

        self.controller = ControlledScientificTools(
            self.engine,
            self.client
        )

        self.selection = {
            "status": "proposed",
            "proposal": {
                "task": "bell_state",
                "arguments": {
                    "qubits": 2,
                    "shots": 4096,
                    "device": "GPU"
                }
            }
        }

        self.generation = self.enterContext(
            patch.object(
                self.client,
                "generate"
            )
        )

        self.generation.return_value = (
            self.client_report(self.selection)
        )

        self.compute = self.enterContext(
            patch.object(
                self.engine,
                "execute"
            )
        )

        self.compute.return_value = (
            self.scientific_record("bell_state")
        )

        self.resources = InferenceResources(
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
                return_value=self.resources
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

    def scientific_record(self, task):

        return {
            "task": task,
            "status": "success",
            "result": {"example": 1},
            "validation": {"passed": True},
            "memory_id": 1
        }

    def propose(self):

        report = self.controller.propose(
            "Simulate Bell with 2 qubits, "
            "4096 shots on GPU."
        )

        self.assertEqual(
            report["status"], "proposed"
        )

        return report

    def approve(self, report, approved=True):

        return self.controller.execute(
            report["proposal_id"],
            report["proposal_sha256"],
            approved=approved
        )

    def test_proposal_does_not_execute(self):

        report = self.propose()

        self.assertFalse(
            report["scientific_execution_authorized"]
        )

        self.assertFalse(report["execution_invoked"])

        self.assertEqual(
            report["approval_ttl_seconds"],
            APPROVAL_TTL_SECONDS
        )

        self.assertEqual(
            len(report["proposal_sha256"]), 64
        )

        self.compute.assert_not_called()

    def test_unsupported_request(self):

        self.generation.return_value = (
            self.client_report({
                "status": "unsupported",
                "reason": "Unsupported instrument."
            })
        )

        report = self.controller.propose(
            "Run an unsupported instrument."
        )

        self.assertEqual(
            report["status"], "unsupported"
        )

        self.assertIsNone(report["proposal_id"])

        self.compute.assert_not_called()

    def test_invalid_tool_selection(self):

        for output in (
            [],
            {},
            {"status": "proposed"},
            {
                **self.selection,
                "authorized": True
            },
            {
                "status": "proposed",
                "proposal": {
                    "task": "shell",
                    "arguments": {}
                }
            }
        ):

            with self.subTest(output=output):

                self.generation.return_value = (
                    self.client_report(output)
                )

                report = self.controller.propose(
                    "Scientific task."
                )

                self.assertEqual(
                    report["status"], "error"
                )

                self.assertIsNone(report["proposal_id"])

        self.compute.assert_not_called()

    def test_blocked_and_failed_inference(self):

        for status, reason in (
            ("blocked", "inference_blocked"),
            ("error", "inference_failed")
        ):

            self.generation.return_value = {
                "status": status
            }

            report = self.controller.propose(
                "Scientific task."
            )

            self.assertEqual(report["status"], status)
            self.assertEqual(report["reason"], reason)

        self.compute.assert_not_called()

    def test_missing_client_controls(self):

        for key, value in (
            ("generation_completed", False),
            ("model_idle_verified", False),
            ("reference_digest_rechecked", False),
            ("scientific_execution_authorized", True),
            ("handoff", {"status": "blocked"})
        ):

            client_report = self.client_report(
                self.selection
            )

            client_report[key] = value

            self.generation.return_value = client_report

            report = self.controller.propose(
                "Scientific task."
            )

            self.assertEqual(report["status"], "error")

        self.compute.assert_not_called()

    def test_invalid_question(self):

        for question in ("", None, 1, "a" * 1025):

            with self.assertRaises(ValueError):

                self.controller.propose(question)

        self.generation.assert_not_called()
        self.compute.assert_not_called()

    def test_request_contains_bounded_catalog(self):

        request = compile_tool_request(
            "Simulate a Bell state."
        )

        payload = json.loads(request.prompt)

        self.assertEqual(
            payload["catalog"]["tool_count"], 6
        )

        self.assertFalse(
            payload["catalog"]["execution_authorized"]
        )

        self.assertIn(
            "Do not execute tools",
            request.system
        )

        self.assertLessEqual(
            len(request.prompt.encode("utf-8")),
            4096
        )

    def test_all_tool_examples_present(self):

        request = compile_tool_request(
            "Multiply two matrices."
        )

        for task in (
            "matrix_multiply",
            "linear_regression",
            "symbolic_differentiate",
            "symbolic_integrate",
            "bell_state",
            "ghz"
        ):

            with self.subTest(task=task):

                self.assertIn(
                    '"task":"' + task + '"',
                    request.system
                )

        self.assertIn(
            '"a":[[2,3]],"b":[[4],[5]]',
            request.system
        )

        self.assertIn(
            "Copy numerical inputs exactly",
            request.system
        )

        self.assertLessEqual(
            len(request.system.encode("utf-8")),
            2048
        )

    def test_observed_false_abstention_blocks_execution(self):

        self.generation.return_value = (
            self.client_report({
                "status": "unsupported",
                "reason":
                    "Missing or unsupported scientific parameters."
            })
        )

        report = self.controller.propose(
            "Multiply matrix A = [[1,2],[3,4]] "
            "by matrix B = [[5,6],[7,8]]."
        )

        self.assertEqual(
            report["status"], "unsupported"
        )

        self.assertIsNone(report["proposal_id"])

        self.assertFalse(
            report["scientific_execution_authorized"]
        )

        self.assertFalse(report["execution_invoked"])

        rejected = self.controller.execute(
            "invalid",
            "0" * 64,
            approved=True
        )

        self.assertEqual(
            rejected["reason"],
            "no_pending_proposal"
        )

        self.compute.assert_not_called()


    def test_missing_parameter_example_in_prompt(self):

        request = compile_tool_request(
            "Simulate a quantum state."
        )

        self.assertIn(
            "Every required argument must be explicitly supplied.",
            request.system
        )

        self.assertIn(
            "Never infer a missing shot count.",
            request.system
        )

        example = (
            '{"status":"unsupported",'
            '"reason":"Missing required shot count."}'
        )

        self.assertIn(
            example,
            request.system
        )

        self.assertLessEqual(
            len(request.system.encode("utf-8")),
            2048
        )

    def test_observed_incomplete_ghz_proposal_rejected(self):

        self.generation.return_value = (
            self.client_report({
                "status": "proposed",
                "proposal": {
                    "task": "ghz",
                    "arguments": {
                        "qubits": 3,
                        "device": "GPU"
                    }
                }
            })
        )

        report = self.controller.propose(
            "Simulate a GHZ state with 3 qubits on GPU. "
            "No shot count is specified."
        )

        self.assertEqual(
            report["status"], "error"
        )

        self.assertEqual(
            report["reason"],
            "invalid_tool_selection"
        )

        self.assertIsNone(report["proposal_id"])
        self.assertIsNone(report["proposal_sha256"])
        self.assertIsNone(report["plan"])

        self.assertFalse(
            report["scientific_execution_authorized"]
        )

        self.assertFalse(
            report["execution_invoked"]
        )

        rejected = self.controller.execute(
            "invalid",
            "0" * 64,
            approved=True
        )

        self.assertEqual(
            rejected["reason"],
            "no_pending_proposal"
        )

        self.compute.assert_not_called()


    def test_symbolic_operation_disambiguation_prompt(self):

        request = compile_tool_request(
            "Differentiate a polynomial."
        )

        self.assertIn(
            "Derive/deriver/derivee/differentiate: symbolic_differentiate.",
            request.system
        )

        self.assertIn(
            "Integrate/integrer/primitive: symbolic_integrate.",
            request.system
        )

        self.assertLessEqual(
            len(request.system.encode("utf-8")),
            2048
        )

    def test_observed_symbolic_intent_mismatch(self):

        from core.tool_contract import compile_tool_proposal

        coefficients = [2, -3, 4, 1]

        expected = compile_tool_proposal({
            "task": "symbolic_differentiate",
            "arguments": {
                "coefficients": coefficients
            }
        })

        self.generation.return_value = (
            self.client_report({
                "status": "proposed",
                "proposal": {
                    "task": "symbolic_integrate",
                    "arguments": {
                        "coefficients": coefficients
                    }
                }
            })
        )

        report = self.controller.propose(
            "Derive exactement le polynome."
        )

        # Structurally valid does not mean intent-correct.

        self.assertEqual(
            report["status"], "proposed"
        )

        self.assertFalse(
            report["user_intent_verified"]
        )

        self.assertFalse(
            report["execution_invoked"]
        )

        self.assertNotEqual(
            report["proposal_sha256"],
            expected.fingerprint()
        )

        rejected = self.controller.execute(
            report["proposal_id"],
            expected.fingerprint(),
            approved=True
        )

        self.assertEqual(
            rejected["status"], "blocked"
        )

        self.assertEqual(
            rejected["reason"],
            "proposal_digest_mismatch"
        )

        self.assertTrue(
            self.controller.discard(
                report["proposal_id"]
            )
        )

        self.compute.assert_not_called()


    def test_pending_proposal_blocks_new_selection(self):

        self.propose()

        second = self.controller.propose(
            "Another scientific task."
        )

        self.assertEqual(
            second["reason"],
            "pending_proposal_exists"
        )

        self.generation.assert_called_once()
        self.compute.assert_not_called()

    def test_explicit_approval_required(self):

        proposal = self.propose()

        for approval in (False, None, 1, "yes"):

            report = self.approve(
                proposal,
                approved=approval
            )

            self.assertEqual(
                report["reason"],
                "explicit_approval_required"
            )

        self.compute.assert_not_called()

    def test_wrong_identity_or_digest(self):

        proposal = self.propose()

        wrong_id = self.controller.execute(
            "invalid",
            proposal["proposal_sha256"],
            approved=True
        )

        self.assertEqual(
            wrong_id["reason"],
            "proposal_identity_mismatch"
        )

        wrong_digest = self.controller.execute(
            proposal["proposal_id"],
            "0" * 64,
            approved=True
        )

        self.assertEqual(
            wrong_digest["reason"],
            "proposal_digest_mismatch"
        )

        self.compute.assert_not_called()

    def test_returned_plan_cannot_mutate_proposal(self):

        proposal = self.propose()

        proposal["plan"]["proposal"][
            "arguments"
        ]["qubits"] = 99

        report = self.approve(proposal)

        self.assertEqual(
            report["status"], "success"
        )

        self.compute.assert_called_once_with(
            "bell_state",
            device="GPU",
            qubits=2,
            shots=4096,
            precision="double"
        )

    def test_authorization_is_single_use(self):

        proposal = self.propose()

        first = self.approve(proposal)

        self.assertEqual(
            first["status"], "success"
        )

        self.assertTrue(
            first["authorization_consumed"]
        )

        second = self.approve(proposal)

        self.assertEqual(
            second["reason"],
            "no_pending_proposal"
        )

        self.compute.assert_called_once()

    def test_discard_proposal(self):

        proposal = self.propose()

        self.assertFalse(
            self.controller.discard("invalid")
        )

        self.assertTrue(
            self.controller.discard(
                proposal["proposal_id"]
            )
        )

        report = self.approve(proposal)

        self.assertEqual(
            report["reason"],
            "no_pending_proposal"
        )

        self.compute.assert_not_called()

    def test_expired_proposal(self):

        with patch(
            "core.tool_execution.monotonic",
            return_value=100.0
        ) as clock:

            proposal = self.propose()

            clock.return_value = (
                100.0 + APPROVAL_TTL_SECONDS
            )

            report = self.approve(proposal)

        self.assertEqual(
            report["reason"],
            "no_pending_proposal"
        )

        self.compute.assert_not_called()

    def test_inference_lock_blocks_execution(self):

        proposal = self.propose()

        self.assertTrue(
            INFERENCE_LOCK.acquire(blocking=False)
        )

        try:

            report = self.approve(proposal)

            self.assertEqual(
                report["reason"],
                "inference_busy"
            )

            self.assertTrue(
                report["authorization_consumed"]
            )

        finally:

            INFERENCE_LOCK.release()

        self.compute.assert_not_called()

    def test_resident_model_blocks_execution(self):

        proposal = self.propose()

        self.resource_probe.return_value = replace(
            self.resources,
            loaded_models=(REFERENCE_MODEL,)
        )

        report = self.approve(proposal)

        self.assertEqual(
            report["reason"],
            "scientific_handoff_blocked"
        )

        self.compute.assert_not_called()

    def test_resource_probe_failure(self):

        proposal = self.propose()

        self.resource_probe.side_effect = (
            RuntimeError("Probe failed")
        )

        report = self.approve(proposal)

        self.assertEqual(
            report["reason"],
            "resource_handoff_failed"
        )

        self.compute.assert_not_called()

    def test_insufficient_host_memory(self):

        proposal = self.propose()

        self.resource_probe.return_value = replace(
            self.resources,
            host_available_mib=1024
        )

        report = self.approve(proposal)

        self.assertEqual(
            report["reason"],
            "insufficient_host_ram"
        )

        self.compute.assert_not_called()

    def test_engine_error_record(self):

        proposal = self.propose()

        self.compute.return_value = {
            "status": "error",
            "task": "bell_state"
        }

        report = self.approve(proposal)

        self.assertEqual(
            report["reason"],
            "calculation_failed"
        )

        self.assertTrue(report["execution_invoked"])

    def test_failed_scientific_validation(self):

        proposal = self.propose()

        record = self.scientific_record("bell_state")

        record["validation"]["passed"] = False

        self.compute.return_value = record

        report = self.approve(proposal)

        self.assertEqual(
            report["status"], "error"
        )

        self.assertFalse(
            report["scientific_validation_passed"]
        )

    def test_persistence_failure(self):

        proposal = self.propose()

        record = self.scientific_record("bell_state")

        record.pop("memory_id")

        record["memory_error"] = "Storage failed"

        self.compute.return_value = record

        report = self.approve(proposal)

        self.assertEqual(
            report["reason"],
            "persistence_failed"
        )

        self.assertFalse(
            report["persistence_receipt_verified"]
        )

    def test_engine_exception_consumes_authorization(self):

        proposal = self.propose()

        self.compute.side_effect = (
            RuntimeError("Engine failed")
        )

        report = self.approve(proposal)

        self.assertEqual(
            report["reason"],
            "scientific_execution_failed"
        )

        second = self.approve(proposal)

        self.assertEqual(
            second["reason"],
            "no_pending_proposal"
        )

        self.compute.assert_called_once()

        self.assertFalse(
            INFERENCE_LOCK.locked()
        )

    def test_all_six_controlled_dispatches(self):

        cases = (
            (
                "bell_state",
                {"qubits": 2, "shots": 4096, "device": "GPU"}
            ),
            (
                "ghz",
                {"qubits": 26, "shots": 4096, "device": "GPU"}
            ),
            (
                "matrix_multiply",
                {"a": [[1, 2]], "b": [[3], [4]]}
            ),
            (
                "linear_regression",
                {"x": [0, 1, 2], "y": [1, 3, 5]}
            ),
            (
                "symbolic_differentiate",
                {"coefficients": [1, 2, 3]}
            ),
            (
                "symbolic_integrate",
                {"coefficients": [1, 2, 3]}
            )
        )

        for task, arguments in cases:

            with self.subTest(task=task):

                self.generation.return_value = (
                    self.client_report({
                        "status": "proposed",
                        "proposal": {
                            "task": task,
                            "arguments": arguments
                        }
                    })
                )

                self.compute.return_value = (
                    self.scientific_record(task)
                )

                proposal = self.controller.propose(
                    "Controlled test request."
                )

                self.assertEqual(
                    proposal["status"], "proposed"
                )

                report = self.approve(proposal)

                self.assertEqual(
                    report["status"], "success"
                )

                if task in ("bell_state", "ghz"):

                    expected = {
                        **arguments,
                        "precision": "double"
                    }

                else:

                    expected = {
                        "task_inputs": arguments
                    }

                self.compute.assert_called_with(
                    task,
                    **expected
                )

    def test_wrong_scientific_record_identity(self):

        proposal = self.propose()

        self.compute.return_value = (
            self.scientific_record("ghz")
        )

        report = self.approve(proposal)

        self.assertEqual(
            report["reason"],
            "invalid_engine_record"
        )


if __name__ == "__main__":
    unittest.main()
