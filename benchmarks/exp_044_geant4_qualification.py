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
from modules.particle_physics.geant4_integration import enable_hep
from modules.particle_physics.geant4_data import read_detector_data


def main():

    reference = read_detector_data(
        Path.home() / "scientific-lab/logs/exp044.StxzkQ/events.csv",
        100
    )

    assert reference["csv_sha256"] == (
        "7c5ce7e87c080c6a5be9382f52c53864fab9b47e6ab186bfa282f46b45be448b"
    )

    records = {}

    with tempfile.TemporaryDirectory(prefix="exp044-c-") as work:

        database = Path(work) / "qualification.db"
        memory = ScientificMemory(db_path=database)

        with patch("core.engine.ScientificMemory", return_value=memory):
            engine = ScientificEngine()

        enable_hep(engine)

        jobs = []

        for name, count, seed in (
            ("reference_100", 100, 42),
            ("repeat_100", 100, 42),
            ("maximum_1000", 1000, 42),
            ("alternative_100", 100, 43)
        ):
            jobs.append((
                name, "geant4_silicon_detector",
                {
                    "events": count,
                    "energy_mev": 1000,
                    "thickness_mm": 1,
                    "seed": seed
                }
            ))

        jobs.extend([
            (
                "pythia_regression", "pythia_pp_collision",
                {"events": 10, "energy_gev": 7000, "seed": 42}
            ),
            (
                "madgraph_regression", "madgraph_ee_collision",
                {"events": 100, "energy_gev": 100, "seed": 42}
            )
        ])

        for name, task, request in jobs:

            record = engine.execute(task, task_inputs=request)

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

            print(
                name, "| Events:", request["events"],
                "| Time:", record["execution_time_s"],
                "| PASS", flush=True
            )

        first = records["reference_100"]["result"]
        repeat = records["repeat_100"]["result"]
        maximum = records["maximum_1000"]["result"]
        alternative = records["alternative_100"]["result"]

        assert first["events"] == reference["events"]
        assert first["csv_sha256"] == reference["csv_sha256"]
        assert first["events"] == repeat["events"]
        assert first["csv_sha256"] == repeat["csv_sha256"]
        assert first["events"] != alternative["events"]
        assert maximum["event_count"] == 1000

        prefix_match = first["events"] == maximum["events"][:100]

        pythia = records["pythia_regression"]["result"]

        assert [
            e["multiplicity"] for e in pythia["event_summaries"]
        ] == [79, 83, 98, 169, 115, 61, 169, 94, 129, 161]

        madgraph = records["madgraph_regression"]["result"]

        previous = json.loads(
            Path("results/exp_043_madgraph_qualification.json").read_text()
        )["records"]["madgraph_reference"]["result"]

        assert madgraph["events"] == previous["events"]
        assert madgraph["cross_section_pb"] == previous["cross_section_pb"]

        with closing(sqlite3.connect(database)) as conn:

            assert conn.execute(
                "PRAGMA integrity_check"
            ).fetchone() == ("ok",)

            assert conn.execute(
                "SELECT COUNT(*) FROM experiments"
            ).fetchone() == (6,)

    files = sorted(Path("modules/particle_physics").glob("*.py")) + [
        Path("modules/particle_physics/geant4_native/CMakeLists.txt"),
        Path("modules/particle_physics/geant4_native/detector.cc"),
        Path("tests/test_geant4_integration.py"),
        Path("benchmarks/exp_044_geant4_qualification.py")
    ]

    report = {
        "experiment": "EXP 044-C",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "geant4_generated_events": 1300,
        "pythia_regression_events": 10,
        "madgraph_regression_events": 100,
        "maximum_qualified_detector_events": 1000,
        "verified_archives": 6,
        "historical_csv_reproduced": True,
        "same_seed_csv_reproduced": True,
        "alternative_seed_difference_verified": True,
        "prefix_reproduction_passed": prefix_match,
        "pythia_regression_passed": True,
        "madgraph_regression_passed": True,
        "sqlite_integrity_passed": True,
        "extended_catalog_modules": 6,
        "extended_catalog_tasks": 18,
        "pipeline_interconnection_performed": False,
        "experimental_validation_performed": False,
        "llm_execution_performed": False,
        "source_sha256": {
            str(path): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in files
        },
        "records": records
    }

    path = Path("results/exp_044_geant4_qualification.json")

    with path.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")

    print("Geant4 events: 1300")
    print("Maximum qualified batch: 1000")
    print("Historical CSV reproduction: PASS")
    print("Same-seed reproduction: PASS")
    print("Alternative seed variation: PASS")
    print("Prefix reproduction:", prefix_match)
    print("Mean deposit for 1000 events:",
          maximum["statistics"]["mean_mev"], "MeV")
    print("PYTHIA regression: PASS")
    print("MadGraph regression: PASS")
    print("SQLite archives: 6/6")
    print("Report SHA256:", hashlib.sha256(path.read_bytes()).hexdigest())
    print("Operational qualification: PASS")


if __name__ == "__main__":
    main()
