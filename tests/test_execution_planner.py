import unittest

from unittest.mock import patch

from core.engine import ScientificEngine


class TestExecutionPlanner(unittest.TestCase):

    def setUp(self):

        with patch("core.engine.ScientificMemory") as memory:

            self.engine = ScientificEngine()
            self.memory = memory.return_value

        self.resources = {
            "estimate": {"qubits": 20},
            "cpu": {"memory_feasible": True},
            "gpu": [{"memory_feasible": True}]
        }

        self.enterContext(
            patch.object(
                self.engine.resource_manager,
                "assess_feasibility",
                return_value=self.resources
            )
        )

        self.enterContext(
            patch.object(
                self.engine.resource_manager,
                "capture_gpu_snapshot",
                return_value={
                    "resource_gpu": {
                        "available": True,
                        "devices": []
                    },
                    "fingerprint_gpu": None
                }
            )
        )

        self.available = self.enterContext(
            patch(
                "core.engine.QuantumEngine.available_devices",
                return_value=["CPU", "GPU"]
            )
        )

        self.quantum = self.enterContext(
            patch.object(
                self.engine,
                "get_quantum_engine"
            )
        )

    def plan(self, task="ghz", **kwargs):

        parameters = {
            "device": "CPU",
            "qubits": 20,
            "shots": 4096
        }

        parameters.update(kwargs)

        return self.engine.execute(
            task,
            plan_only=True,
            **parameters
        )

    def assert_no_execution(self, report):

        self.assertFalse(
            report["simulation_executed"]
        )

        self.assertNotIn("result", report)
        self.assertNotIn("memory_id", report)

        self.quantum.assert_not_called()
        self.memory.save.assert_not_called()

    def test_explicit_cpu_plan(self):

        report = self.plan(cpu_threads=1)

        self.assertEqual(report["status"], "planned")
        self.assertEqual(report["selected_device"], "CPU")

        self.assertEqual(
            report["plan"]["cpu_threads_limit"], 1
        )

        self.assertTrue(
            report["plan"]["requires_fresh_resource_check"]
        )

        self.assert_no_execution(report)

    def test_auto_device_selection(self):

        report = self.plan(device="AUTO")

        self.assertEqual(report["status"], "planned")
        self.assertEqual(report["selected_device"], "GPU")

        self.assertEqual(
            report["decision"]["policy"],
            "qubit_threshold_v1"
        )

        self.assert_no_execution(report)

    def test_insufficient_memory_rejected(self):

        self.resources["cpu"]["memory_feasible"] = False

        report = self.plan()

        self.assertEqual(report["status"], "error")
        self.assertIn("memory", report["message"])

        self.assert_no_execution(report)

    def test_insufficient_sampling_rejected(self):

        report = self.plan(
            task="superposition",
            qubits=12,
            shots=4096
        )

        self.assertEqual(report["status"], "error")

        preflight = report["validation_preflight"]

        self.assertEqual(
            preflight["minimum_shots_for_current_test"],
            20480
        )

        self.assertFalse(
            preflight["sampling_feasible"]
        )

        self.assert_no_execution(report)

    def test_sampling_boundary_accepted(self):

        report = self.plan(
            task="superposition",
            qubits=10,
            shots=5120
        )

        self.assertEqual(report["status"], "planned")

        self.assertTrue(
            report["validation_preflight"][
                "sampling_feasible"
            ]
        )

        self.assert_no_execution(report)

    def test_execution_limit_preserved(self):

        report = self.plan(qubits=21)

        self.assertEqual(report["status"], "error")
        self.assertIn("20 qubits", report["message"])

        self.assert_no_execution(report)

    def test_non_quantum_task_rejected(self):

        report = self.plan(task="resource_scan")

        self.assertEqual(report["status"], "error")

        self.assert_no_execution(report)

    def test_incompatible_threads_rejected(self):

        report = self.plan(
            device="GPU",
            cpu_threads=1
        )

        self.assertEqual(report["status"], "error")

        self.assertIn(
            "explicit CPU", report["message"]
        )

        self.assert_no_execution(report)


if __name__ == "__main__":
    unittest.main()
