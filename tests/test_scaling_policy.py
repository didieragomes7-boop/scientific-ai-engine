import unittest

from unittest.mock import patch

from core.engine import ScientificEngine
from core.scaling_policy import ScalingPolicy
from core.workload_estimator import WorkloadEstimator
from modules.quantum.quantum_engine import QuantumEngine
from modules.quantum.circuit_factory import CircuitFactory


class TestScalingPolicy(unittest.TestCase):

    def resources(self, host, gpu):

        return {
            "estimate": {"qubits": 26},
            "cpu": {
                "memory_feasible": True,
                "budget_bytes": host
            },
            "gpu": [{
                "memory_feasible": True,
                "budget_bytes": gpu
            }]
        }

    def test_extended_configuration(self):

        for qubits in (22, 24, 26):

            with self.subTest(qubits=qubits):

                self.assertTrue(
                    ScalingPolicy.validate(
                        "ghz", qubits, 4096, "double"
                    )
                )

    def test_unsupported_configurations(self):

        cases = (
            ("ghz", 21, 4096, "double"),
            ("ghz", 23, 4096, "double"),
            ("ghz", 25, 4096, "double"),
            ("ghz", 27, 4096, "double"),
            ("superposition", 26, 4096, "double"),
            ("ghz", 26, 1024, "double"),
            ("ghz", 26, 4096, "single"),
            ("ghz", 26, 4096, "double", 6)
        )

        for parameters in cases:

            with self.subTest(parameters=parameters):

                with self.assertRaises(ValueError):

                    ScalingPolicy.validate(*parameters)

    def test_base_configuration_preserved(self):

        self.assertFalse(
            ScalingPolicy.validate(
                "ghz", 20, 1024, "single", 1
            )
        )

    def test_conservative_requirement(self):

        self.assertEqual(
            ScalingPolicy.required_bytes(26),
            3584 * 1024**2
        )

    def test_exact_budget_accepted(self):

        required = ScalingPolicy.required_bytes(26)

        _, assessment = ScalingPolicy.apply(
            self.resources(required, required),
            26
        )

        self.assertTrue(assessment["CPU"])
        self.assertTrue(assessment["GPU"])

    def test_gpu_requires_host_memory(self):

        required = ScalingPolicy.required_bytes(26)

        original = self.resources(
            required - 1, required
        )

        adjusted, assessment = ScalingPolicy.apply(
            original, 26
        )

        self.assertFalse(assessment["CPU"])
        self.assertFalse(assessment["GPU"])

        self.assertFalse(
            adjusted["gpu"][0]["memory_feasible"]
        )

        self.assertTrue(
            original["gpu"][0]["memory_feasible"]
        )

    def test_gpu_budget_rejected(self):

        required = ScalingPolicy.required_bytes(26)

        for invalid in (required - 1, None, True, -1):

            with self.subTest(budget=invalid):

                _, assessment = ScalingPolicy.apply(
                    self.resources(required, invalid),
                    26
                )

                self.assertTrue(assessment["CPU"])
                self.assertFalse(assessment["GPU"])

    def test_multiple_gpus_rejected(self):

        required = ScalingPolicy.required_bytes(26)

        resources = self.resources(
            required, required
        )

        resources["gpu"].append(
            dict(resources["gpu"][0])
        )

        adjusted, assessment = ScalingPolicy.apply(
            resources, 26
        )

        self.assertFalse(assessment["GPU"])

        self.assertTrue(
            all(
                gpu["memory_feasible"] is False
                for gpu in adjusted["gpu"]
            )
        )

    def test_existing_memory_refusal_preserved(self):

        required = ScalingPolicy.required_bytes(26)

        resources = self.resources(
            required, required
        )

        resources["cpu"]["memory_feasible"] = False

        _, assessment = ScalingPolicy.apply(
            resources, 26
        )

        self.assertFalse(assessment["CPU"])
        self.assertFalse(assessment["GPU"])

    def test_extended_workload(self):

        workload = WorkloadEstimator.estimate(
            "ghz", 26, 4096, "double"
        )

        self.assertEqual(
            workload["memory"]["statevector_bytes"],
            1024**3
        )

        self.assertEqual(
            workload["memory"][
                "conservative_requirement_bytes"
            ],
            3584 * 1024**2
        )

        self.assertEqual(
            workload["limits"]["maximum_qubits"],
            26
        )

    def test_auto_fallback_with_scaling_policy(self):

        required = ScalingPolicy.required_bytes(26)

        resources = self.resources(
            required, required - 1
        )

        with patch("core.engine.ScientificMemory"):

            engine = ScientificEngine()

        with patch(
            "core.engine.QuantumEngine.available_devices",
            return_value=["CPU", "GPU"]
        ), patch.object(
            engine.resource_manager,
            "capture_gpu_snapshot",
            return_value={
                "resource_gpu": {},
                "fingerprint_gpu": None
            }
        ), patch.object(
            engine.resource_manager,
            "assess_feasibility",
            return_value=resources
        ), patch.object(
            engine,
            "get_quantum_engine"
        ) as quantum:

            plan = engine.execute(
                "ghz",
                device="AUTO",
                qubits=26,
                shots=4096,
                plan_only=True
            )

            self.assertEqual(plan["status"], "planned")
            self.assertEqual(plan["selected_device"], "CPU")

            self.assertFalse(
                plan["scaling_policy"]["GPU"]
            )

            quantum.assert_not_called()

    def test_direct_simulator_memory_guard(self):

        engine = QuantumEngine(device="CPU")

        with patch(
            "modules.quantum.quantum_engine.ResourceManager"
        ) as manager, patch.object(
            engine.simulator, "run"
        ) as simulation:

            manager.return_value.assess_feasibility.return_value = (
                self.resources(0, 0)
            )

            with self.assertRaisesRegex(
                RuntimeError,
                "Insufficient or unverified memory"
            ):

                engine.ghz_state(
                    qubits=26,
                    shots=4096
                )

            simulation.assert_not_called()

    def test_direct_unsupported_circuit_rejected(self):

        engine = QuantumEngine(device="CPU")

        circuit = CircuitFactory.superposition(26)

        with patch.object(
            engine.simulator, "run"
        ) as simulation:

            with self.assertRaises(ValueError):

                engine.run_circuit(
                    circuit,
                    "GHZ state",
                    shots=4096
                )

            simulation.assert_not_called()


if __name__ == "__main__":
    unittest.main()
