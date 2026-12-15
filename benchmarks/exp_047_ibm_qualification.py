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

from modules.particle_physics.cms_integration import (
    enable_experimental_hep
)

from modules.ibm_quantum.integration import (
    enable_ibm_quantum, validate_ibm_result
)

from modules.ibm_quantum.contract import checksum


def main():

    logs = Path.home() / "scientific-lab/logs"

    evidence = logs / "exp047-b-bell/bell_result.json"

    request = {
        "evidence_path": str(evidence),
        "evidence_sha256": (
            "3b2474d3dc0e3c3529e4813eacac9ee538b4e6ca3b3c22accf26b1c72df8041f"
        )
    }

    assert checksum(evidence) == request["evidence_sha256"]

    preflight = (
        logs / "ibm-preflight-gywnys14/ibm_preflight.json"
    )

    assert checksum(preflight) == (
        "e74c9bcb292e6c9e238c20b660619db7b6857355882df6c9845e2ddd9954955f"
    )

    with tempfile.TemporaryDirectory(prefix="exp047-c-") as work:

        database = Path(work) / "qualification.db"

        memory = ScientificMemory(db_path=database)

        with patch("core.engine.ScientificMemory",
                   return_value=memory):
            engine = ScientificEngine()

        enable_experimental_hep(engine)
        enable_ibm_quantum(engine)

        catalog = engine.module_registry.catalog()

        assert catalog["module_count"] == 7
        assert catalog["task_count"] == 21

        print("Retrieving completed IBM job...", flush=True)

        record = engine.execute(
            "ibm_bell_job_analysis",
            task_inputs=request
        )

        if record["status"] != "success":

            print(
                "IBM engine qualification failed:",
                record.get("error", "Check local IBM access")
            )

            raise RuntimeError("IBM qualification incomplete")

        assert record["validation"]["passed"] is True

        assert type(record.get("memory_id")) is int
        assert "memory_error" not in record

        result = record["result"]

        assert result["new_qpu_jobs_submitted"] == 0

        assert (
            validate_ibm_result(request, result)
            == record["validation"]
        )

        analysis = result["analysis"]

        assert analysis["total_shots"] == 2048
        assert analysis["correlation_sum"] == 1.833984375
        assert analysis["entanglement_witness_detected"] is True

        stored = memory.history(limit=1)[0]

        assert stored["id"] == record["memory_id"]

        assert stored["record"] == {
            k: v for k, v in record.items()
            if k != "memory_id"
        }

        with closing(sqlite3.connect(database)) as conn:

            assert conn.execute(
                "PRAGMA integrity_check"
            ).fetchone() == ("ok",)

            assert conn.execute(
                "SELECT COUNT(*) FROM experiments"
            ).fetchone() == (1,)

        private_work = Path(tempfile.mkdtemp(
            prefix="ibm-engine-", dir=logs
        ))

        private_path = private_work / "engine_record.json"

        with private_path.open("x") as stream:
            json.dump(record, stream, indent=2, allow_nan=False)
            stream.write("\n")

    files = sorted(
        Path("modules/ibm_quantum").glob("*.py")
    ) + [
        Path("tests/test_ibm_quantum.py"),
        Path("benchmarks/exp_047_bell_hardware.py"),
        Path("benchmarks/exp_047_ibm_qualification.py")
    ]

    # Public evidence deliberately excludes account details,
    # remote job identifiers and private filesystem paths.
    report = {
        "experiment": "EXP 047-C",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "instrument": "IBM Quantum",
        "backend": result["remote_result"]["backend"],
        "backend_qubits": 156,
        "physical_qubits": result["physical_qubits"],
        "original_hardware_jobs": 1,
        "new_qpu_jobs_submitted": 0,
        "verified_physical_shots": 2048,
        "extended_catalog_modules": 7,
        "extended_catalog_tasks": 21,
        "verified_archives": 1,
        "sqlite_integrity_passed": True,
        "remote_job_retrieval_passed": True,
        "llm_execution_performed": False,
        "engine_submission_qualified": False,
        "analysis": analysis,
        "validation": record["validation"],
        "execution_time_s": record["execution_time_s"],
        "private_record_sha256": checksum(private_path),
        "original_evidence_sha256": request["evidence_sha256"],
        "circuit_sha256": result["circuit_sha256"],
        "source_sha256": {
            str(path): hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
            for path in files
        }
    }

    path = Path("results/exp_047_ibm_qualification.json")

    with path.open("x") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")

    print("QPU:", report["backend"])
    print("Remote job retrieval: PASS")
    print("Historical counts reproduced: PASS")
    print("Physical shots verified: 2048")
    print("Correlation sum:", analysis["correlation_sum"])
    print("95% lower bound:",
          analysis["statistical_lower_bound_95"])
    print("Entanglement witness: PASS")
    print("New QPU jobs submitted: 0")
    print("SQLite archive: PASS")
    print("Engine execution time:", report["execution_time_s"])
    print("Private evidence:", private_path)
    print("Private evidence SHA256:", checksum(private_path))
    print("Public report SHA256:", checksum(path))
    print("Operational qualification: PASS")


if __name__ == "__main__":
    main()
