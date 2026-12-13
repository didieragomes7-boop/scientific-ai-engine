import unittest

from unittest.mock import patch
from infrastructure.resource_manager import ResourceManager
from infrastructure.system_fingerprint import SystemFingerprint


class TestHardwareSnapshot(unittest.TestCase):

    def setUp(self):

        self.manager = ResourceManager()

        self.row = (
            "Test GPU, 8192, 1000, 7192, "
            "12, 47, 19.11, 610.57.01"
        )

        self.query = self.enterContext(
            patch("subprocess.check_output")
        )

        self.query.return_value = self.row

    def test_combined_query(self):

        snapshot = self.manager.capture_gpu_snapshot()

        self.query.assert_called_once()

        self.assertTrue(
            snapshot["resource_gpu"]["available"]
        )

        self.assertEqual(
            snapshot["resource_gpu"]["devices"][0][
                "memory_free_mib"
            ],
            7192.0
        )

        self.assertEqual(
            snapshot["fingerprint_gpu"],
            [{
                "name": "Test GPU",
                "memory_mib": 8192,
                "driver": "610.57.01"
            }]
        )

    def test_fresh_memory_capture(self):

        first = self.manager.capture_gpu_snapshot()

        self.query.return_value = (
            self.row.replace("7192", "4000")
        )

        second = self.manager.capture_gpu_snapshot()

        self.assertEqual(self.query.call_count, 2)

        self.assertNotEqual(
            first["resource_gpu"],
            second["resource_gpu"]
        )

        self.assertEqual(
            first["fingerprint_gpu"],
            second["fingerprint_gpu"]
        )

    def test_unavailable_gpu(self):

        self.query.side_effect = FileNotFoundError()

        result = self.manager.capture_gpu_snapshot()

        self.assertFalse(
            result["resource_gpu"]["available"]
        )

        self.assertIsNone(result["fingerprint_gpu"])

    def test_malformed_multi_gpu_snapshot(self):

        self.query.return_value = (
            self.row + chr(10) + "Malformed GPU"
        )

        self.assertEqual(
            len(self.query.return_value.splitlines()),
            2
        )

        result = self.manager.capture_gpu_snapshot()

        self.assertFalse(
            result["resource_gpu"]["available"]
        )

        self.assertEqual(
            result["resource_gpu"]["devices"], []
        )

        self.assertIsNone(result["fingerprint_gpu"])

    def test_unknown_driver(self):

        self.query.return_value = (
            self.row.replace("610.57.01", "N/A")
        )

        result = self.manager.capture_gpu_snapshot()

        self.assertTrue(
            result["resource_gpu"]["available"]
        )

        self.assertIsNone(result["fingerprint_gpu"])

    def test_unknown_memory(self):

        self.query.return_value = (
            self.row.replace("7192", "N/A")
        )

        snapshot = self.manager.capture_gpu_snapshot()

        result = self.manager.assess_feasibility(
            qubits=20,
            gpu_snapshot=snapshot["resource_gpu"]
        )

        self.assertIsNone(
            result["gpu"][0]["memory_feasible"]
        )

        self.query.assert_called_once()

    def test_fingerprint_schema_preserved(self):

        snapshot = self.manager.capture_gpu_snapshot()

        identity = snapshot["fingerprint_gpu"]

        with patch(
            "platform.platform",
            return_value="Test platform"
        ), patch(
            "platform.processor",
            return_value="Test CPU"
        ), patch(
            "infrastructure.system_fingerprint."
            "SystemFingerprint.gpu_information",
            return_value=identity
        ) as legacy_query:

            fingerprint = SystemFingerprint()

            legacy = fingerprint.generate()

            combined = fingerprint.generate(
                gpu_information=identity
            )

            self.assertEqual(legacy, combined)

            legacy_query.assert_called_once()

    def test_feasibility_reuses_snapshot(self):

        snapshot = self.manager.capture_gpu_snapshot()

        with patch.object(
            self.manager, "get_ram",
            return_value={
                "available_bytes": 8 * 1024**3
            }
        ):

            result = self.manager.assess_feasibility(
                qubits=20,
                precision="double",
                gpu_snapshot=snapshot["resource_gpu"]
            )

        self.assertTrue(
            result["gpu"][0]["memory_feasible"]
        )

        self.query.assert_called_once()


if __name__ == "__main__":
    unittest.main()
