import copy
import json
import hashlib
import tempfile
import unittest

from pathlib import Path

from memory.performance_memory import PerformanceMemory
from memory.profile_importer import ProfileImporter
from memory.knowledge_retriever import KnowledgeRetriever
from validation.evidence_validator import EvidenceValidator


class TestEvidenceValidator(unittest.TestCase):

    def setUp(self):

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.root = Path(directory.name)

        results = (
            Path(__file__).resolve().parents[1]
            / "results"
        )

        benchmark = results / "benchmark_005.json"

        self.original = benchmark.read_bytes()

        self.source = self.root / "benchmark.json"
        self.source.write_bytes(self.original)

        self.payload = json.loads(self.original)

        self.memory = PerformanceMemory(
            db_path=self.root / "performance.db"
        )

        importer = ProfileImporter(
            memory=self.memory
        )

        importer.import_profile(
            results / "performance_profile_002.json",
            "device",
            self.source
        )

        config = self.payload["configuration"]

        retriever = KnowledgeRetriever(
            memory=self.memory
        )

        matches = retriever.find(
            task="ghz",
            qubits=20,
            shots=config["shots"],
            precision=config["precision"],
            profile_type="device"
        )

        self.assertEqual(len(matches), 1)

        self.knowledge = matches[0]

        self.validator = EvidenceValidator(
            benchmark_path=self.source
        )

    def candidate(self):

        return copy.deepcopy(self.knowledge)

    def benchmark_payload(self):

        return copy.deepcopy(self.payload)

    def row(self, payload):

        matches = [
            row for row in payload["results"]
            if row["task"] == "ghz"
            and row["qubits"] == 20
        ]

        self.assertEqual(len(matches), 1)

        return matches[0]

    def write_source(self, payload, knowledge):

        raw = json.dumps(payload).encode("utf-8")

        self.source.write_bytes(raw)

        # Update the expected hash intentionally.
        # Isolate numerical checks from hash checks.

        knowledge["benchmark_sha256"] = (
            hashlib.sha256(raw).hexdigest()
        )

    def assert_check_failed(self, knowledge, check):

        report = self.validator.validate(knowledge)

        self.assertIs(report["passed"], False)

        self.assertEqual(
            report.get("total_checks"), 12
        )

        self.assertIn(check, report["checks"])

        self.assertIs(
            report["checks"][check], False
        )

    def test_authentic_evidence(self):

        report = self.validator.validate(
            self.knowledge
        )

        self.assertIs(report["passed"], True)

        self.assertEqual(report["passed_checks"], 12)
        self.assertEqual(report["total_checks"], 12)

        self.assertTrue(
            all(report["checks"].values())
        )

        self.assertAlmostEqual(
            report["recomputed_gpu_speedup"],
            self.knowledge["entry"]["gpu_speedup"]
        )

    def test_benchmark_hash_mismatch(self):

        self.source.write_bytes(
            self.original + b" "
        )

        self.assert_check_failed(
            self.knowledge,
            "benchmark_hash"
        )

    def test_system_fingerprint_mismatch(self):

        for variant in (
            "before",
            "after",
            "unverified"
        ):

            with self.subTest(variant=variant):

                payload = self.benchmark_payload()
                knowledge = self.candidate()

                if variant == "before":

                    payload["system_fingerprint"][
                        "sha256"
                    ] = "0" * 64

                elif variant == "after":

                    payload["system_fingerprint_after"][
                        "sha256"
                    ] = "0" * 64

                else:

                    payload["fingerprint_verified"] = False

                self.write_source(payload, knowledge)

                self.assert_check_failed(
                    knowledge,
                    "system_fingerprint"
                )

    def test_configuration_mismatch(self):

        for field, value in (
            ("shots", self.knowledge["shots"] + 1),
            ("precision", "single")
        ):

            with self.subTest(field=field):

                knowledge = self.candidate()
                knowledge[field] = value

                self.assert_check_failed(
                    knowledge,
                    "configuration"
                )

    def test_sample_count_mismatch(self):

        payload = self.benchmark_payload()
        knowledge = self.candidate()

        payload["configuration"]["repetitions"] += 1

        self.write_source(payload, knowledge)

        self.assert_check_failed(
            knowledge,
            "sample_count"
        )

    def test_source_statistics_mismatch(self):

        for device in ("cpu", "gpu"):

            for field in (
                "median_s",
                "mean_s",
                "stdev_s",
                "cv_percent"
            ):

                with self.subTest(
                    device=device,
                    field=field
                ):

                    payload = self.benchmark_payload()
                    knowledge = self.candidate()

                    row = self.row(payload)

                    row[device][field] += 1.0

                    self.write_source(
                        payload, knowledge
                    )

                    self.assert_check_failed(
                        knowledge,
                        f"{device}_source_statistics"
                    )

    def test_profile_statistics_mismatch(self):

        for device in ("cpu", "gpu"):

            for field in (
                "median_s",
                "cv_percent"
            ):

                with self.subTest(
                    device=device,
                    field=field
                ):

                    knowledge = self.candidate()

                    knowledge["entry"][
                        f"{device}_{field}"
                    ] += 1.0

                    self.assert_check_failed(
                        knowledge,
                        f"{device}_profile_statistics"
                    )

    def test_median_speedup_mismatch(self):

        knowledge = self.candidate()

        knowledge["entry"]["gpu_speedup"] += 1.0

        self.assert_check_failed(
            knowledge,
            "median_speedup"
        )

        payload = self.benchmark_payload()
        knowledge = self.candidate()

        self.row(payload)["gpu_speedup"] += 1.0

        self.write_source(payload, knowledge)

        self.assert_check_failed(
            knowledge,
            "median_speedup"
        )

    def test_paired_speedup_mismatch(self):

        knowledge = self.candidate()

        knowledge["entry"]["paired_speedup"] += 1.0

        self.assert_check_failed(
            knowledge,
            "paired_speedup"
        )

        payload = self.benchmark_payload()
        knowledge = self.candidate()

        self.row(payload)["paired_speedup"] += 1.0

        self.write_source(payload, knowledge)

        self.assert_check_failed(
            knowledge,
            "paired_speedup"
        )

    def test_paired_wins_mismatch(self):

        for field in (
            "cpu_wins",
            "gpu_wins",
            "ties"
        ):

            with self.subTest(field=field):

                payload = self.benchmark_payload()
                knowledge = self.candidate()

                self.row(payload)[field] += 1

                self.write_source(
                    payload, knowledge
                )

                self.assert_check_failed(
                    knowledge,
                    "paired_wins"
                )

        self.source.write_bytes(self.original)

        for field in ("cpu_wins", "gpu_wins"):

            with self.subTest(profile_field=field):

                knowledge = self.candidate()

                knowledge["entry"][field] += 1

                self.assert_check_failed(
                    knowledge,
                    "paired_wins"
                )

    def test_cpu_threads_mismatch(self):

        knowledge = self.candidate()

        knowledge["entry"]["cpu_threads"] += 1

        self.assert_check_failed(
            knowledge,
            "cpu_threads"
        )

    def test_ambiguous_source_evidence(self):

        for variant in ("missing", "duplicate"):

            with self.subTest(variant=variant):

                payload = self.benchmark_payload()
                knowledge = self.candidate()

                row = self.row(payload)

                if variant == "missing":

                    payload["results"].remove(row)

                else:

                    payload["results"].append(
                        copy.deepcopy(row)
                    )

                self.write_source(
                    payload, knowledge
                )

                report = self.validator.validate(
                    knowledge
                )

                self.assertIs(
                    report["passed"], False
                )

                self.assertIn(
                    "Ambiguous source evidence",
                    report["error"]
                )

    def test_invalid_timing_samples(self):

        for value in (
            0,
            -1,
            True,
            None,
            "0.01",
            float("nan"),
            float("inf")
        ):

            with self.subTest(value=value):

                payload = self.benchmark_payload()
                knowledge = self.candidate()

                self.row(payload)["cpu"][
                    "samples_s"
                ][0] = value

                self.write_source(
                    payload, knowledge
                )

                report = self.validator.validate(
                    knowledge
                )

                self.assertIs(
                    report["passed"], False
                )

                self.assertIn(
                    "Invalid timing samples",
                    report["error"]
                )

        for samples in ([], [1.0]):

            with self.subTest(samples=samples):

                with self.assertRaisesRegex(
                    ValueError,
                    "Insufficient samples"
                ):

                    EvidenceValidator.summarize(
                        samples
                    )

    def test_unreadable_source(self):

        self.source.write_bytes(b"invalid json")

        report = self.validator.validate(
            self.knowledge
        )

        self.assertIs(report["passed"], False)
        self.assertIn("error", report)

        self.source.unlink()

        report = self.validator.validate(
            self.knowledge
        )

        self.assertIs(report["passed"], False)
        self.assertIn("error", report)

    def test_independent_statistical_calculation(self):

        summary = EvidenceValidator.summarize(
            [1.0, 2.0, 3.0]
        )

        self.assertAlmostEqual(
            summary["median_s"], 2.0
        )

        self.assertAlmostEqual(
            summary["mean_s"], 2.0
        )

        self.assertAlmostEqual(
            summary["stdev_s"], 1.0
        )

        self.assertAlmostEqual(
            summary["cv_percent"], 50.0
        )


if __name__ == "__main__":
    unittest.main()
