import math
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from memory.scientific_memory import ScientificMemory
from core.engine import ScientificEngine
from modules.quantum.circuit_factory import CircuitFactory
from validation.scientific_validator import ScientificValidator


class TestParameterizedQuantum(unittest.TestCase):

    def setUp(self):
        self.validator = ScientificValidator()

    def make_result(self, qubits, counts, **extra):

        shots = sum(counts.values())

        return {
            "qubits": qubits,
            "shots": shots,
            "counts": counts,
            "probabilities": {
                s: n / shots for s, n in counts.items()
            },
            **extra
        }

    def test_superposition_valid(self):

        result = self.make_result(2, {
            "00": 256, "01": 256,
            "10": 256, "11": 256
        })

        self.assertTrue(
            self.validator.validate_superposition(result)["passed"]
        )

    def test_superposition_biased(self):

        result = self.make_result(2, {
            "00": 1024
        })

        self.assertFalse(
            self.validator.validate_superposition(result)["passed"]
        )

    def test_superposition_insufficient_sampling(self):

        result = self.make_result(12, {
            "0" * 12: 1024
        })

        report = self.validator.validate_superposition(result)

        self.assertFalse(report["passed"])
        self.assertFalse(report["checks"]["sufficient_sampling"])

    def test_ghz_valid(self):

        result = self.make_result(3, {
            "000": 512, "111": 512
        })

        self.assertTrue(
            self.validator.validate_ghz(result)["passed"]
        )

    def test_ghz_invalid_correlation(self):

        result = self.make_result(3, {
            "000": 500,
            "111": 500,
            "010": 24
        })

        self.assertFalse(
            self.validator.validate_ghz(result)["passed"]
        )

    def test_ghz_biased(self):

        result = self.make_result(3, {
            "000": 1000, "111": 24
        })

        self.assertFalse(
            self.validator.validate_ghz(result)["passed"]
        )

    def test_rotation_valid(self):

        result = self.make_result(
            1,
            {"0": 768, "1": 256},
            theta_rad=math.pi / 3
        )

        self.assertTrue(
            self.validator.validate_rotation(result)["passed"]
        )

    def test_rotation_invalid(self):

        result = self.make_result(
            1,
            {"0": 256, "1": 768},
            theta_rad=math.pi / 3
        )

        self.assertFalse(
            self.validator.validate_rotation(result)["passed"]
        )

    def test_rotation_zero(self):

        result = self.make_result(
            1, {"0": 1024}, theta_rad=0
        )

        self.assertTrue(
            self.validator.validate_rotation(result)["passed"]
        )

    def test_factory_invalid_qubits(self):

        with self.assertRaises(ValueError):
            CircuitFactory.ghz(1)

    def test_factory_invalid_angle(self):

        with self.assertRaises(ValueError):
            CircuitFactory.rotation(float("nan"))

    def test_memory_refusal(self):

        directory = self.enterContext(
            TemporaryDirectory()
        )

        memory = ScientificMemory(
            db_path=Path(directory) / "scientific_memory.db"
        )

        with patch(
            "core.engine.ScientificMemory",
            return_value=memory
        ):

            engine = ScientificEngine()

        self.assertIs(engine.memory, memory)

        with patch.object(
            engine.resource_manager,
            "assess_feasibility",
            return_value={
                "cpu": {"memory_feasible": False},
                "gpu": []
            }
        ), patch.object(
            engine.memory,
            "save",
            return_value=999
        ), patch.object(
            engine,
            "get_quantum_engine"
        ) as quantum:

            report = engine.execute(
                "superposition",
                qubits=10,
                device="CPU"
            )

            self.assertEqual(report["status"], "error")
            self.assertIn("memory", report["message"])
            quantum.assert_not_called()


if __name__ == "__main__":
    unittest.main()
