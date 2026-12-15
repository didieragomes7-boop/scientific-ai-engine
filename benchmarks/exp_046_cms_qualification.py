import json
import sqlite3
import tempfile

from pathlib import Path
from contextlib import closing
from datetime import datetime, timezone
from unittest.mock import patch

from core.engine import ScientificEngine
from memory.scientific_memory import ScientificMemory

from modules.particle_physics.cms_dimuon import (
    DATASET_SHA256, checksum
)

from modules.particle_physics.cms_integration import (
    enable_experimental_hep
)


def main():

    lab = Path.home() / "scientific-lab/logs"

    reference_path = (
        lab / "cms-stable-nkhxxf3_/stable_reconstruction.json"
    )

    assert checksum(reference_path) == (
        "1296c77921fb740d7819e29630af69696a58a8078f277429efacafe3985c01cd"
    )

    reference = json.loads(reference_path.read_text())

    source = lab / "exp046.wbSv1T/cms_dimuon.csv"

    request = {
        "dataset_path": str(source),
        "dataset_sha256": DATASET_SHA256
    }

    records = {}

    with tempfile.TemporaryDirectory(prefix="exp046-c-") as work:

        database = Path(work) / "qualification.db"
        memory = ScientificMemory(db_path=database)

        with patch("core.engine.ScientificMemory", return_value=memory):
            engine = ScientificEngine()

        enable_experimental_hep(engine)

        catalog = engine.module_registry.catalog()

        assert catalog["module_count"] == 6
        assert catalog["task_count"] == 20

        def execute(name, task, inputs):

            record = engine.execute(task, task_inputs=inputs)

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
                name, "| Time:", record["execution_time_s"],
                "| PASS", flush=True
            )

            return record["result"]

        first = execute(
            "cms_reference", "cms_dimuon_analysis", request
        )

        repeat = execute(
            "cms_repeat", "cms_dimuon_analysis", request
        )

        reconstruction = first["reconstruction"]

        for key, value in reconstruction.items():

            if key != "output_csv_path":
                assert reference[key] == value, key

                assert repeat["reconstruction"][key] == value, key

        assert reconstruction["reconstructed_events"] == 100000
        assert reconstruction["screening_passed_events"] == 99999
        assert reconstruction["flagged_event_count"] == 1

        assert reconstruction["flagged_events"][0]["row_id"] == 67658

        assert (
            first["root_analysis"]["histograms"]
            == repeat["root_analysis"]["histograms"]
        )

        print("CMS historical reproduction: PASS")
        print("Repeated CMS reconstruction: PASS")
        print("Four ROOT histograms: PASS")
        print("Flagged event preservation: PASS")

        geant4 = execute(
            "geant4_regression", "geant4_silicon_detector",
            {
                "events": 100,
                "energy_mev": 1000,
                "thickness_mm": 1,
                "seed": 42
            }
        )

        assert geant4["csv_sha256"] == (
            "7c5ce7e87c080c6a5be9382f52c53864fab9b47e6ab186bfa282f46b45be448b"
        )

        root = execute(
            "root_regression", "root_detector_analysis",
            {
                "csv_path": geant4["csv_path"],
                "csv_sha256": geant4["csv_sha256"],
                "events": geant4["event_count"]
            }
        )

        assert root["source_csv_sha256"] == geant4["csv_sha256"]

        pythia = execute(
            "pythia_regression", "pythia_pp_collision",
            {"events": 10, "energy_gev": 7000, "seed": 42}
        )

        assert [
            e["multiplicity"]
            for e in pythia["event_summaries"]
        ] == [79, 83, 98, 169, 115, 61, 169, 94, 129, 161]

        madgraph = execute(
            "madgraph_regression", "madgraph_ee_collision",
            {"events": 100, "energy_gev": 100, "seed": 42}
        )

        assert madgraph["cross_section_pb"] == 51.2417

        with closing(sqlite3.connect(database)) as conn:

            assert conn.execute(
                "PRAGMA integrity_check"
            ).fetchone() == ("ok",)

            assert conn.execute(
                "SELECT COUNT(*) FROM experiments"
            ).fetchone() == (6,)

    files = sorted(
        Path("modules/particle_physics").glob("*.py")
    ) + [
        Path("modules/particle_physics/geant4_native/CMakeLists.txt"),
        Path("modules/particle_physics/geant4_native/detector.cc"),
        Path("tests/test_cms_integration.py"),
        Path("benchmarks/exp_046_cms_qualification.py")
    ]

    report = {
        "experiment": "EXP 046-C",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "dataset_sha256": DATASET_SHA256,
        "unique_cms_input_rows": 100000,
        "cms_analysis_runs": 2,
        "cms_analyzed_row_instances": 200000,
        "flagged_rows_per_run": 1,
        "screened_rows_per_run": 99999,
        "verified_archives": 6,
        "extended_catalog_modules": 6,
        "extended_catalog_tasks": 20,
        "historical_reconstruction_reproduced": True,
        "repeated_analysis_reproduced": True,
        "root_histogram_cross_validation_passed": True,
        "flagged_event_preserved": True,
        "geant4_root_regression_passed": True,
        "pythia_regression_passed": True,
        "madgraph_regression_passed": True,
        "sqlite_integrity_passed": True,
        "precision_physics_measurement": False,
        "simulation_experiment_comparison_performed": False,
        "llm_execution_performed": False,
        "source_sha256": {
            str(path): checksum(path) for path in files
        },
        "records": records
    }

    path = Path("results/exp_046_cms_qualification.json")

    with path.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")

    print("Unique CMS input rows: 100000")
    print("CMS analysis row instances: 200000")
    print("Flagged events per run: 1")
    print("SQLite archives: 6/6")

    print("Scientific spectrum PNG:",
          first["artifacts"]["cms_mass_spectrum.png"]["path"])

    print("Scientific ROOT file:",
          first["artifacts"]["cms_dimuons.root"]["path"])

    print("Report SHA256:", checksum(path))
    print("Operational qualification: PASS")


if __name__ == "__main__":
    main()
