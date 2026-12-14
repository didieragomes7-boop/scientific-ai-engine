import copy
import gzip
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from core.engine import ScientificEngine
from memory.scientific_memory import ScientificMemory

from modules.particle_physics.madgraph_adapter import (
    validate_request, MADGRAPH_COMMIT
)
from modules.particle_physics.madgraph_lhe import read_lhe
from modules.particle_physics.madgraph_integration import (
    enable_particle_physics,
    validate_madgraph_result
)


REQUEST = {"events": 100, "energy_gev": 100, "seed": 42}

ADAPTER = (
    "modules.particle_physics.madgraph_integration.run_madgraph"
)

EVENT = """<event>
4 1 1.0 100.0 0.007 0.118
11 -1 0 0 0 0 0 0 50 50 0 0 9
-11 -1 0 0 0 0 0 0 -50 50 0 0 9
13 1 1 2 0 0 50 0 0 50 0 0 9
-13 1 1 2 0 0 -50 0 0 50 0 0 9
</event>
"""


class TestMadGraph(unittest.TestCase):

    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)

        self.path = Path(work.name) / "events.lhe.gz"
        self.write_lhe()

        self.memory = ScientificMemory(
            db_path=Path(work.name) / "test.db"
        )

        with patch("core.engine.ScientificMemory",
                   return_value=self.memory):
            self.engine = ScientificEngine()

        self.result = {
            "instrument": "MadGraph5_aMC@NLO",
            "instrument_commit": MADGRAPH_COMMIT,
            "process": "ee_to_mumu",
            "request": dict(REQUEST),
            "lhe_path": str(self.path),
            **read_lhe(self.path, 100)
        }

    def write_lhe(self, event=EVENT, count=100, sigma="51.0"):
        content = (
            '<LesHouchesEvents version="1.0">\n'
            '<init>\n'
            '11 -11 50 50 0 0 0 0 3 1\n'
            f'{sigma} 0.2 1.0 1\n'
            '</init>\n'
            + event * count
            + '</LesHouchesEvents>'
        )

        with gzip.open(self.path, "wt") as stream:
            stream.write(content)

    def execute(self, request=REQUEST):
        return self.engine.execute(
            "madgraph_ee_collision",
            task_inputs=request
        )

    def test_valid_request(self):
        self.assertEqual(validate_request(REQUEST), REQUEST)

    def test_invalid_requests(self):
        for key, value in (
            ("events", 101), ("events", True),
            ("energy_gev", 7000), ("seed", 0),
            ("seed", 10001)
        ):
            with self.subTest(key=key, value=value):
                with self.assertRaises(ValueError):
                    validate_request({**REQUEST, key: value})

    def test_lhe_valid(self):
        self.assertEqual(read_lhe(self.path, 100)["event_count"], 100)

    def test_lhe_event_count(self):
        self.write_lhe(count=99)
        with self.assertRaises(ValueError):
            read_lhe(self.path, 100)

    def test_lhe_particle_identity(self):
        self.write_lhe(EVENT.replace("13 1 1 2", "15 1 1 2"))
        with self.assertRaises(ValueError):
            read_lhe(self.path, 100)

    def test_lhe_momentum_failure(self):
        self.write_lhe(EVENT.replace(
            "50 0 0 50 0 0 9", "49 0 0 50 0 0 9", 1
        ))
        with self.assertRaises(ValueError):
            read_lhe(self.path, 100)

    def test_lhe_invalid_cross_section(self):
        self.write_lhe(sigma="nan")
        with self.assertRaises(ValueError):
            read_lhe(self.path, 100)

    def test_default_catalog(self):
        catalog = self.engine.module_registry.catalog()
        self.assertEqual(catalog["module_count"], 5)
        self.assertEqual(catalog["task_count"], 15)

    def test_combined_activation(self):
        enable_particle_physics(self.engine)
        catalog = self.engine.module_registry.catalog()
        self.assertEqual(catalog["module_count"], 6)
        self.assertEqual(catalog["task_count"], 17)

        for task in ("pythia_pp_collision", "madgraph_ee_collision"):
            self.assertIsNotNone(
                self.engine.module_registry.resolve(task)
            )

    def test_duplicate_activation(self):
        enable_particle_physics(self.engine)
        with self.assertRaises(ValueError):
            enable_particle_physics(self.engine)

    def test_invalid_request_blocks_adapter(self):
        enable_particle_physics(self.engine)

        with patch(ADAPTER) as adapter:
            record = self.execute({**REQUEST, "events": 101})

        adapter.assert_not_called()
        self.assertEqual(record["status"], "error")

    def test_result_tampering(self):
        result = copy.deepcopy(self.result)
        result["cross_section_pb"] = 999.0

        with self.assertRaises(ValueError):
            validate_madgraph_result(REQUEST, result)

    def test_digest_mismatch(self):
        result = copy.deepcopy(self.result)
        result["lhe_sha256"] = "0" * 64

        with self.assertRaises(ValueError):
            validate_madgraph_result(REQUEST, result)

    def test_successful_archive(self):
        enable_particle_physics(self.engine)

        with patch(ADAPTER, return_value=self.result):
            record = self.execute()

        self.assertEqual(record["status"], "success")
        self.assertTrue(record["validation"]["passed"])

        stored = self.memory.history()[0]

        self.assertEqual(stored["id"], record["memory_id"])
        self.assertEqual(stored["record"], {
            k: v for k, v in record.items() if k != "memory_id"
        })

    def test_adapter_failure(self):
        enable_particle_physics(self.engine)

        with patch(ADAPTER, side_effect=RuntimeError("Failure")):
            record = self.execute()

        self.assertEqual(record["status"], "error")
        self.assertIn("memory_id", record)
