import copy
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from core.engine import ScientificEngine
from memory.scientific_memory import ScientificMemory

from modules.particle_physics.integration import enable_pythia
from modules.particle_physics.pythia_adapter import run_pythia
from modules.particle_physics.pythia_contract import (
    validate_request,
    validate_result
)


REQUEST = {
    "events": 1,
    "energy_gev": 7000,
    "seed": 42
}

RESULT = {
    "instrument": "PYTHIA 8",
    "process": "pp_non_diffractive",
    "request": REQUEST,
    "event_summaries": [{
        "event_id": 1,
        "multiplicity": 79,
        "energy": 7000.0,
        "px": 0.0,
        "py": 0.0,
        "pz": 0.0,
        "charge": 2.0
    }]
}

ADAPTER = "modules.particle_physics.integration.run_pythia"


class TestPythiaContract(unittest.TestCase):

    def test_valid_request(self):
        self.assertEqual(validate_request(REQUEST), REQUEST)

    def test_invalid_parameters(self):
        cases = [
            ("events", 0),
            ("events", 1001),
            ("events", True),
            ("events", 1.5),
            ("energy_gev", 13000),
            ("seed", 0),
            ("seed", 900000001)
        ]

        for key, value in cases:
            with self.subTest(key=key, value=value):
                with self.assertRaises(ValueError):
                    validate_request({**REQUEST, key: value})

    def test_missing_parameter(self):
        with self.assertRaises(ValueError):
            validate_request({"events": 1})

    def test_unexpected_parameter(self):
        with self.assertRaises(ValueError):
            validate_request({**REQUEST, "command": "invalid"})

    def test_valid_result(self):
        self.assertTrue(validate_result(RESULT)["passed"])

    def test_event_count_mismatch(self):
        result = copy.deepcopy(RESULT)
        result["event_summaries"] = []
        with self.assertRaises(ValueError):
            validate_result(result)

    def test_invalid_event_identity(self):
        result = copy.deepcopy(RESULT)
        result["event_summaries"][0]["event_id"] = 2
        with self.assertRaises(ValueError):
            validate_result(result)

    def test_invalid_multiplicity(self):
        result = copy.deepcopy(RESULT)
        result["event_summaries"][0]["multiplicity"] = 0
        with self.assertRaises(ValueError):
            validate_result(result)

    def test_nonfinite_result(self):
        for value in (float("nan"), float("inf")):
            result = copy.deepcopy(RESULT)
            result["event_summaries"][0]["energy"] = value
            with self.assertRaises(ValueError):
                validate_result(result)

    def test_energy_violation(self):
        result = copy.deepcopy(RESULT)
        result["event_summaries"][0]["energy"] = 6999.0
        self.assertFalse(validate_result(result)["passed"])

    def test_momentum_violation(self):
        result = copy.deepcopy(RESULT)
        result["event_summaries"][0]["px"] = 1.0
        self.assertFalse(validate_result(result)["passed"])

    def test_charge_violation(self):
        result = copy.deepcopy(RESULT)
        result["event_summaries"][0]["charge"] = 1.0
        self.assertFalse(validate_result(result)["passed"])

    def test_missing_environment(self):
        with tempfile.TemporaryDirectory() as work:
            with patch(
                "modules.particle_physics.pythia_adapter.Path.home",
                return_value=Path(work)
            ):
                with self.assertRaises(RuntimeError):
                    run_pythia(REQUEST)


class TestPythiaIntegration(unittest.TestCase):

    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)

        self.memory = ScientificMemory(
            db_path=Path(self.work.name) / "test.db"
        )

        with patch(
            "core.engine.ScientificMemory",
            return_value=self.memory
        ):
            self.engine = ScientificEngine()

    def execute(self, request=REQUEST):
        return self.engine.execute(
            "pythia_pp_collision",
            task_inputs=request
        )

    def test_default_catalog_preserved(self):
        catalog = self.engine.module_registry.catalog()
        self.assertEqual(catalog["module_count"], 5)
        self.assertEqual(catalog["task_count"], 15)

    def test_explicit_activation(self):
        enable_pythia(self.engine)
        catalog = self.engine.module_registry.catalog()
        self.assertEqual(catalog["module_count"], 6)
        self.assertEqual(catalog["task_count"], 16)

    def test_duplicate_activation_rejected(self):
        enable_pythia(self.engine)
        with self.assertRaises(ValueError):
            enable_pythia(self.engine)

    def test_invalid_input_blocks_execution(self):
        enable_pythia(self.engine)
        with patch(ADAPTER) as worker:
            record = self.execute({**REQUEST, "events": 1001})
        worker.assert_not_called()
        self.assertEqual(record["status"], "error")

    def test_successful_archiving(self):
        enable_pythia(self.engine)
        with patch(ADAPTER, return_value=copy.deepcopy(RESULT)):
            record = self.execute()

        self.assertEqual(record["status"], "success")
        self.assertTrue(record["validation"]["passed"])

        stored = self.memory.history()[0]
        self.assertEqual(stored["id"], record["memory_id"])
        self.assertEqual(stored["record"], {
            k: v for k, v in record.items() if k != "memory_id"
        })

    def test_invalid_process_rejected(self):
        enable_pythia(self.engine)
        result = copy.deepcopy(RESULT)
        result["process"] = "unexpected"

        with patch(ADAPTER, return_value=result):
            record = self.execute()

        self.assertEqual(record["status"], "error")

    def test_request_mismatch_rejected(self):
        enable_pythia(self.engine)
        result = copy.deepcopy(RESULT)
        result["request"]["seed"] = 43

        with patch(ADAPTER, return_value=result):
            record = self.execute()

        self.assertEqual(record["status"], "error")

    def test_failed_conservation(self):
        enable_pythia(self.engine)
        result = copy.deepcopy(RESULT)
        result["event_summaries"][0]["charge"] = 1.0

        with patch(ADAPTER, return_value=result):
            record = self.execute()

        self.assertEqual(record["status"], "validation_failed")

    def test_worker_failure(self):
        enable_pythia(self.engine)

        with patch(ADAPTER, side_effect=RuntimeError("Worker failed")):
            record = self.execute()

        self.assertEqual(record["status"], "error")
        self.assertIn("memory_id", record)
