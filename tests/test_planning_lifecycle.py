import unittest

from unittest.mock import patch

from core.engine import ScientificEngine


class TestPlanningLifecycle(unittest.TestCase):

    def setUp(self):

        with patch("core.engine.ScientificMemory") as memory:

            self.engine = ScientificEngine()
            self.memory = memory.return_value

        self.available = {
            "estimate": {"qubits": 20},
            "cpu": {
                "memory_feasible": True,
                "budget_bytes": 1024**3
            },
            "gpu": [{
                "memory_feasible": True,
                "budget_bytes": 1024**3
            }]
        }

    def test_resources_rechecked_before_execution(self):

        blocked = {
            "estimate": {"qubits": 20},
            "cpu": {
                "memory_feasible": False,
                "budget_bytes": 0
            },
            "gpu": []
        }

        with patch(
            "core.engine.QuantumEngine.available_devices",
            return_value=["CPU"]
        ), patch.object(
            self.engine.resource_manager,
            "assess_feasibility",
            side_effect=[self.available, blocked]
        ) as resources, patch.object(
            self.engine,
            "get_quantum_engine"
        ) as quantum:

            plan = self.engine.execute(
                "ghz",
                device="CPU",
                qubits=20,
                shots=4096,
                plan_only=True
            )

            self.assertEqual(plan["status"], "planned")
            self.memory.save.assert_not_called()

            result = self.engine.execute(
                "ghz",
                device="CPU",
                qubits=20,
                shots=4096
            )

            self.assertEqual(result["status"], "error")
            self.assertIn("memory", result["message"])
            self.assertEqual(resources.call_count, 2)

            quantum.assert_not_called()
            self.memory.save.assert_called_once()

    def test_auto_replans_after_gpu_loss(self):

        cpu_only = {
            "estimate": {"qubits": 20},
            "cpu": {
                "memory_feasible": True,
                "budget_bytes": 1024**3
            },
            "gpu": []
        }

        snapshot = {
            "resource_gpu": {
                "available": False,
                "devices": []
            },
            "fingerprint_gpu": None
        }

        with patch(
            "core.engine.QuantumEngine.available_devices",
            side_effect=[["CPU", "GPU"], ["CPU"]]
        ), patch.object(
            self.engine.resource_manager,
            "capture_gpu_snapshot",
            return_value=snapshot
        ), patch.object(
            self.engine.resource_manager,
            "assess_feasibility",
            side_effect=[self.available, cpu_only]
        ), patch.object(
            self.engine,
            "get_quantum_engine"
        ) as quantum, patch.object(
            self.engine.validator,
            "validate_ghz",
            return_value={"passed": True}
        ):

            plan = self.engine.execute(
                "ghz",
                device="AUTO",
                qubits=20,
                shots=4096,
                plan_only=True
            )

            self.assertEqual(plan["status"], "planned")
            self.assertEqual(plan["selected_device"], "GPU")

            quantum.assert_not_called()
            self.memory.save.assert_not_called()

            quantum.return_value.ghz_state.return_value = {
                "device": "CPU"
            }

            result = self.engine.execute(
                "ghz",
                device="AUTO",
                qubits=20,
                shots=4096
            )

            self.assertEqual(result["status"], "success")
            self.assertEqual(result["selected_device"], "CPU")

            quantum.assert_called_once_with(
                device="CPU",
                precision="double"
            )

            self.memory.save.assert_called_once()


if __name__ == "__main__":
    unittest.main()
