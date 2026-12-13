import unittest

from unittest.mock import patch
from core.engine import ScientificEngine
from infrastructure.system_fingerprint import SystemFingerprint


class TestScientificIntegration(unittest.TestCase):

    def setUp(self):

        self.resources = self.enterContext(
            patch("core.engine.ResourceManager")
        ).return_value

        self.memory = self.enterContext(
            patch("core.engine.ScientificMemory")
        ).return_value

        self.advisor = self.enterContext(
            patch("core.engine.MemoryAdvisor")
        ).return_value

        self.quantum = self.enterContext(
            patch("core.engine.QuantumEngine")
        )

        self.validator = self.enterContext(
            patch("core.engine.ScientificValidator")
        ).return_value

        self.quantum.available_devices.return_value = (
            "CPU", "GPU"
        )

        self.resources.assess_feasibility.return_value = {
            "estimate": {"qubits": 20},
            "cpu": {"memory_feasible": True},
            "gpu": [{"memory_feasible": True}]
        }

        self.quantum.return_value.ghz_state.return_value = {
            "fixture": True
        }

        self.validator.validate_ghz.return_value = {
            "passed": True
        }

        self.memory.save.return_value = 123

        self.advisor.advise.return_value = self.advice()

        self.snapshot = {
            "resource_gpu": {
                "available": True,
                "devices": []
            },
            "fingerprint_gpu": [{
                "name": "Test GPU",
                "memory_mib": 8192,
                "driver": "Test driver"
            }]
        }

        self.resources.capture_gpu_snapshot.return_value = (
            self.snapshot
        )

        configuration = {
            "gpu": self.snapshot["fingerprint_gpu"]
        }

        self.fingerprint = self.enterContext(
            patch(
                "core.engine.SystemFingerprint.generate",
                return_value={
                    "configuration": configuration,
                    "sha256": SystemFingerprint.digest(
                        configuration
                    )
                }
            )
        )

        self.retriever_factory = self.enterContext(
            patch("core.engine.KnowledgeRetriever")
        )

        self.retriever = (
            self.retriever_factory.return_value
        )

        self.engine = ScientificEngine()

    def advice(self, device="CPU"):

        return {
            "task": "ghz",
            "qubits": 20,
            "shots": 4096,
            "precision": "double",
            "source": "performance_memory",
            "status": "recommended",
            "recommended_device": device,
            "evaluation": {
                "admissible": True
            },
            "evidence_validation": {
                "passed": True
            }
        }

    def execute(self, device="AUTO"):

        return self.engine.execute(
            task="ghz",
            device=device,
            qubits=20,
            shots=4096,
            precision="double"
        )

    def test_default_policy_abstention(self):

        advice = self.advice()
        advice["status"] = "abstained"

        self.advisor.advise.return_value = advice

        result = self.execute()

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["selected_device"], "GPU")

        self.assertFalse(
            result["decision"]["memory_used"]
        )

    def test_verified_memory_override(self):

        result = self.execute()

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["selected_device"], "CPU")

        self.assertTrue(
            result["decision"]["memory_used"]
        )

        self.assertEqual(
            result["decision"]["policy"],
            "performance_memory_v1"
        )

        self.advisor.advise.assert_called_once_with(
            task="ghz",
            qubits=20,
            shots=4096,
            precision="double"
        )

        self.quantum.assert_called_once_with(
            device="CPU",
            precision="double"
        )

        self.quantum.return_value.ghz_state.assert_called_once_with(
            qubits=20,
            shots=4096
        )

        self.validator.validate_ghz.assert_called_once_with(
            {"fixture": True}
        )

        self.memory.save.assert_called_once()

        self.assertEqual(result["memory_id"], 123)

    def test_configuration_mismatch(self):

        cases = (
            ("task", "bell_state"),
            ("qubits", 10),
            ("shots", 1024),
            ("precision", "single")
        )

        for key, value in cases:

            with self.subTest(field=key):

                advice = self.advice()
                advice[key] = value

                self.advisor.advise.return_value = advice

                result = self.execute()

                self.assertEqual(
                    result["status"], "success"
                )

                self.assertEqual(
                    result["selected_device"], "GPU"
                )

                self.assertFalse(
                    result["decision"]["memory_used"]
                )

    def test_advisor_failure_fallback(self):

        self.advisor.advise.side_effect = RuntimeError(
            "Memory unavailable"
        )

        result = self.execute()

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["selected_device"], "GPU")

        self.assertFalse(
            result["decision"]["memory_used"]
        )

    def test_malformed_advice_fallback(self):

        self.advisor.advise.return_value = None

        result = self.execute()

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["selected_device"], "GPU")

        self.assertFalse(
            result["decision"]["memory_used"]
        )

    def test_gpu_memory_safety(self):

        self.advisor.advise.return_value = self.advice("GPU")

        self.resources.assess_feasibility.return_value[
            "gpu"
        ][0]["memory_feasible"] = False

        result = self.execute()

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["selected_device"], "CPU")

        self.quantum.assert_called_once_with(
            device="CPU",
            precision="double"
        )

    def test_no_feasible_device(self):

        resources = self.resources.assess_feasibility.return_value

        resources["cpu"]["memory_feasible"] = False
        resources["gpu"][0]["memory_feasible"] = False

        result = self.execute()

        self.assertEqual(result["status"], "error")

        self.assertEqual(
            result["decision"]["status"], "rejected"
        )

        self.quantum.assert_not_called()
        self.validator.validate_ghz.assert_not_called()

    def test_explicit_device_bypasses_advice(self):

        result = self.execute(device="GPU")

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["selected_device"], "GPU")

        self.advisor.advise.assert_not_called()

        self.assertNotIn("decision", result)

        self.resources.capture_gpu_snapshot.assert_not_called()
        self.fingerprint.assert_not_called()

    def test_shared_gpu_snapshot(self):

        result = self.execute()

        self.assertEqual(result["status"], "success")

        self.resources.capture_gpu_snapshot.assert_called_once()

        self.resources.assess_feasibility.assert_called_once_with(
            qubits=20,
            precision="double",
            gpu_snapshot=self.snapshot["resource_gpu"]
        )

        self.fingerprint.assert_called_once_with(
            gpu_information=self.snapshot["fingerprint_gpu"]
        )

    def test_unverified_gpu_identity(self):

        self.snapshot["fingerprint_gpu"] = None

        result = self.execute()

        self.assertEqual(result["status"], "success")

        self.assertFalse(
            result["decision"]["memory_used"]
        )

        self.assertEqual(
            result["decision"]["memory_advice"]["status"],
            "abstained"
        )

        self.advisor.advise.assert_not_called()
        self.fingerprint.assert_not_called()

    def test_retriever_lazy_initialization(self):

        self.assertIsNone(
            self.engine.knowledge_retriever
        )

        self.retriever_factory.assert_not_called()

        result = self.execute(device="GPU")

        self.assertEqual(result["status"], "success")

        self.retriever_factory.assert_not_called()

    def test_retriever_reused_across_tasks(self):

        first = self.execute()
        second = self.execute()

        self.assertEqual(first["status"], "success")
        self.assertEqual(second["status"], "success")

        self.retriever_factory.assert_called_once_with()

        self.assertIs(
            self.engine.knowledge_retriever,
            self.retriever
        )

        self.assertEqual(
            self.advisor.advise.call_count, 2
        )

        self.assertEqual(
            self.fingerprint.call_count, 2
        )

        self.assertEqual(
            self.resources.capture_gpu_snapshot.call_count,
            2
        )

    def test_retriever_initialization_retry(self):

        self.retriever_factory.side_effect = [
            RuntimeError("Database unavailable"),
            self.retriever
        ]

        first = self.execute()

        self.assertEqual(first["status"], "success")
        self.assertEqual(first["selected_device"], "GPU")

        self.assertFalse(
            first["decision"]["memory_used"]
        )

        self.assertIsNone(
            self.engine.knowledge_retriever
        )

        second = self.execute()

        self.assertEqual(second["status"], "success")
        self.assertEqual(second["selected_device"], "CPU")

        self.assertTrue(
            second["decision"]["memory_used"]
        )

        self.assertEqual(
            self.retriever_factory.call_count, 2
        )

    def test_recommendation_not_cached(self):

        accepted = self.advice("CPU")

        abstained = self.advice("CPU")
        abstained["status"] = "abstained"
        abstained["recommended_device"] = None

        self.advisor.advise.side_effect = [
            accepted,
            abstained
        ]

        first = self.execute()
        second = self.execute()

        self.assertEqual(first["status"], "success")
        self.assertEqual(second["status"], "success")

        self.assertEqual(
            first["selected_device"], "CPU"
        )

        self.assertEqual(
            second["selected_device"], "GPU"
        )

        self.assertTrue(
            first["decision"]["memory_used"]
        )

        self.assertFalse(
            second["decision"]["memory_used"]
        )

        self.retriever_factory.assert_called_once_with()

    def test_no_stale_hardware_identity(self):

        first = self.execute()

        self.assertEqual(first["status"], "success")

        self.assertTrue(
            first["decision"]["memory_used"]
        )

        self.snapshot["fingerprint_gpu"] = None

        second = self.execute()

        self.assertEqual(second["status"], "success")

        self.assertFalse(
            second["decision"]["memory_used"]
        )

        self.assertEqual(
            second["selected_device"], "GPU"
        )

        self.fingerprint.assert_called_once()

        self.advisor.advise.assert_called_once()

        self.retriever_factory.assert_called_once_with()

    def test_scientific_validation_failure(self):

        self.validator.validate_ghz.return_value = {
            "passed": False
        }

        result = self.execute()

        self.assertEqual(
            result["status"], "validation_failed"
        )

        self.assertFalse(
            result["validation"]["passed"]
        )

        self.memory.save.assert_called_once()

    def test_memory_persistence_failure(self):

        self.memory.save.side_effect = RuntimeError(
            "Storage unavailable"
        )

        result = self.execute()

        self.assertEqual(result["status"], "success")

        self.assertEqual(
            result["memory_error"],
            "Storage unavailable"
        )

        self.assertNotIn("memory_id", result)


if __name__ == "__main__":
    unittest.main()
