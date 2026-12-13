import json
import hashlib
import tempfile
import unittest

from pathlib import Path
from unittest.mock import Mock

from memory.performance_memory import PerformanceMemory
from memory.knowledge_retriever import KnowledgeRetriever
from memory.compatibility_guard import CompatibilityGuard
from memory.admissibility_guard import AdmissibilityGuard
from memory.memory_advisor import MemoryAdvisor
from infrastructure.system_fingerprint import SystemFingerprint


class TestMemoryFreshness(unittest.TestCase):

    def setUp(self):

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        root = Path(directory.name)

        self.source = root / "benchmark.json"

        self.original = b'{"synthetic": true}'

        self.source.write_bytes(self.original)

        benchmark_hash = hashlib.sha256(
            self.original
        ).hexdigest()

        configuration = {
            "schema_version": "1.0",
            "gpu": [{
                "name": "Test GPU",
                "memory_mib": 8192,
                "driver": "Test driver"
            }]
        }

        fingerprint = {
            "configuration": configuration,
            "sha256": SystemFingerprint.digest(
                configuration
            )
        }

        self.memory = PerformanceMemory(
            db_path=root / "performance.db"
        )

        profile = {
            "status": "experimental",
            "source_benchmark": "benchmark.json",
            "source_sha256": benchmark_hash,
            "configuration": {
                "shots": 4096,
                "precision": "double"
            }
        }

        payload = json.dumps(profile)

        profile_hash = hashlib.sha256(
            payload.encode()
        ).hexdigest()

        entry = {
            "gpu_speedup": 3.0,
            "cpu_cv_percent": 5.0,
            "gpu_cv_percent": 6.0,
            "recommended_device": "GPU",
            "cpu_threads": 6
        }

        with self.memory.connect() as conn:

            cursor = conn.execute(
                """
                INSERT INTO performance_profiles (
                    profile_type,
                    profile_version,
                    source_sha256,
                    system_sha256,
                    imported_at,
                    payload
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    "device",
                    "0.2.0",
                    profile_hash,
                    fingerprint["sha256"],
                    "test",
                    payload
                )
            )

            self.profile_id = cursor.lastrowid

            conn.execute(
                """
                INSERT INTO performance_entries (
                    profile_id,
                    task,
                    qubits,
                    shots,
                    precision,
                    recommended_device,
                    recommended_threads,
                    reason,
                    payload
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    self.profile_id,
                    "ghz",
                    20,
                    4096,
                    "double",
                    "GPU",
                    None,
                    "Synthetic test profile",
                    json.dumps(entry)
                )
            )

        self.retriever = KnowledgeRetriever(
            memory=self.memory
        )

        guard = AdmissibilityGuard(
            compatibility_guard=CompatibilityGuard(
                fingerprint=fingerprint
            ),
            benchmark_path=self.source
        )

        # Synthetic fixture: isolate freshness and guards.
        # Full numerical evidence is verified separately.

        self.evidence = Mock()

        self.evidence.validate.return_value = {
            "passed": True,
            "passed_checks": 12,
            "total_checks": 12
        }

        self.advisor = MemoryAdvisor(
            retriever=self.retriever,
            guard=guard,
            evidence_validator=self.evidence
        )

    def advise(self):

        return self.advisor.advise(
            task="ghz",
            qubits=20,
            shots=4096,
            precision="double"
        )

    def assert_recommended(self):

        result = self.advise()

        self.assertEqual(
            result["status"], "recommended"
        )

        self.assertEqual(
            result["recommended_device"], "GPU"
        )

    def assert_abstained(self):

        result = self.advise()

        self.assertEqual(
            result["status"], "abstained"
        )

        self.assertIsNone(
            result["recommended_device"]
        )

    def test_fresh_evidence_validation(self):

        self.assert_recommended()
        self.assert_recommended()

        self.assertEqual(
            self.evidence.validate.call_count, 2
        )

    def test_deleted_knowledge(self):

        self.assert_recommended()

        with self.memory.connect() as conn:

            conn.execute(
                "DELETE FROM performance_profiles "
                "WHERE id = ?",
                (self.profile_id,)
            )

        self.assert_abstained()

        self.evidence.validate.assert_called_once()

    def test_modified_recommendation(self):

        self.assert_recommended()

        with self.memory.connect() as conn:

            conn.execute(
                "UPDATE performance_entries "
                "SET recommended_device = ? "
                "WHERE profile_id = ?",
                ("CPU", self.profile_id)
            )

        self.assert_abstained()

    def test_altered_and_restored_evidence(self):

        self.assert_recommended()

        self.source.write_bytes(
            self.original + b" "
        )

        self.assert_abstained()

        self.source.write_bytes(self.original)

        self.assert_recommended()

        self.assertEqual(
            self.evidence.validate.call_count, 2
        )

    def test_missing_evidence(self):

        self.assert_recommended()

        self.source.unlink()

        self.assert_abstained()

        self.evidence.validate.assert_called_once()

    def test_incompatible_system_fingerprint(self):

        self.assert_recommended()

        with self.memory.connect() as conn:

            conn.execute(
                "UPDATE performance_profiles "
                "SET system_sha256 = ? "
                "WHERE id = ?",
                ("0" * 64, self.profile_id)
            )

        self.assert_abstained()


if __name__ == "__main__":
    unittest.main()
