import os
import json
import math
import hashlib
import sqlite3
import tempfile
import subprocess

from pathlib import Path
from contextlib import closing
from datetime import datetime, timezone
from unittest.mock import patch
from time import perf_counter


COMMIT = "4751eaf19ff5a2f656728bbf56110708ef474096"

LAB = Path.home() / "scientific-lab/logs"

AUDIT = LAB / "point-zero-audit.3MxqU6/point_zero_audit.json"

AUDIT_HASH = (
    "ec7c93a13a4ccc5d573a3081594528cd5603d8e7d5b79946069bb27da1178d9d"
)


def checksum(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text())


def production_snapshot():

    snapshot = {}

    for name in (
        "memory/scientific_memory.db",
        "memory/performance_memory.db",
        "knowledge/scientific_knowledge.db"
    ):

        for suffix in ("", "-wal", "-shm", "-journal"):

            path = Path(name + suffix)

            snapshot[str(path)] = (
                checksum(path) if path.is_file() else None
            )

    return snapshot


def verify_sources(audit):

    tracked = {
        os.fsdecode(name)
        for name in subprocess.check_output(
            ["git", "ls-files", "-z"]
        ).split(b"\x00")
        if name
    }

    assert len(tracked) == 304
    assert tracked == set(audit["source_sha256"])

    for name, digest in audit["source_sha256"].items():
        assert checksum(name) == digest, name


def write_json(path, data):

    with Path(path).open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write("\n")


