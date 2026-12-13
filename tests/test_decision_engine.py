import unittest

from core.decision_engine import DecisionEngine


class TestDecisionEngine(unittest.TestCase):

    def setUp(self):
        self.engine = DecisionEngine()

    def resources(self, qubits, cpu=True, gpu=True):
        return {
            "estimate": {"qubits": qubits},
            "cpu": {"memory_feasible": cpu},
            "gpu": [{"memory_feasible": gpu}]
        }

    def test_cpu_preference(self):
        report = self.engine.decide(
            self.resources(10), ["CPU", "GPU"]
        )
        self.assertEqual(report["selected_device"], "CPU")

    def test_gpu_preference(self):
        report = self.engine.decide(
            self.resources(18), ["CPU", "GPU"]
        )
        self.assertEqual(report["selected_device"], "GPU")

    def test_threshold_boundary(self):
        report = self.engine.decide(
            self.resources(15), ["CPU", "GPU"]
        )
        self.assertEqual(report["selected_device"], "GPU")

    def test_gpu_unavailable(self):
        report = self.engine.decide(
            self.resources(18), ["CPU"]
        )
        self.assertEqual(report["selected_device"], "CPU")

    def test_gpu_memory_insufficient(self):
        report = self.engine.decide(
            self.resources(18, gpu=False),
            ["CPU", "GPU"]
        )
        self.assertEqual(report["selected_device"], "CPU")

    def test_cpu_memory_insufficient(self):
        report = self.engine.decide(
            self.resources(10, cpu=False),
            ["CPU", "GPU"]
        )
        self.assertEqual(report["selected_device"], "GPU")

    def test_no_feasible_device(self):
        report = self.engine.decide(
            self.resources(18, cpu=False, gpu=False),
            ["CPU", "GPU"]
        )
        self.assertEqual(report["status"], "rejected")
        self.assertIsNone(report["selected_device"])

    def test_unknown_memory(self):
        report = self.engine.decide(
            self.resources(18, cpu=None, gpu=None),
            ["CPU", "GPU"]
        )
        self.assertEqual(report["status"], "rejected")

    def test_multiple_gpu_guard(self):
        resources = self.resources(18)
        resources["gpu"].append(
            {"memory_feasible": True}
        )
        report = self.engine.decide(
            resources, ["CPU", "GPU"]
        )
        self.assertEqual(report["selected_device"], "CPU")

    def test_no_backend(self):
        report = self.engine.decide(
            self.resources(18), []
        )
        self.assertEqual(report["status"], "rejected")

    def test_custom_threshold(self):
        engine = DecisionEngine(gpu_threshold=10)
        report = engine.decide(
            self.resources(12), ["CPU", "GPU"]
        )
        self.assertEqual(report["selected_device"], "GPU")

    def test_invalid_threshold(self):
        with self.assertRaises(ValueError):
            DecisionEngine(gpu_threshold=0)


if __name__ == "__main__":
    unittest.main()
