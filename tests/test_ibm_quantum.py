import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from core.engine import ScientificEngine
from memory.scientific_memory import ScientificMemory

from modules.particle_physics.cms_integration import (
    enable_experimental_hep
)

from modules.ibm_quantum.contract import (
    analyze_counts, validate_request
)

from modules.ibm_quantum.integration import (
    enable_ibm_quantum, compare_remote
)


COUNTS = {
    "Z": {"00": 483, "01": 20, "10": 27, "11": 494},
    "X": {"00": 478, "01": 20, "10": 18, "11": 508}
}

REQUEST = {
    "evidence_path": "/tmp/bell_result.json",
    "evidence_sha256": "a" * 64
}

ADAPTER = "modules.ibm_quantum.integration.run_ibm"


class TestIBMQuantum(unittest.TestCase):

    def setUp(self):

        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)

        memory = ScientificMemory(
            db_path=Path(work.name) / "test.db"
        )

        with patch("core.engine.ScientificMemory",
                   return_value=memory):
            self.engine = ScientificEngine()

    def test_observed_witness(self):

        result = analyze_counts(COUNTS)

        self.assertEqual(
            result["correlation_sum"], 1.833984375
        )

        self.assertAlmostEqual(
            result["statistical_lower_bound_95"],
            1.725808226087357
        )

        self.assertTrue(
            result["entanglement_witness_detected"]
        )

    def test_ideal_bell_state(self):

        ideal = {"00": 512, "01": 0, "10": 0, "11": 512}

        result = analyze_counts({"Z": ideal, "X": ideal})

        self.assertEqual(result["correlation_sum"], 2.0)

    def test_classical_mixture(self):

        correlated = {
            "00": 512, "01": 0, "10": 0, "11": 512
        }

        uniform = {
            "00": 256, "01": 256, "10": 256, "11": 256
        }

        result = analyze_counts({
            "Z": correlated, "X": uniform
        })

        self.assertEqual(result["correlation_sum"], 1.0)

        self.assertFalse(
            result["entanglement_witness_detected"]
        )

    def test_invalid_shots(self):

        bad = {**COUNTS["Z"], "00": 482}

        with self.assertRaises(ValueError):
            analyze_counts({**COUNTS, "Z": bad})

    def test_invalid_count_types(self):

        for value in (-1, True, 483.0):

            bad = {**COUNTS["Z"], "00": value}

            with self.assertRaises(ValueError):
                analyze_counts({**COUNTS, "Z": bad})

    def test_missing_basis(self):

        with self.assertRaises(ValueError):
            analyze_counts({"Z": COUNTS["Z"]})

    def test_valid_request(self):

        self.assertEqual(
            validate_request(REQUEST), REQUEST
        )

    def test_invalid_requests(self):

        for changes in (
            {"evidence_path": "relative.json"},
            {"evidence_sha256": "invalid"},
            {"submit": True}
        ):

            with self.assertRaises(ValueError):
                validate_request({**REQUEST, **changes})

    def test_remote_comparison(self):

        report = {
            "job_id": "synthetic-test",
            "backend": "ibm_fez",
            "backend_qubits": 156,
            "measurements": {
                basis: {"counts": counts}
                for basis, counts in COUNTS.items()
            }
        }

        remote = {
            "job_id": "synthetic-test",
            "backend": "ibm_fez",
            "backend_qubits": 156,
            "status": "DONE",
            "counts": COUNTS
        }

        self.assertEqual(
            compare_remote(report, remote),
            analyze_counts(COUNTS)
        )

        with self.assertRaises(ValueError):
            compare_remote(
                report, {**remote, "backend": "ibm_kingston"}
            )

        with self.assertRaises(ValueError):
            compare_remote(
                report, {**remote, "status": "QUEUED"}
            )

    def test_remote_count_tampering(self):

        report = {
            "job_id": "synthetic-test",
            "backend": "ibm_fez",
            "backend_qubits": 156,
            "measurements": {
                basis: {"counts": counts}
                for basis, counts in COUNTS.items()
            }
        }

        remote = {
            "job_id": "synthetic-test",
            "backend": "ibm_fez",
            "backend_qubits": 156,
            "status": "DONE",
            "counts": {
                **COUNTS,
                "Z": {
                    "00": 484, "01": 19,
                    "10": 27, "11": 494
                }
            }
        }

        with self.assertRaises(ValueError):
            compare_remote(report, remote)

    def test_default_catalog(self):

        catalog = self.engine.module_registry.catalog()

        self.assertEqual(catalog["module_count"], 5)
        self.assertEqual(catalog["task_count"], 15)

    def test_extended_catalog(self):

        enable_experimental_hep(self.engine)
        enable_ibm_quantum(self.engine)

        catalog = self.engine.module_registry.catalog()

        self.assertEqual(catalog["module_count"], 7)
        self.assertEqual(catalog["task_count"], 21)

    def test_duplicate_activation(self):

        enable_ibm_quantum(self.engine)

        with self.assertRaises(ValueError):
            enable_ibm_quantum(self.engine)

    def test_invalid_request_blocks_execution(self):

        enable_ibm_quantum(self.engine)

        with patch(ADAPTER) as adapter:

            record = self.engine.execute(
                "ibm_bell_job_analysis",
                task_inputs={
                    **REQUEST, "evidence_sha256": "invalid"
                }
            )

        adapter.assert_not_called()

        self.assertEqual(record["status"], "error")

    def test_adapter_failure(self):

        enable_ibm_quantum(self.engine)

        with patch(ADAPTER, side_effect=RuntimeError("Failure")):

            record = self.engine.execute(
                "ibm_bell_job_analysis",
                task_inputs=REQUEST
            )

        self.assertEqual(record["status"], "error")
        self.assertIn("memory_id", record)