def main():

    start = perf_counter()

    assert checksum(AUDIT) == AUDIT_HASH

    audit = read_json(AUDIT)

    assert audit["qualified_commit"] == COMMIT
    assert audit["source_integrity_passed"] is True

    verify_sources(audit)

    before = production_snapshot()

    assert before == audit["production_memory_snapshot"], (
        "Production memory differs from audit baseline"
    )

    print("Audit baseline: PASS")
    print("Source manifest: PASS")
    print("Production memory baseline: PASS")

    from core.engine import ScientificEngine
    from memory.scientific_memory import ScientificMemory

    from modules.particle_physics.cms_integration import (
        enable_experimental_hep
    )

    from modules.ibm_quantum.integration import (
        enable_ibm_quantum
    )

    from modules.particle_physics.cms_dimuon import (
        DATASET_SHA256
    )

    historical_root = read_json(
        "results/exp_045_root_qualification.json"
    )["records"]

    historical_cms = read_json(
        "results/exp_046_cms_qualification.json"
    )["records"]

    historical_ibm = read_json(
        "results/exp_047_ibm_qualification.json"
    )

    records = {}
    summaries = []
    covered_tasks = set()

    with tempfile.TemporaryDirectory(
        prefix="point-zero-instruments-"
    ) as work:

        database = Path(work) / "qualification.db"

        memory = ScientificMemory(db_path=database)

        with patch(
            "core.engine.ScientificMemory",
            return_value=memory
        ):
            engine = ScientificEngine()

        enable_experimental_hep(engine)
        enable_ibm_quantum(engine)

        catalog = engine.module_registry.catalog()

        normalized_catalog = json.loads(
            json.dumps(catalog, allow_nan=False)
        )

        assert normalized_catalog == audit["extended_catalog"], (
            "Scientific catalog content mismatch"
        )

        print("Normalized catalog comparison: PASS")
        assert catalog["module_count"] == 7
        assert catalog["task_count"] == 21

        print("Unified engine: 7 modules / 21 tasks")

        def execute(name, task, validation_required=True, **kwargs):

            assert name not in records

            record = engine.execute(task, **kwargs)

            if record["status"] != "success":

                print("FAILED:", name)
                print("Reason:", record.get("message", "Validation failed"))

                raise RuntimeError(
                    f"Scientific qualification failed: {name}"
                )

            if validation_required:
                assert record["validation"]["passed"] is True

            assert type(record.get("memory_id")) is int
            assert record["memory_id"] > 0
            assert "memory_error" not in record

            stored = memory.history(limit=1)[0]

            assert stored["id"] == record["memory_id"]

            assert stored["record"] == {
                k: v for k, v in record.items()
                if k != "memory_id"
            }

            records[name] = record
            covered_tasks.add(task)

            summaries.append({
                "case": name,
                "task": task,
                "status": record["status"],
                "execution_time_s": record["execution_time_s"],
                "scientific_validation_passed": (
                    record["validation"]["passed"]
                    if validation_required else None
                ),
                "archive_verified": True
            })

            print(
                name,
                "| Time:", record["execution_time_s"],
                "| PASS", flush=True
            )

            return record["result"]

        def scientific(task, inputs):

            return execute(
                task, task, task_inputs=inputs
            )

        print("\n=== INFRASTRUCTURE ===")

        execute(
            "resource_scan",
            "resource_scan",
            validation_required=False
        )

        print("\n=== QUANTUM CPU AND GPU ===")

        quantum_cases = [
            ("bell_cpu", "bell_state", "CPU", 2, 1024),
            ("superposition_cpu", "superposition", "CPU", 2, 1024),
            ("ghz_cpu", "ghz", "CPU", 3, 1024),
            ("rotation_cpu", "rotation", "CPU", 1, 1024),
            ("bell_gpu", "bell_state", "GPU", 2, 1024),
            ("ghz_gpu_20", "ghz", "GPU", 20, 4096)
        ]

        simulated_shots = 0

        for name, task, device, qubits, shots in quantum_cases:

            execute(
                name,
                task,
                device=device,
                qubits=qubits,
                shots=shots
            )

            assert records[name]["selected_device"] == device

            simulated_shots += shots

        assert simulated_shots == 9216

        print("\n=== NUMPY / SCIPY / SYMPY ===")

        matrix = scientific("matrix_multiply", {
            "a": [[1, 2], [3, 4]],
            "b": [[5, 6], [7, 8]]
        })

        assert matrix["matrix"] == [
            [19, 22], [43, 50]
        ]

        solution = scientific("linear_solve", {
            "a": [[2, 1], [1, 3]],
            "b": [5, 10]
        })

        assert all(
            math.isclose(a, b, abs_tol=1e-12)
            for a, b in zip(solution["solution"], [1, 3])
        )

        integral = scientific("polynomial_integrate", {
            "coefficients": [0, 0, 1],
            "lower": 0,
            "upper": 3
        })

        assert math.isclose(integral["integral"], 9)

        derivative = scientific("symbolic_differentiate", {
            "coefficients": [1, 2, 3]
        })

        assert derivative["coefficients"] == [
            [2, 1], [6, 1]
        ]

        primitive = scientific("symbolic_integrate", {
            "coefficients": [0, 1]
        })

        assert primitive["coefficients"] == [
            [0, 1], [0, 1], [1, 2]
        ]

        simplified = scientific("symbolic_simplify", {
            "terms": [[2, 2], [3, 2], [1, 0]]
        })

        assert simplified["coefficients"] == [
            [1, 1], [0, 1], [5, 1]
        ]

        solved = scientific("symbolic_solve", {
            "coefficients": [-4, 0, 1]
        })

        assert solved["root_expressions"] == ["-2", "2"]

        stats = scientific("descriptive_statistics", {
            "values": [1, 2, 3, 4, 5]
        })

        assert stats["statistics"]["mean"] == 3.0

        regression = scientific("linear_regression", {
            "x": [1, 2, 3, 4],
            "y": [3, 5, 7, 9]
        })

        assert math.isclose(
            regression["metrics"]["slope"], 2.0
        )

        assert math.isclose(
            regression["metrics"]["intercept"], 1.0
        )

        print("\n=== PYTHIA 8 ===")

        pythia = scientific("pythia_pp_collision", {
            "events": 10,
            "energy_gev": 7000,
            "seed": 42
        })

        assert [
            event["multiplicity"]
            for event in pythia["event_summaries"]
        ] == [79, 83, 98, 169, 115, 61, 169, 94, 129, 161]

        print("\n=== MADGRAPH5 ===")

        madgraph = scientific("madgraph_ee_collision", {
            "events": 100,
            "energy_gev": 100,
            "seed": 42
        })

        prior = historical_root["madgraph_regression"]["result"]

        assert madgraph["events"] == prior["events"]

        assert madgraph["cross_section_pb"] == (
            prior["cross_section_pb"]
        )

        print("\n=== GEANT4 ===")

        geant4 = scientific("geant4_silicon_detector", {
            "events": 100,
            "energy_mev": 1000,
            "thickness_mm": 1,
            "seed": 42
        })

        assert geant4["csv_sha256"] == (
            "7c5ce7e87c080c6a5be9382f52c53864fab9b47e6ab186bfa282f46b45be448b"
        )

        print("\n=== GEANT4 TO ROOT ===")

        root = scientific("root_detector_analysis", {
            "csv_path": geant4["csv_path"],
            "csv_sha256": geant4["csv_sha256"],
            "events": geant4["event_count"]
        })

        assert root["source_csv_sha256"] == geant4["csv_sha256"]

        assert root["histogram"] == (
            historical_root["historical_100"]["result"]["histogram"]
        )

        print("Geant4-to-ROOT provenance: PASS")

        print("\n=== CERN OPEN DATA ===")

        cms = scientific("cms_dimuon_analysis", {
            "dataset_path": str(
                LAB / "exp046.wbSv1T/cms_dimuon.csv"
            ),
            "dataset_sha256": DATASET_SHA256
        })

        prior = historical_cms["cms_reference"]["result"]

        reconstruction = cms["reconstruction"]

        for key, value in reconstruction.items():

            if key != "output_csv_path":
                assert value == prior["reconstruction"][key], key

        assert cms["root_analysis"]["histograms"] == (
            prior["root_analysis"]["histograms"]
        )

        assert reconstruction["input_events"] == 100000
        assert reconstruction["screening_passed_events"] == 99999
        assert reconstruction["flagged_event_count"] == 1

        print("CMS reconstruction reproduction: PASS")

        print("\n=== IBM QUANTUM READ-ONLY ===")

        ibm = scientific("ibm_bell_job_analysis", {
            "evidence_path": str(
                LAB / "exp047-b-bell/bell_result.json"
            ),
            "evidence_sha256": (
                "3b2474d3dc0e3c3529e4813eacac9ee538b4e6ca3b3c22accf26b1c72df8041f"
            )
        })

        assert ibm["analysis"] == historical_ibm["analysis"]

        assert ibm["analysis"]["total_shots"] == 2048

        assert ibm["analysis"]["entanglement_witness_detected"] is True

        assert ibm["new_qpu_jobs_submitted"] == 0

        print("IBM historical physical results: PASS")
        print("New QPU jobs submitted: 0")

        print("\n=== SCIENTIFIC MEMORY AUDIT ===")

        assert len(records) == 22

        history = engine.execute("history")

        assert history["status"] == "success"
        assert history["result"] == memory.history()

        covered_tasks.add("history")

        expected_tasks = {
            "resource_scan", "history",
            "bell_state", "superposition", "ghz", "rotation",
            "matrix_multiply", "linear_solve",
            "polynomial_integrate", "symbolic_differentiate",
            "symbolic_integrate", "symbolic_simplify",
            "symbolic_solve", "descriptive_statistics",
            "linear_regression",
            "pythia_pp_collision", "madgraph_ee_collision",
            "geant4_silicon_detector", "root_detector_analysis",
            "cms_dimuon_analysis", "ibm_bell_job_analysis"
        }

        assert covered_tasks == expected_tasks

        archived = memory.history(limit=22)

        assert len(archived) == 22

        indexed = {
            entry["id"]: entry["record"]
            for entry in archived
        }

        for record in records.values():

            assert indexed[record["memory_id"]] == {
                k: v for k, v in record.items()
                if k != "memory_id"
            }

        with closing(sqlite3.connect(database)) as conn:

            assert conn.execute(
                "PRAGMA integrity_check"
            ).fetchone() == ("ok",)

            assert conn.execute(
                "SELECT COUNT(*) FROM experiments"
            ).fetchone() == (22,)

        private_work = Path(tempfile.mkdtemp(
            prefix="point-zero-operational-", dir=LAB
        ))

        private_path = private_work / "instrument_records.json"

        write_json(private_path, {
            "experiment": "EXP 048-B",
            "records": records,
            "history_retrieval_verified": True
        })

    print("Scientific tasks covered: 21/21")
    print("Scientific archives: 22/22")
    print("SQLite integrity: PASS")

    assert production_snapshot() == before

    verify_sources(audit)

    print("Production memory: PRESERVED")
    print("Historical sources: PRESERVED")

    report = {
        "experiment": "EXP 048-B",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "qualified_commit": COMMIT,
        "audit_sha256": AUDIT_HASH,
        "instrument_families_and_sources": [
            "Qiskit Aer CPU/GPU", "NumPy", "SciPy", "SymPy",
            "PYTHIA 8", "MadGraph5", "Geant4", "ROOT",
            "CERN Open Data", "IBM Quantum"
        ],
        "instrument_count": 10,
        "modules": 7,
        "registered_tasks": 21,
        "covered_tasks": sorted(covered_tasks),
        "engine_calls": 23,
        "scientifically_validated_runs": 21,
        "verified_archives": 22,
        "simulated_shots": simulated_shots,
        "historical_physical_shots_verified": 2048,
        "pythia_events": 10,
        "madgraph_events": 100,
        "geant4_events": 100,
        "root_detector_event_instances": 100,
        "cms_rows_analyzed": 100000,
        "cms_flagged_rows": 1,
        "new_qpu_jobs_submitted": 0,
        "single_engine_instance": True,
        "all_registered_tasks_covered": True,
        "geant4_root_transfer_verified": True,
        "cms_historical_reproduction_passed": True,
        "ibm_historical_reproduction_passed": True,
        "sqlite_integrity_passed": True,
        "history_retrieval_verified": True,
        "production_memory_preserved": True,
        "source_integrity_passed": True,
        "llm_qualification_performed": False,
        "full_hep_pipeline_qualified": False,
        "simulation_experiment_comparison_performed": False,
        "engine_qpu_submission_qualified": False,
        "private_record_sha256": checksum(private_path),
        "benchmark_sha256": checksum(__file__),
        "execution_time_s": round(perf_counter() - start, 6),
        "executions": summaries
    }

    path = Path(
        "results/exp_048_instrument_qualification.json"
    )

    write_json(path, report)

    print("\n=== POINT ZERO OPERATIONAL EVIDENCE ===")

    print("Instruments and sources: 10/10")
    print("Registered tasks: 21/21")
    print("Engine calls: 23")
    print("Scientific validation runs: 21/21")
    print("Verified archives: 22/22")
    print("Simulated shots:", simulated_shots)
    print("Physical shots reverified: 2048")
    print("CMS experimental rows: 100000")
    print("New QPU jobs: 0")

    print("Private evidence:", private_path)
    print("Private evidence SHA256:", checksum(private_path))
    print("Public report:", path)
    print("Public report SHA256:", checksum(path))

    print("Total elapsed time:", report["execution_time_s"])

    print("Global instrument qualification: PASS")


if __name__ == "__main__":
    main()
