import json
import math
import hashlib
import sqlite3
import tempfile

from pathlib import Path
from contextlib import closing
from datetime import datetime, timezone
from unittest.mock import patch

from core.engine import ScientificEngine
from memory.scientific_memory import ScientificMemory

from modules.particle_physics.root_integration import (
    enable_hep_with_root
)


def main():

    historical_path = Path(
        "results/exp_044_geant4_qualification.json"
    )

    assert hashlib.sha256(historical_path.read_bytes()).hexdigest() == (
        "972e52483d8319d8450928efa53d2919ad6c890be14b737a752435779172b4b1"
    )

    historical = json.loads(
        historical_path.read_text()
    )["records"]

    records = {}

    with tempfile.TemporaryDirectory(prefix="exp045-c-") as work:

        database = Path(work) / "qualification.db"
        memory = ScientificMemory(db_path=database)

        with patch("core.engine.ScientificMemory", return_value=memory):
            engine = ScientificEngine()

        enable_hep_with_root(engine)

        catalog = engine.module_registry.catalog()

        assert catalog["module_count"] == 6
        assert catalog["task_count"] == 19

        def execute(name, task, request):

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

            return record["result"]

        def analyze(name, source):

            result = execute(
                name, "root_detector_analysis", {
                    "csv_path": source["csv_path"],
                    "csv_sha256": source["csv_sha256"],
                    "events": source["event_count"]
                }
            )

            assert math.isclose(
                result["mean_mev"],
                source["statistics"]["mean_mev"],
                rel_tol=1e-10
            )

            return result

        analyze(
            "historical_100",
            historical["reference_100"]["result"]
        )

        first = analyze(
            "historical_1000",
            historical["maximum_1000"]["result"]
        )

        repeat = analyze(
            "repeat_1000",
            historical["maximum_1000"]["result"]
        )

        reference_path = (
            Path.home()
            / "scientific-lab/logs/exp045.LAmFmw/analysis.json"
        )

        assert hashlib.sha256(reference_path.read_bytes()).hexdigest() == (
            "0685341c42418fee5312c318070d1887c43724e2987b7bee11acd3eb3cc69fbf"
        )

        reference = json.loads(reference_path.read_text())

        assert first["histogram"] == reference["histogram"]
        assert first["histogram"] == repeat["histogram"]

        for key in (
            "mean_mev", "population_stddev_mev",
            "sample_stddev_mev", "median_mev",
            "minimum_mev", "maximum_mev", "total_mev"
        ):
            assert math.isclose(
                first[key], repeat[key],
                rel_tol=1e-10, abs_tol=1e-12
            )

        print("Historical histogram reproduction: PASS")
        print("Repeated analysis: PASS")

        print("=== LIVE GEANT4 TO ROOT PIPELINE ===")

        generated = execute(
            "live_geant4",
            "geant4_silicon_detector",
            {
                "events": 100,
                "energy_mev": 1000,
                "thickness_mm": 1,
                "seed": 44
            }
        )

        analyzed = analyze("live_root", generated)

        assert analyzed["source_csv_sha256"] == generated["csv_sha256"]
        assert analyzed["event_count"] == generated["event_count"]

        print("Live Geant4-to-ROOT transfer: PASS")

        pythia = execute(
            "pythia_regression",
            "pythia_pp_collision",
            {"events": 10, "energy_gev": 7000, "seed": 42}
        )

        assert [
            event["multiplicity"]
            for event in pythia["event_summaries"]
        ] == [79, 83, 98, 169, 115, 61, 169, 94, 129, 161]

        madgraph = execute(
            "madgraph_regression",
            "madgraph_ee_collision",
            {"events": 100, "energy_gev": 100, "seed": 42}
        )

        previous = historical["madgraph_regression"]["result"]

        assert madgraph["events"] == previous["events"]
        assert madgraph["cross_section_pb"] == previous["cross_section_pb"]

        with closing(sqlite3.connect(database)) as conn:

            assert conn.execute(
                "PRAGMA integrity_check"
            ).fetchone() == ("ok",)

            assert conn.execute(
                "SELECT COUNT(*) FROM experiments"
            ).fetchone() == (7,)

    files = sorted(
        Path("modules/particle_physics").glob("*.py")
    ) + [
        Path("modules/particle_physics/geant4_native/CMakeLists.txt"),
        Path("modules/particle_physics/geant4_native/detector.cc"),
        Path("tests/test_root_integration.py"),
        Path("benchmarks/exp_045_root_qualification.py")
    ]

    report = {
        "experiment": "EXP 045-C",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "root_analysis_runs": 4,
        "root_analyzed_event_instances": 2200,
        "root_artifacts_verified": 4,
        "maximum_qualified_analysis_events": 1000,
        "new_geant4_events": 100,
        "pythia_regression_events": 10,
        "madgraph_regression_events": 100,
        "verified_archives": 7,
        "historical_histogram_reproduced": True,
        "repeated_analysis_reproduced": True,
        "live_geant4_root_transfer_passed": True,
        "independent_statistics_verified": True,
        "independent_histogram_counts_verified": True,
        "pythia_regression_passed": True,
        "madgraph_regression_passed": True,
        "sqlite_integrity_passed": True,
        "extended_catalog_modules": 6,
        "extended_catalog_tasks": 19,
        "full_hep_pipeline_qualified": False,
        "llm_execution_performed": False,
        "experimental_validation_performed": False,
        "source_sha256": {
            str(path): hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
            for path in files
        },
        "records": records
    }

    path = Path("results/exp_045_root_qualification.json")

    with path.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")

    print("ROOT analysis runs: 4")
    print("Analyzed event instances: 2200")
    print("Verified ROOT artifacts: 4")
    print("Live Geant4-to-ROOT pipeline: PASS")
    print("PYTHIA regression: PASS")
    print("MadGraph regression: PASS")
    print("SQLite archives: 7/7")
    print("Report SHA256:", hashlib.sha256(path.read_bytes()).hexdigest())
    print("Operational qualification: PASS")


if __name__ == "__main__":
    main()
