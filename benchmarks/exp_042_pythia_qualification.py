import json
import hashlib
import sqlite3
import tempfile

from pathlib import Path
from contextlib import closing
from datetime import datetime, timezone
from unittest.mock import patch

from core.engine import ScientificEngine
from memory.scientific_memory import ScientificMemory
from modules.particle_physics.integration import enable_pythia


def main():

    reference = [
        79, 83, 98, 169, 115,
        61, 169, 94, 129, 161
    ]

    cases = [
        ("reference_100", 100, 42),
        ("repeat_100", 100, 42),
        ("maximum_1000", 1000, 42),
        ("alternative_seed", 100, 43)
    ]

    records = {}

    with tempfile.TemporaryDirectory(prefix="exp042-c-") as work:

        database = Path(work) / "qualification.db"
        memory = ScientificMemory(db_path=database)

        with patch("core.engine.ScientificMemory", return_value=memory):
            engine = ScientificEngine()

        enable_pythia(engine)

        for name, events, seed in cases:

            record = engine.execute(
                "pythia_pp_collision",
                task_inputs={
                    "events": events,
                    "energy_gev": 7000,
                    "seed": seed
                }
            )

            assert record["status"] == "success", record
            assert record["validation"]["passed"] is True
            assert type(record.get("memory_id")) is int
            assert "memory_error" not in record

            stored = memory.history(limit=1)[0]

            assert stored["id"] == record["memory_id"]
            assert stored["record"] == {
                k: v for k, v in record.items() if k != "memory_id"
            }

            records[name] = record

            print(
                name,
                "| Events:", events,
                "| Time:", record["execution_time_s"],
                "| PASS"
            )

        def summaries(name):
            return records[name]["result"]["event_summaries"]

        first = summaries("reference_100")

        assert len(first) == 100
        assert [
            event["multiplicity"] for event in first[:10]
        ] == reference

        assert first == summaries("repeat_100")
        assert first == summaries("maximum_1000")[:100]
        assert first != summaries("alternative_seed")

        with closing(sqlite3.connect(database)) as conn:
            assert conn.execute(
                "PRAGMA integrity_check"
            ).fetchone() == ("ok",)

            assert conn.execute(
                "SELECT COUNT(*) FROM experiments"
            ).fetchone() == (4,)

    source_files = sorted(
        Path("modules/particle_physics").glob("*.py")
    ) + [
        Path("tests/test_pythia_integration.py"),
        Path(__file__)
    ]

    report = {
        "experiment": "EXP 042-C",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "instrument": "PYTHIA 8",
        "process": "pp_non_diffractive",
        "operational_runs": 4,
        "generated_events": 1300,
        "maximum_qualified_events_per_run": 1000,
        "verified_archives": 4,
        "reference_reproduction_passed": True,
        "same_seed_reproduction_passed": True,
        "prefix_reproduction_passed": True,
        "alternative_seed_difference_verified": True,
        "conservation_checks_passed": True,
        "sqlite_integrity_passed": True,
        "llm_execution_performed": False,
        "experimental_data_comparison_performed": False,
        "source_sha256": {
            str(path): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in source_files
        },
        "records": records
    }

    path = Path("results/exp_042_pythia_qualification.json")

    with path.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")

    print("Total generated events: 1300")
    print("Maximum qualified batch: 1000")
    print("Reference reproduction: PASS")
    print("Same-seed reproduction: PASS")
    print("Alternative seed: PASS")
    print("SQLite archives: 4/4")
    print("Report SHA256:", hashlib.sha256(path.read_bytes()).hexdigest())
    print("Operational qualification: PASS")


if __name__ == "__main__":
    main()
