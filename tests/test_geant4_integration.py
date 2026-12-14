import copy
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from core.engine import ScientificEngine
from memory.scientific_memory import ScientificMemory

from modules.particle_physics.geant4_adapter import run_geant4
from modules.particle_physics.geant4_data import (
    validate_request, read_detector_data
)
from modules.particle_physics.geant4_integration import (
    enable_hep, native_source_hashes, validate_geant4_result
)


REQUEST = {
    "events": 2,
    "energy_mev": 1000,
    "thickness_mm": 1,
    "seed": 42
}

ADAPTER = "modules.particle_physics.geant4_integration.run_geant4"

HEADER = "event_id,energy_deposit_mev,steps\n"
DATA = HEADER + "1,0.3,1\n2,0.4,2\n"


class TestGeant4(unittest.TestCase):

    def setUp(self):

        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)

        self.path = Path(work.name) / "events.csv"
        self.path.write_text(DATA)

        self.memory = ScientificMemory(
            db_path=Path(work.name) / "test.db"
        )

        with patch("core.engine.ScientificMemory",
                   return_value=self.memory):
            self.engine = ScientificEngine()

        self.result = {
            "instrument": "Geant4",
            "instrument_version": "11.4.3",
            "process": "muon_silicon_energy_deposition",
            "physics_list": "FTFP_BERT",
            "particle_pdg_id": 13,
            "material": "G4_Si",
            "request": dict(REQUEST),
            "csv_path": str(self.path),
            "native_source_sha256": native_source_hashes(),
            **read_detector_data(self.path, 2)
        }

    def execute(self, request=REQUEST):
        return self.engine.execute(
            "geant4_silicon_detector",
            task_inputs=request
        )

    def test_valid_request(self):
        self.assertEqual(validate_request(REQUEST), REQUEST)

    def test_invalid_requests(self):

        cases = [
            {"events": 0}, {"events": 1001},
            {"events": True}, {"energy_mev": 2000},
            {"thickness_mm": 2}, {"seed": 0},
            {"seed": 10001}, {"command": "invalid"}
        ]

        for case in cases:
            with self.subTest(case=case):
                with self.assertRaises(ValueError):
                    validate_request({**REQUEST, **case})

        with self.assertRaises(ValueError):
            validate_request({"events": 2})

    def test_valid_data(self):
        result = read_detector_data(self.path, 2)
        self.assertEqual(result["event_count"], 2)
        self.assertAlmostEqual(result["statistics"]["mean_mev"], 0.35)

    def test_single_event(self):
        self.path.write_text(HEADER + "1,0.3,1\n")
        result = read_detector_data(self.path, 1)
        self.assertIsNone(result["statistics"]["stddev_mev"])

    def test_invalid_data(self):

        cases = [
            DATA.replace("event_id", "wrong"),
            HEADER + "1,0.3,1\n",
            DATA.replace("2,0.4,2", "3,0.4,2"),
            DATA.replace("0.3", "nan"),
            DATA.replace("0.3", "-0.3"),
            DATA.replace("1,0.3,1", "1,0.3,0"),
            HEADER + "1,0,1\n2,0,1\n"
        ]

        for content in cases:
            with self.subTest(content=content):
                self.path.write_text(content)
                with self.assertRaises(ValueError):
                    read_detector_data(self.path, 2)

    def test_default_catalog(self):
        catalog = self.engine.module_registry.catalog()
        self.assertEqual(catalog["module_count"], 5)
        self.assertEqual(catalog["task_count"], 15)

    def test_extended_activation(self):

        enable_hep(self.engine)

        catalog = self.engine.module_registry.catalog()

        self.assertEqual(catalog["module_count"], 6)
        self.assertEqual(catalog["task_count"], 18)

        for task in (
            "pythia_pp_collision",
            "madgraph_ee_collision",
            "geant4_silicon_detector"
        ):
            self.assertIsNotNone(self.engine.module_registry.resolve(task))

    def test_duplicate_activation(self):
        enable_hep(self.engine)
        with self.assertRaises(ValueError):
            enable_hep(self.engine)

    def test_invalid_input_blocks_execution(self):

        enable_hep(self.engine)

        with patch(ADAPTER) as adapter:
            record = self.execute({**REQUEST, "events": 1001})

        adapter.assert_not_called()
        self.assertEqual(record["status"], "error")

    def test_successful_archive(self):

        enable_hep(self.engine)

        with patch(ADAPTER, return_value=self.result):
            record = self.execute()

        self.assertEqual(record["status"], "success")
        self.assertTrue(record["validation"]["passed"])

        stored = self.memory.history()[0]

        self.assertEqual(stored["id"], record["memory_id"])
        self.assertEqual(stored["record"], {
            k: v for k, v in record.items() if k != "memory_id"
        })

    def test_result_tampering(self):

        result = copy.deepcopy(self.result)
        result["statistics"]["mean_mev"] = 999

        with self.assertRaises(ValueError):
            validate_geant4_result(REQUEST, result)

    def test_digest_mismatch(self):

        result = {**self.result, "csv_sha256": "0" * 64}

        with self.assertRaises(ValueError):
            validate_geant4_result(REQUEST, result)

    def test_metadata_mismatch(self):

        result = {**self.result, "material": "G4_Fe"}

        with self.assertRaises(ValueError):
            validate_geant4_result(REQUEST, result)

    def test_native_source_mismatch(self):

        result = {**self.result, "native_source_sha256": {}}

        with self.assertRaises(ValueError):
            validate_geant4_result(REQUEST, result)

    def test_changed_csv(self):

        self.path.write_text(DATA.replace("0.3", "0.5"))

        with self.assertRaises(ValueError):
            validate_geant4_result(REQUEST, self.result)

    def test_missing_environment(self):

        with tempfile.TemporaryDirectory() as work:
            with patch(
                "modules.particle_physics.geant4_adapter.Path.home",
                return_value=Path(work)
            ):
                with self.assertRaises(RuntimeError):
                    run_geant4(REQUEST)

    def test_worker_failure(self):

        enable_hep(self.engine)

        with patch(ADAPTER, side_effect=RuntimeError("Failure")):
            record = self.execute()

        self.assertEqual(record["status"], "error")
        self.assertIn("memory_id", record)
