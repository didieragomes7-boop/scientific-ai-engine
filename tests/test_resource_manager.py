import unittest

from unittest.mock import patch
from infrastructure.resource_manager import ResourceManager


class TestResourceManager(unittest.TestCase):

    def setUp(self):
        self.manager = ResourceManager()

    def test_double_precision(self):
        result = self.manager.estimate_statevector_memory(28)
        self.assertEqual(result["required_bytes"], 4 * 1024**3)

    def test_single_precision(self):
        result = self.manager.estimate_statevector_memory(
            28, "single"
        )
        self.assertEqual(result["required_bytes"], 2 * 1024**3)

    def test_memory_doubling(self):
        first = self.manager.estimate_statevector_memory(26)
        second = self.manager.estimate_statevector_memory(27)

        self.assertEqual(
            second["required_bytes"],
            2 * first["required_bytes"]
        )

    def test_invalid_qubits(self):
        for value in (0, -1, 64, 2.5, True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    self.manager.estimate_statevector_memory(value)

    def test_invalid_precision(self):
        with self.assertRaises(ValueError):
            self.manager.estimate_statevector_memory(28, "invalid")

    def test_memory_feasible(self):
        result = self.manager.evaluate_memory(
            4 * 1024**3,
            7 * 1024**3,
            0.20
        )
        self.assertTrue(result["memory_feasible"])

    def test_memory_not_feasible(self):
        result = self.manager.evaluate_memory(
            8 * 1024**3,
            7 * 1024**3,
            0.20
        )
        self.assertFalse(result["memory_feasible"])

    def test_unknown_memory(self):
        result = self.manager.evaluate_memory(
            1024, None, 0.20
        )
        self.assertIsNone(result["memory_feasible"])

    def test_invalid_reserve(self):
        for reserve in (-0.1, 1.0, 1.5):
            with self.subTest(reserve=reserve):
                with self.assertRaises(ValueError):
                    self.manager.assess_feasibility(
                        28, reserve=reserve
                    )

    def test_numeric_parsing(self):
        self.assertEqual(
            self.manager.parse_number("8192"), 8192.0
        )
        for value in ("N/A", "[N/A]", "nan", "inf", ""):
            self.assertIsNone(
                self.manager.parse_number(value)
            )

    @patch("infrastructure.resource_manager.subprocess.check_output")
    def test_gpu_parsing(self, mock_output):
        mock_output.return_value = (
            "Test GPU, 8192, 991, 7034, 12, 47, 19.11\n"
        )

        result = self.manager.get_gpu()

        self.assertTrue(result["available"])
        self.assertEqual(
            result["devices"][0]["memory_free_mib"], 7034.0
        )

    @patch("infrastructure.resource_manager.subprocess.check_output")
    def test_gpu_unavailable(self, mock_output):
        mock_output.side_effect = FileNotFoundError()

        result = self.manager.get_gpu()

        self.assertFalse(result["available"])
        self.assertEqual(result["devices"], [])


if __name__ == "__main__":
    unittest.main()
