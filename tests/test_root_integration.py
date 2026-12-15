import copy
import json
import tempfile
import unittest
import statistics

from pathlib import Path
from unittest.mock import patch

from core.engine import ScientificEngine
from memory.scientific_memory import ScientificMemory

from modules.particle_physics.root_adapter import (
    validate_request, validate_analysis, checksum
)

from modules.particle_physics.geant4_data import read_detector_data

from modules.particle_physics.root_integration import (
    enable_hep_with_root, validate_root_result
)


ADAPTER = "modules.particle_physics.root_integration.run_root"


class TestRootIntegration(unittest.TestCase):

    def setUp(self):

        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)

        home = Path(work.name)

        patcher = patch(
            "modules.particle_physics.root_integration.Path.home",
            return_value=home
        )

        patcher.start()
        self.addCleanup(patcher.stop)

        logs = home / "scientific-lab/logs"
        logs.mkdir(parents=True)

        source = logs / "events.csv"

        values = [0.31, 0.37] * 50

        source.write_text(
            "event_id,energy_deposit_mev,steps\n"
            + "".join(
                f"{i},{value},1\n"
                for i, value in enumerate(values, 1)
            )
        )

        self.request = {
            "csv_path": str(source),
            "csv_sha256": checksum(source),
            "events": 100
        }

        self.detector = read_detector_data(source, 100)

        artifact = logs / "detector_analysis.root"

        # Synthetic artifact: tests integrity only, not ROOT format.
        artifact.write_bytes(b"mock ROOT artifact")

        report = {
            "analysis_method": "root_detector_analysis_v1",
            "instrument": "ROOT",
            "instrument_version": "6.40.04",
            "source_instrument": "Geant4",
            "source_csv_sha256": checksum(source),
            "root_file_sha256": checksum(artifact),
            "event_count": 100,
            "histogram_bins": 100,
            "histogram_range_mev": [0.0, 2.0],
            "mean_mev": statistics.mean(values),
            "population_stddev_mev": statistics.pstdev(values),
            "sample_stddev_mev": statistics.stdev(values),
            "median_mev": statistics.median(values),
            "minimum_mev": min(values),
            "maximum_mev": max(values),
            "total_mev": 34.0,
            "tree_readback_verified": True,
            "histogram_readback_verified": True,
            "independent_statistics_verified": True,
            "histogram": [
                {
                    "bin": i + 1,
                    "lower_mev": i * 0.02,
                    "upper_mev": (i + 1) * 0.02,
                    "count": 50 if i in (15, 18) else 0
                }
                for i in range(100)
            ]
        }

        self.report = report

        analysis = logs / "analysis.json"
        analysis.write_text(json.dumps(report))

        worker = Path(
            "modules/particle_physics/root_worker.py"
        )

        self.result = {
            **report,
            "request": dict(self.request),
            "root_path": str(artifact),
            "analysis_path": str(analysis),
            "analysis_sha256": checksum(analysis),
            "worker_sha256": checksum(worker),
            "validation": validate_analysis(
                report, self.detector, self.request
            )
        }

        self.memory = ScientificMemory(db_path=home / "test.db")

        with patch(
            "core.engine.ScientificMemory",
            return_value=self.memory
        ):
            self.engine = ScientificEngine()

    def execute(self, request=None):
        return self.engine.execute(
            "root_detector_analysis",
            task_inputs=self.request if request is None else request
        )

    def test_valid_request(self):
        self.assertEqual(
            validate_request(self.request), self.request
        )

    def test_invalid_requests(self):
        for changes in (
            {"events": 99},
            {"events": 1001},
            {"events": True},
            {"csv_path": "relative.csv"},
            {"csv_sha256": "invalid"},
            {"command": "invalid"}
        ):
            with self.subTest(changes=changes):
                with self.assertRaises(ValueError):
                    validate_request({**self.request, **changes})

    def test_valid_statistics(self):
        result = validate_analysis(
            self.report, self.detector, self.request
        )
        self.assertTrue(result["passed"])

    def test_statistical_tampering(self):
        report = {**self.report, "mean_mev": 999.0}
        with self.assertRaises(ValueError):
            validate_analysis(report, self.detector, self.request)

    def test_histogram_tampering(self):
        report = copy.deepcopy(self.report)
        report["histogram"][15]["count"] = 49
        with self.assertRaises(ValueError):
            validate_analysis(report, self.detector, self.request)

    def test_default_catalog(self):
        catalog = self.engine.module_registry.catalog()
        self.assertEqual(catalog["module_count"], 5)
        self.assertEqual(catalog["task_count"], 15)

    def test_extended_catalog(self):
        enable_hep_with_root(self.engine)
        catalog = self.engine.module_registry.catalog()
        self.assertEqual(catalog["module_count"], 6)
        self.assertEqual(catalog["task_count"], 19)

        for task in (
            "pythia_pp_collision",
            "madgraph_ee_collision",
            "geant4_silicon_detector",
            "root_detector_analysis"
        ):
            self.assertIsNotNone(
                self.engine.module_registry.resolve(task)
            )

    def test_duplicate_activation(self):
        enable_hep_with_root(self.engine)
        with self.assertRaises(ValueError):
            enable_hep_with_root(self.engine)

    def test_invalid_input_blocks_execution(self):
        enable_hep_with_root(self.engine)
        with patch(ADAPTER) as adapter:
            record = self.execute({
                **self.request, "events": 1001
            })
        adapter.assert_not_called()
        self.assertEqual(record["status"], "error")

    def test_successful_archive(self):
        enable_hep_with_root(self.engine)

        with patch(ADAPTER, return_value=self.result):
            record = self.execute()

        self.assertEqual(record["status"], "success")
        self.assertTrue(record["validation"]["passed"])

        stored = self.memory.history()[0]

        self.assertEqual(stored["id"], record["memory_id"])
        self.assertEqual(stored["record"], {
            k: v for k, v in record.items() if k != "memory_id"
        })

    def test_changed_source(self):
        path = Path(self.request["csv_path"])
        path.write_text(path.read_text().replace("0.31", "0.32"))

        with self.assertRaises(ValueError):
            validate_root_result(self.request, self.result)

    def test_changed_root_artifact(self):
        Path(self.result["root_path"]).write_bytes(b"changed")

        with self.assertRaises(ValueError):
            validate_root_result(self.request, self.result)

    def test_changed_analysis(self):
        Path(self.result["analysis_path"]).write_text("{}")

        with self.assertRaises(ValueError):
            validate_root_result(self.request, self.result)

    def test_worker_source_mismatch(self):
        result = {**self.result, "worker_sha256": "0" * 64}

        with self.assertRaises(ValueError):
            validate_root_result(self.request, result)

    def test_adapter_failure(self):
        enable_hep_with_root(self.engine)

        with patch(ADAPTER, side_effect=RuntimeError("Failure")):
            record = self.execute()

        self.assertEqual(record["status"], "error")
        self.assertIn("memory_id", record)
