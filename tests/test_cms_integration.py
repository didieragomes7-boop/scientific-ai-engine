import math
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from core.engine import ScientificEngine
from memory.scientific_memory import ScientificMemory

from modules.particle_physics.cms_dimuon import DATASET_SHA256

from modules.particle_physics.cms_reconstruction import (
    stable_mass, reconstruct_event, MUON_MASS_GEV
)

from modules.particle_physics.cms_adapter import (
    validate_request, validate_root_summary
)

from modules.particle_physics.cms_integration import (
    enable_experimental_hep
)


REQUEST = {
    "dataset_path": "/tmp/cms_dimuon.csv",
    "dataset_sha256": DATASET_SHA256
}

ADAPTER = "modules.particle_physics.cms_integration.run_cms"


class TestCMS(unittest.TestCase):

    def setUp(self):

        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)

        memory = ScientificMemory(
            db_path=Path(work.name) / "test.db"
        )

        with patch("core.engine.ScientificMemory",
                   return_value=memory):
            self.engine = ScientificEngine()

    def test_back_to_back(self):

        self.assertAlmostEqual(
            stable_mass(45, 0, 0, 45, 0, math.pi),
            2 * math.hypot(45, MUON_MASS_GEV),
            places=10
        )

    def test_collinear(self):

        self.assertAlmostEqual(
            stable_mass(45, 0, 0, 45, 0, 0),
            2 * MUON_MASS_GEV,
            places=10
        )

    def test_exchange_and_rotation(self):

        a = stable_mass(45, 0.2, 0.7, 30, -0.8, 2.1)
        b = stable_mass(30, -0.8, 2.1, 45, 0.2, 0.7)
        c = stable_mass(45, 0.2, 1.7, 30, -0.8, 3.1)

        self.assertAlmostEqual(a, b, places=10)
        self.assertAlmostEqual(a, c, places=10)

    def test_invalid_kinematics(self):

        for pt in (-1, float("nan"), float("inf")):

            with self.assertRaises(ValueError):
                stable_mass(pt, 0, 0, 45, 0, 0)

    def test_physical_quality_flag(self):

        row = {
            "pt1": "45", "eta1": "0", "phi1": "0",
            "pt2": "45", "eta2": "0", "phi2": str(math.pi),
            "E1": "8000", "E2": "45",
            "M": "90", "Q1": "1", "Q2": "-1"
        }

        result = reconstruct_event(row)

        self.assertFalse(result["screening_passed"])

        self.assertIn(
            "collision_energy_budget_exceeded",
            result["quality_flags"]
        )

    def test_mass_difference_flag(self):

        row = {
            "pt1": "45", "eta1": "0", "phi1": "0",
            "pt2": "45", "eta2": "0", "phi2": str(math.pi),
            "E1": "45", "E2": "45",
            "M": "50", "Q1": "1", "Q2": "-1"
        }

        result = reconstruct_event(row)

        self.assertIn(
            "mass_reference_difference",
            result["quality_flags"]
        )

    def test_valid_request(self):
        self.assertEqual(validate_request(REQUEST), REQUEST)

    def test_invalid_requests(self):

        for changes in (
            {"dataset_path": "relative.csv"},
            {"dataset_sha256": "0" * 64},
            {"command": "invalid"}
        ):

            with self.assertRaises(ValueError):
                validate_request({**REQUEST, **changes})

    def test_default_catalog(self):

        catalog = self.engine.module_registry.catalog()

        self.assertEqual(catalog["module_count"], 5)
        self.assertEqual(catalog["task_count"], 15)

    def test_extended_catalog(self):

        enable_experimental_hep(self.engine)

        catalog = self.engine.module_registry.catalog()

        self.assertEqual(catalog["module_count"], 6)
        self.assertEqual(catalog["task_count"], 20)

        self.assertIsNotNone(
            self.engine.module_registry.resolve(
                "cms_dimuon_analysis"
            )
        )

    def test_duplicate_activation(self):

        enable_experimental_hep(self.engine)

        with self.assertRaises(ValueError):
            enable_experimental_hep(self.engine)

    def test_invalid_request_blocks_execution(self):

        enable_experimental_hep(self.engine)

        with patch(ADAPTER) as adapter:

            record = self.engine.execute(
                "cms_dimuon_analysis",
                task_inputs={
                    **REQUEST, "dataset_sha256": "wrong"
                }
            )

        adapter.assert_not_called()

        self.assertEqual(record["status"], "error")

    def test_adapter_failure(self):

        enable_experimental_hep(self.engine)

        with patch(ADAPTER, side_effect=RuntimeError("Failure")):

            record = self.engine.execute(
                "cms_dimuon_analysis",
                task_inputs=REQUEST
            )

        self.assertEqual(record["status"], "error")
        self.assertIn("memory_id", record)

    def test_histogram_cross_validation(self):

        reconstruction = {
            "output_csv_sha256": "a" * 64,
            "input_events": 2,
            "flagged_event_count": 1,
            "histograms": {"all": [1, 1]},
            "events_outside_histogram": {},
            "category_counts": {"all": 2}
        }

        summary = {
            "instrument": "ROOT",
            "instrument_version": "6.40.04",
            "source_csv_sha256": "a" * 64,
            "tree_entries": 2,
            "flagged_tree_entries": 1,
            "tree_readback_verified": True,
            "histogram_readback_verified": True,
            "histograms": {
                "all": {
                    "counts": [1, 1],
                    "underflow": 0,
                    "overflow": 0,
                    "entries": 2
                }
            }
        }

        self.assertTrue(
            validate_root_summary(
                summary, reconstruction
            )["passed"]
        )

        summary["histograms"]["all"]["counts"] = [2, 0]

        with self.assertRaises(ValueError):
            validate_root_summary(summary, reconstruction)
