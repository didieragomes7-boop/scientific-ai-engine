import copy
import hashlib
import tempfile
import unittest

from pathlib import Path

from infrastructure.system_fingerprint import SystemFingerprint
from memory.compatibility_guard import CompatibilityGuard
from memory.admissibility_guard import AdmissibilityGuard


class TestKnowledgeGuards(unittest.TestCase):

    def setUp(self):

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.source = (
            Path(directory.name) / "benchmark.json"
        )

        self.original = b'{"synthetic": true}'
        self.source.write_bytes(self.original)

        configuration = {
            "schema_version": "1.0",
            "gpu": [{
                "name": "Test GPU",
                "memory_mib": 8192,
                "driver": "Test driver"
            }]
        }

        self.fingerprint = {
            "configuration": configuration,
            "sha256": SystemFingerprint.digest(
                configuration
            )
        }

        self.compatibility = CompatibilityGuard(
            fingerprint=self.fingerprint
        )

        self.guard = AdmissibilityGuard(
            compatibility_guard=self.compatibility,
            benchmark_path=self.source
        )

        self.knowledge = {
            "profile_id": 1,
            "profile_type": "device",
            "profile_version": "0.2.0",
            "profile_status": "experimental",
            "system_sha256": self.fingerprint["sha256"],
            "benchmark_sha256": hashlib.sha256(
                self.original
            ).hexdigest(),
            "task": "ghz",
            "qubits": 20,
            "shots": 4096,
            "precision": "double",
            "recommended_device": "GPU",
            "entry": {
                "gpu_speedup": 3.0,
                "cpu_cv_percent": 5.0,
                "gpu_cv_percent": 6.0,
                "recommended_device": "GPU"
            }
        }

    def candidate(self):
        return copy.deepcopy(self.knowledge)

    def assert_admissible(self, knowledge, device):

        result = self.guard.evaluate(knowledge)

        self.assertTrue(result["admissible"])
        self.assertEqual(result["status"], "admissible")
        self.assertEqual(
            result["recommended_device"], device
        )

    def assert_rejected(self, knowledge, reason):

        result = self.guard.evaluate(knowledge)

        self.assertFalse(result["admissible"])
        self.assertEqual(result["status"], "abstained")
        self.assertIsNone(result["recommended_device"])
        self.assertEqual(result["reason"], reason)

    # Compatibility Guard

    def test_exact_system_compatibility(self):

        result = self.compatibility.evaluate(
            self.knowledge
        )

        self.assertTrue(result["compatible"])
        self.assertEqual(
            result["status"], "compatible"
        )

    def test_missing_system_fingerprint(self):

        knowledge = self.candidate()
        knowledge.pop("system_sha256")

        result = self.compatibility.evaluate(
            knowledge
        )

        self.assertFalse(result["compatible"])
        self.assertEqual(
            result["status"], "unverified"
        )

        self.assert_rejected(
            knowledge,
            "Missing system fingerprint"
        )

    def test_incompatible_system_fingerprint(self):

        knowledge = self.candidate()
        knowledge["system_sha256"] = "0" * 64

        result = self.compatibility.evaluate(
            knowledge
        )

        self.assertFalse(result["compatible"])
        self.assertEqual(
            result["status"], "incompatible"
        )

        self.assert_rejected(
            knowledge,
            "System fingerprint mismatch"
        )

    def test_invalid_current_fingerprint(self):

        fingerprint = copy.deepcopy(
            self.fingerprint
        )

        fingerprint["sha256"] = "0" * 64

        with self.assertRaisesRegex(
            ValueError,
            "Invalid current system fingerprint"
        ):
            CompatibilityGuard(
                fingerprint=fingerprint
            )

    # Admissibility Guard

    def test_valid_gpu_recommendation(self):

        self.assert_admissible(
            self.knowledge, "GPU"
        )

    def test_gpu_speedup_boundary(self):

        knowledge = self.candidate()

        knowledge["entry"]["gpu_speedup"] = 1.10

        self.assert_admissible(knowledge, "GPU")

    def test_cpu_speedup_boundary(self):

        knowledge = self.candidate()

        knowledge["recommended_device"] = "CPU"

        knowledge["entry"].update({
            "gpu_speedup": 1 / 1.10,
            "recommended_device": "CPU"
        })

        self.assert_admissible(knowledge, "CPU")

    def test_insufficient_performance_advantage(self):

        for speedup in (0.91, 1.0, 1.09):

            with self.subTest(speedup=speedup):

                knowledge = self.candidate()

                knowledge["entry"]["gpu_speedup"] = (
                    speedup
                )

                self.assert_rejected(
                    knowledge,
                    "Insufficient performance advantage"
                )

    def test_cv_boundary_accepted(self):

        knowledge = self.candidate()

        knowledge["entry"].update({
            "cpu_cv_percent": 20.0,
            "gpu_cv_percent": 20.0
        })

        self.assert_admissible(knowledge, "GPU")

    def test_excessive_variability_rejected(self):

        for field in (
            "cpu_cv_percent",
            "gpu_cv_percent"
        ):

            with self.subTest(field=field):

                knowledge = self.candidate()

                knowledge["entry"][field] = 20.01

                self.assert_rejected(
                    knowledge,
                    "Excessive timing variability"
                )

    def test_invalid_statistical_types(self):

        for field in (
            "gpu_speedup",
            "cpu_cv_percent",
            "gpu_cv_percent"
        ):

            for value in (
                True,
                False,
                None,
                "3.0",
                float("nan"),
                float("inf"),
                float("-inf")
            ):

                with self.subTest(
                    field=field,
                    value=value
                ):

                    knowledge = self.candidate()

                    knowledge["entry"][field] = value

                    self.assert_rejected(
                        knowledge,
                        "Invalid statistical data"
                    )

    def test_invalid_statistical_ranges(self):

        cases = [
            ("gpu_speedup", 0),
            ("gpu_speedup", -1),
            ("cpu_cv_percent", -0.01),
            ("gpu_cv_percent", -0.01)
        ]

        for field, value in cases:

            with self.subTest(
                field=field,
                value=value
            ):

                knowledge = self.candidate()

                knowledge["entry"][field] = value

                self.assert_rejected(
                    knowledge,
                    "Invalid statistical range"
                )

    def test_ineligible_profile_metadata(self):

        cases = [
            (
                "profile_type",
                "cpu_threads",
                "Non-device profile"
            ),
            (
                "profile_version",
                "0.1.0",
                "Historical profile"
            ),
            (
                "profile_status",
                "unknown",
                "Unsupported profile status"
            )
        ]

        for field, value, reason in cases:

            with self.subTest(field=field):

                knowledge = self.candidate()
                knowledge[field] = value

                self.assert_rejected(
                    knowledge, reason
                )

    def test_benchmark_provenance(self):

        knowledge = self.candidate()
        knowledge.pop("benchmark_sha256")

        self.assert_rejected(
            knowledge,
            "Missing benchmark provenance"
        )

        self.source.write_bytes(
            self.original + b" "
        )

        self.assert_rejected(
            self.knowledge,
            "Benchmark hash mismatch"
        )

        self.source.unlink()

        self.assert_rejected(
            self.knowledge,
            "Benchmark source unavailable"
        )

        self.source.write_bytes(self.original)

        self.assert_admissible(
            self.knowledge, "GPU"
        )

    def test_inconsistent_recommendation(self):

        knowledge = self.candidate()
        knowledge["recommended_device"] = "CPU"

        self.assert_rejected(
            knowledge,
            "Inconsistent recommendation"
        )

        knowledge = self.candidate()

        knowledge["entry"]["recommended_device"] = (
            "CPU"
        )

        self.assert_rejected(
            knowledge,
            "Inconsistent recommendation"
        )


if __name__ == "__main__":
    unittest.main()
