import unittest

from core.decision_engine import DecisionEngine


class TestAdaptiveDecisionEngine(unittest.TestCase):

    def setUp(self):
        self.engine = DecisionEngine()

    def resources(
        self,
        qubits=20,
        cpu=True,
        gpu=(True,)
    ):
        return {
            "estimate": {
                "qubits": qubits
            },
            "cpu": {
                "memory_feasible": cpu
            },
            "gpu": [
                {"memory_feasible": value}
                for value in gpu
            ]
        }

    def advice(self, device="GPU", qubits=20):
        return {
            "status": "recommended",
            "source": "performance_memory",
            "qubits": qubits,
            "recommended_device": device,
            "evaluation": {
                "admissible": True
            },
            "evidence_validation": {
                "passed": True
            }
        }

    def test_default_policy(self):

        for qubits, expected in (
            (10, "CPU"),
            (20, "GPU")
        ):
            with self.subTest(qubits=qubits):

                result = self.engine.decide(
                    self.resources(qubits=qubits),
                    ("CPU", "GPU")
                )

                self.assertEqual(
                    result["selected_device"],
                    expected
                )

                self.assertFalse(
                    result["memory_used"]
                )

    def test_memory_cpu_override(self):

        result = self.engine.decide(
            self.resources(),
            ("CPU", "GPU"),
            self.advice("CPU")
        )

        self.assertEqual(
            result["selected_device"], "CPU"
        )

        self.assertEqual(
            result["policy"],
            "performance_memory_v1"
        )

        self.assertTrue(result["memory_used"])

    def test_memory_gpu_override(self):

        result = self.engine.decide(
            self.resources(qubits=10),
            ("CPU", "GPU"),
            self.advice("GPU", qubits=10)
        )

        self.assertEqual(
            result["selected_device"], "GPU"
        )

        self.assertTrue(result["memory_used"])

    def test_invalid_recommendations(self):

        cases = [
            ("status", "abstained"),
            ("source", "unknown"),
            ("qubits", 10),
            ("recommended_device", "QPU"),
            ("evaluation", {"admissible": False}),
            ("evidence_validation", {"passed": False})
        ]

        for key, value in cases:

            with self.subTest(field=key):

                advice = self.advice("CPU")
                advice[key] = value

                result = self.engine.decide(
                    self.resources(),
                    ("CPU", "GPU"),
                    advice
                )

                self.assertFalse(
                    result["memory_used"]
                )

                self.assertEqual(
                    result["selected_device"],
                    "GPU"
                )

    def test_malformed_recommendations(self):

        cases = [
            ("evaluation", None),
            ("evaluation", []),
            ("evidence_validation", None),
            ("evidence_validation", "invalid"),
            ("recommended_device", []),
            ("recommended_device", {}),
            ("qubits", "20")
        ]

        for key, value in cases:

            with self.subTest(field=key):

                advice = self.advice("CPU")
                advice[key] = value

                result = self.engine.decide(
                    self.resources(),
                    ("CPU", "GPU"),
                    advice
                )

                self.assertFalse(
                    result["memory_used"]
                )

                self.assertEqual(
                    result["selected_device"],
                    "GPU"
                )

    def test_gpu_unavailable_fallback(self):

        result = self.engine.decide(
            self.resources(),
            ("CPU",),
            self.advice("GPU")
        )

        self.assertEqual(
            result["selected_device"], "CPU"
        )

    def test_gpu_memory_safety(self):

        for feasible in (False, None):

            with self.subTest(feasible=feasible):

                result = self.engine.decide(
                    self.resources(gpu=(feasible,)),
                    ("CPU", "GPU"),
                    self.advice("GPU")
                )

                self.assertEqual(
                    result["selected_device"],
                    "CPU"
                )

    def test_multiple_gpu_guard(self):

        result = self.engine.decide(
            self.resources(gpu=(True, True)),
            ("CPU", "GPU"),
            self.advice("GPU")
        )

        self.assertEqual(
            result["selected_device"], "CPU"
        )

    def test_no_feasible_device(self):

        result = self.engine.decide(
            self.resources(
                cpu=False,
                gpu=(False,)
            ),
            ("CPU", "GPU"),
            self.advice("GPU")
        )

        self.assertEqual(
            result["status"], "rejected"
        )

        self.assertIsNone(
            result["selected_device"]
        )


if __name__ == "__main__":
    unittest.main()
