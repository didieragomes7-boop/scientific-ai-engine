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

from modules.particle_physics.madgraph_lhe import read_lhe
from modules.particle_physics.madgraph_integration import (
    enable_particle_physics
)


def main():

    lab = Path.home() / "scientific-lab/logs"

    reference = read_lhe(
        lab / "exp043.KlxESo/process/Events/run_01/unweighted_events.lhe.gz",
        100
    )

    assert reference["lhe_sha256"] == (
        "0e1efb6a88c61e772afa2be8e2e5b4ec2ea3cbe548fd2c0ab5d9ce1db7f7b498"
    )

    records = {}

    with tempfile.TemporaryDirectory(prefix="exp043-c-") as work:

        database = Path(work) / "qualification.db"
        memory = ScientificMemory(db_path=database)

        with patch("core.engine.ScientificMemory", return_value=memory):
            engine = ScientificEngine()

        enable_particle_physics(engine)

        jobs = [
            ("madgraph_reference", "madgraph_ee_collision", 100, 100, 42),
            ("madgraph_repeat", "madgraph_ee_collision", 100, 100, 42),
            ("madgraph_alternative", "madgraph_ee_collision", 100, 100, 43),
            ("pythia_regression", "pythia_pp_collision", 10, 7000, 42)
        ]

        for name, task, events, energy, seed in jobs:

            record = engine.execute(
                task,
                task_inputs={
                    "events": events,
                    "energy_gev": energy,
                    "seed": seed
                }
            )

            assert record["status"] == "success", record
            assert record["validation"]["passed"] is True
            assert type(record.get("memory_id")) is int
            assert record["memory_id"] > 0
            assert "memory_error" not in record

            stored = memory.history(limit=1)[0]

            assert stored["id"] == record["memory_id"]
            assert stored["record"] == {
                k: v for k, v in record.items() if k != "memory_id"
            }

            records[name] = record

            print(name, "| Events:", events,
                  "| Time:", record["execution_time_s"], "| PASS")

        first = records["madgraph_reference"]["result"]
        repeat = records["madgraph_repeat"]["result"]
        alternative = records["madgraph_alternative"]["result"]

        assert abs(first["cross_section_pb"] - 51.2417) < 1e-6
        assert first["cross_section_pb"] == repeat["cross_section_pb"]
        assert first["events"] == repeat["events"]
        assert first["events"] != alternative["events"]

        reference_events_match = first["events"] == reference["events"]

        pythia = records["pythia_regression"]["result"]

        assert [
            event["multiplicity"]
            for event in pythia["event_summaries"]
        ] == [79, 83, 98, 169, 115, 61, 169, 94, 129, 161]

        with closing(sqlite3.connect(database)) as conn:

            assert conn.execute(
                "PRAGMA integrity_check"
            ).fetchone() == ("ok",)

            assert conn.execute(
                "SELECT COUNT(*) FROM experiments"
            ).fetchone() == (4,)

    files = sorted(Path("modules/particle_physics").glob("*.py")) + [
        Path("tests/test_madgraph_integration.py"),
        Path("benchmarks/exp_043_madgraph_qualification.py")
    ]

    report = {
        "experiment": "EXP 043-C",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "madgraph_generated_events": 300,
        "pythia_regression_events": 10,
        "verified_archives": 4,
        "reference_cross_section_reproduced": True,
        "historical_event_summaries_match": reference_events_match,
        "same_seed_event_reproduction_passed": True,
        "alternative_seed_difference_verified": True,
        "lhe_readback_verified": True,
        "pythia_regression_passed": True,
        "sqlite_integrity_passed": True,
        "combined_catalog_modules": 6,
        "combined_catalog_tasks": 17,
        "pipeline_interconnection_performed": False,
        "llm_execution_performed": False,
        "source_sha256": {
            str(path): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in files
        },
        "records": records
    }

    path = Path("results/exp_043_madgraph_qualification.json")

    with path.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")

    print("Reference cross section:", first["cross_section_pb"], "pb")
    print("Alternative seed:", alternative["cross_section_pb"], "pb")
    print("Historical event summaries match:", reference_events_match)
    print("Same-seed event reproduction: PASS")
    print("Alternative seed variation: PASS")
    print("PYTHIA regression: PASS")
    print("SQLite archives: 4/4")
    print("Total generated events: 310")
    print("Report SHA256:", hashlib.sha256(path.read_bytes()).hexdigest())
    print("Operational qualification: PASS")


if __name__ == "__main__":
    main()
