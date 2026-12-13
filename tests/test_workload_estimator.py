import unittest

from unittest.mock import patch

from core.engine import ScientificEngine
from core.workload_estimator import WorkloadEstimator


class TestWorkloadEstimator(unittest.TestCase):

    def estimate(
        self,
        task="ghz",
        qubits=20,
        shots=4096,
        precision="double"
    ):

        return WorkloadEstimator.estimate(
            task,
            qubits,
            shots,
            precision
        )

    def test_ghz_workload(self):

        report = self.estimate()

        self.assertEqual(
            report["state_space"]["dimension"],
            1048576
        )

        self.assertEqual(
            report["memory"]["statevector_bytes"],
            16777216
        )

        self.assertEqual(
            report["state_space"]["ideal_support_upper_bound"],
            2
        )

        self.assertEqual(
            report["measurement"]["logical_measured_bits"],
            81920
        )

    def test_superposition_sampling_correction(self):

        report = self.estimate(
            task="superposition",
            qubits=12
        )

        sampling = report["sampling"]

        self.assertEqual(sampling["minimum_shots"], 20480)
        self.assertEqual(sampling["suggested_shots"], 20480)
        self.assertEqual(sampling["expected_count_per_outcome"], 1)
        self.assertFalse(sampling["current_sampling_feasible"])
        self.assertTrue(sampling["possible_within_shot_limit"])

        self.assertEqual(
            sampling["maximum_qubits_at_current_shots"],
            9
        )

    def test_superposition_shot_limit(self):

        report = self.estimate(
            task="superposition",
            qubits=20,
            shots=1000000
        )

        sampling = report["sampling"]

        self.assertEqual(sampling["minimum_shots"], 5242880)

        self.assertFalse(
            sampling["possible_within_shot_limit"]
        )

        self.assertIsNone(sampling["suggested_shots"])

        self.assertEqual(
            sampling["maximum_qubits_at_current_shots"],
            17
        )

    def test_bell_and_rotation_support(self):

        for task, qubits in (
            ("bell_state", 2),
            ("rotation", 1)
        ):

            with self.subTest(task=task):

                report = self.estimate(
                    task=task,
                    qubits=qubits
                )

                self.assertEqual(
                    report["state_space"][
                        "ideal_support_upper_bound"
                    ],
                    2
                )

    def test_precision_memory_scaling(self):

        double = self.estimate(precision="double")
        single = self.estimate(precision="single")

        self.assertEqual(
            double["memory"]["statevector_bytes"],
            2 * single["memory"]["statevector_bytes"]
        )

    def test_exact_memory_budget(self):

        workload = self.estimate()

        budget = WorkloadEstimator.assess_budget(
            workload,
            {"budget_bytes": 16777216}
        )

        self.assertTrue(budget["memory_feasible"])

        self.assertEqual(
            budget["remaining_budget_bytes"],
            0
        )

        self.assertEqual(
            budget["budget_usage_percent"],
            100.0
        )

    def test_unknown_memory_budget(self):

        for resource in (
            {},
            {"budget_bytes": None},
            {"budget_bytes": -1},
            {"budget_bytes": True}
        ):

            with self.subTest(resource=resource):

                result = WorkloadEstimator.assess_budget(
                    self.estimate(),
                    resource
                )

                self.assertEqual(result["status"], "unknown")
                self.assertIsNone(result["memory_feasible"])

    def test_insufficient_memory_budget(self):

        report = WorkloadEstimator.assess_budget(
            self.estimate(),
            {"budget_bytes": 8 * 1024**2}
        )

        self.assertFalse(report["memory_feasible"])

        self.assertEqual(
            report["maximum_qubits_by_statevector_budget"],
            19
        )

    def test_invalid_workload_parameters(self):

        cases = (
            ("unknown", 20, 4096, "double"),
            ("ghz", True, 4096, "double"),
            ("ghz", 21, 4096, "double"),
            ("ghz", 1, 4096, "double"),
            ("ghz", 20, 0, "double"),
            ("ghz", 20, 1000001, "double"),
            ("ghz", 20, 4096, "invalid"),
            ("bell_state", 3, 4096, "double"),
            ("rotation", 2, 4096, "double")
        )

        for parameters in cases:

            with self.subTest(parameters=parameters):

                with self.assertRaises(ValueError):

                    WorkloadEstimator.estimate(*parameters)

    def test_engine_plan_integration(self):

        with patch("core.engine.ScientificMemory") as memory:

            engine = ScientificEngine()

        resources = {
            "estimate": {"qubits": 20},
            "cpu": {
                "memory_feasible": True,
                "budget_bytes": 1024**3
            },
            "gpu": []
        }

        with patch(
            "core.engine.QuantumEngine.available_devices",
            return_value=["CPU"]
        ), patch.object(
            engine.resource_manager,
            "assess_feasibility",
            return_value=resources
        ), patch.object(
            engine,
            "get_quantum_engine"
        ) as quantum:

            report = engine.execute(
                "ghz",
                device="CPU",
                qubits=20,
                shots=4096,
                plan_only=True
            )

        self.assertEqual(report["status"], "planned")

        self.assertEqual(
            report["workload"]["memory"]["statevector_bytes"],
            16777216
        )

        self.assertTrue(
            report["resource_budget"]["CPU"]["memory_feasible"]
        )

        self.assertEqual(
            report["resource_budget"]["GPU"]["status"],
            "unavailable"
        )

        quantum.assert_not_called()
        memory.return_value.save.assert_not_called()


if __name__ == "__main__":
    unittest.main()
