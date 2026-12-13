import json
import sqlite3
import tempfile
import unittest

from pathlib import Path

from memory.performance_memory import PerformanceMemory
from memory.profile_importer import ProfileImporter
from memory.knowledge_retriever import KnowledgeRetriever


class TestProfileImporter(unittest.TestCase):

    def setUp(self):

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.root = Path(directory.name)

        self.results = (
            Path(__file__).resolve().parents[1]
            / "results"
        )

        self.memory = PerformanceMemory(
            db_path=self.root / "performance.db"
        )

        self.importer = ProfileImporter(
            memory=self.memory
        )

        self.profile = (
            self.results
            / "performance_profile_002.json"
        )

        self.benchmark = (
            self.results
            / "benchmark_005.json"
        )

        self.payload = json.loads(
            self.profile.read_text()
        )

    def import_verified(self):

        return self.importer.import_profile(
            self.profile,
            "device",
            self.benchmark
        )

    def modified_profile(self):

        path = self.root / "modified_profile.json"

        path.write_text(
            json.dumps(self.payload),
            encoding="utf-8"
        )

        return path

    def assert_empty_memory(self):

        summary = self.memory.summary()

        self.assertEqual(summary["profiles"], 0)
        self.assertEqual(summary["entries"], 0)
        self.assertEqual(summary["integrity"], "ok")
        self.assertEqual(
            summary["foreign_key_errors"], 0
        )

    def test_verified_profile_import(self):

        result = self.import_verified()

        self.assertEqual(result["status"], "imported")
        self.assertEqual(result["entries_added"], 8)

        self.assertTrue(
            result["system_fingerprint_verified"]
        )

        self.assertTrue(
            result["benchmark_hash_verified"]
        )

        summary = self.memory.summary()

        self.assertEqual(summary["profiles"], 1)
        self.assertEqual(summary["entries"], 8)

    def test_historical_profile_imports(self):

        device = self.importer.import_profile(
            self.results
            / "performance_profile_001.json",
            "device"
        )

        cpu = self.importer.import_profile(
            self.results
            / "cpu_optimization_profile_001.json",
            "cpu_threads"
        )

        self.assertEqual(device["entries_added"], 12)
        self.assertEqual(cpu["entries_added"], 8)

        summary = self.memory.summary()

        self.assertEqual(summary["profiles"], 2)
        self.assertEqual(summary["entries"], 20)

    def test_idempotent_import(self):

        first = self.import_verified()
        initial = self.memory.summary()

        second = self.import_verified()

        self.assertEqual(
            second["status"], "already_imported"
        )

        self.assertEqual(
            second["profile_id"], first["profile_id"]
        )

        self.assertEqual(second["entries_added"], 0)
        self.assertEqual(self.memory.summary(), initial)

    def test_altered_benchmark_rejected(self):

        altered = self.root / "altered.json"

        altered.write_bytes(
            self.benchmark.read_bytes() + b" "
        )

        with self.assertRaisesRegex(
            ValueError, "Benchmark source hash mismatch"
        ):

            self.importer.import_profile(
                self.profile,
                "device",
                altered
            )

        self.assert_empty_memory()

    def test_missing_benchmark_rejected(self):

        with self.assertRaisesRegex(
            ValueError, "Benchmark source required"
        ):

            self.importer.import_profile(
                self.profile,
                "device"
            )

        self.assert_empty_memory()

    def test_invalid_fingerprint_rejected(self):

        self.payload[
            "system_fingerprint"
        ]["sha256"] = "0" * 64

        with self.assertRaisesRegex(
            ValueError, "Invalid system fingerprint"
        ):

            self.importer.import_profile(
                self.modified_profile(),
                "device",
                self.benchmark
            )

        self.assert_empty_memory()

    def test_unsupported_version_rejected(self):

        self.payload["profile_version"] = "99.0.0"

        with self.assertRaisesRegex(
            ValueError, "Unsupported profile format"
        ):

            self.importer.import_profile(
                self.modified_profile(),
                "device",
                self.benchmark
            )

        self.assert_empty_memory()

    def test_inconsistent_shots_rejected(self):

        self.payload["entries"][0]["shots"] = (
            self.payload["configuration"]["shots"] + 1
        )

        with self.assertRaisesRegex(
            ValueError, "Inconsistent shots"
        ):

            self.importer.import_profile(
                self.modified_profile(),
                "device",
                self.benchmark
            )

        self.assert_empty_memory()

    def test_invalid_precision_rejected(self):

        self.payload[
            "entries"
        ][0]["precision"] = "invalid"

        with self.assertRaisesRegex(
            ValueError, "Invalid precision"
        ):

            self.importer.import_profile(
                self.modified_profile(),
                "device",
                self.benchmark
            )

        self.assert_empty_memory()

    def test_transaction_rollback(self):

        # Force a database failure after the first
        # entry has been inserted.

        with self.memory.connect() as conn:

            conn.execute("""
                CREATE TRIGGER test_import_failure
                BEFORE INSERT ON performance_entries
                WHEN (
                    SELECT COUNT(*)
                    FROM performance_entries
                ) >= 1
                BEGIN
                    SELECT RAISE(
                        ABORT,
                        'Forced import failure'
                    );
                END
            """)

        with self.assertRaisesRegex(
            sqlite3.IntegrityError,
            "Forced import failure"
        ):

            self.import_verified()

        self.assert_empty_memory()

    def test_exact_knowledge_lookup(self):

        self.import_verified()

        retriever = KnowledgeRetriever(
            memory=self.memory
        )

        config = self.payload["configuration"]

        knowledge = retriever.find(
            task="ghz",
            qubits=20,
            shots=config["shots"],
            precision=config["precision"],
            profile_type="device"
        )

        self.assertEqual(len(knowledge), 1)

        self.assertEqual(
            knowledge[0]["profile_version"],
            "0.2.0"
        )

        self.assertEqual(
            knowledge[0]["benchmark_sha256"],
            self.payload["source_sha256"]
        )

        unknown = retriever.find(
            task="ghz",
            qubits=20,
            shots=config["shots"] + 1,
            precision=config["precision"],
            profile_type="device"
        )

        self.assertEqual(unknown, [])

    def test_invalid_qubit_types_rejected(self):

        for value in (True, False, 0, -1, 2.5, "20"):

            with self.subTest(qubits=value):

                self.payload["entries"][0]["qubits"] = (
                    value
                )

                with self.assertRaisesRegex(
                    ValueError, "Invalid qubits"
                ):

                    self.importer.import_profile(
                        self.modified_profile(),
                        "device",
                        self.benchmark
                    )

                self.assert_empty_memory()


if __name__ == "__main__":
    unittest.main()
