import hashlib
import json
import math
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from core.workflow import canonical_json
from infrastructure.system_fingerprint import SystemFingerprint
from memory.workflow_memory import WorkflowMemory


ROOT = Path(__file__).resolve().parents[1]

DESTINATION = (
    ROOT / "results" / "exp_026_operational_validation.json"
)

EXAMPLE = "examples/workflows/scientific_dataflow.json"

EXPECTED_FINGERPRINT = (
    "7eb6ece80b7b46966cc0111ef74c271ae"
    "de5ee2f0bd456c3381ee822f92c29c0"
)

PREVIOUS_EVIDENCE = {
    "exp_021_operational_validation.json":
        "76ac344d7cae6b7db266ed93d6a4c19bec926ae44d272b0dabde9babc50a0f94",
    "exp_022_operational_validation.json":
        "47a28c73731df7a0171054aad0cef496e69cd379ee7456a7c09026d28bd89b7e",
    "exp_023_operational_validation.json":
        "97201c0c1affeeecd018b5f5e52ee47e9d69670a1a2409231aec8ec2b7d25f85",
    "exp_024_operational_validation.json":
        "0d713a734bde5ea72595604439101fd3caf25b02e768069c265b40f6657f3be3",
    "exp_025_operational_validation.json":
        "9589eda7cffdfefedb2bd8707771acb1bb422a73d583530d87ad5a2235363e48"
}


def sha256_file(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def verify_evidence():

    return all(
        sha256_file(ROOT / "results" / name) == expected
        for name, expected in PREVIOUS_EVIDENCE.items()
    )


def create_workspace(workspace):

    # Copy current Python sources, including the
    # uncommitted EXP 026 components.
    # Never copy the existing scientific databases.

    tracked = subprocess.check_output(
        ["git", "ls-files", "-z", "--", "*.py"],
        cwd=ROOT
    ).decode("utf-8").split("\0")

    files = {
        name
        for name in tracked
        if name
    }

    files.update({
        "core/workflow_cli.py",
        "memory/workflow_memory.py",
        EXAMPLE
    })

    for name in sorted(files):

        destination = workspace / name

        destination.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        shutil.copy2(
            ROOT / name,
            destination
        )


def cli(workspace, *arguments, expected_code=0):

    environment = os.environ.copy()

    environment.pop("PYTHONPATH", None)

    result = subprocess.run(
        [
            sys.executable,
            "main.py",
            *arguments
        ],
        cwd=workspace,
        env=environment,
        capture_output=True,
        text=True,
        timeout=90
    )

    assert result.returncode == expected_code, {
        "arguments": arguments,
        "expected_code": expected_code,
        "actual_code": result.returncode,
        "stdout": result.stdout,
        "stderr": result.stderr
    }

    if expected_code == 2:

        assert not result.stdout.strip()
        assert "error:" in result.stderr

        return {
            "exit_code": result.returncode,
            "error": result.stderr.strip()
        }

    return json.loads(result.stdout)


def close(actual, expected):

    assert math.isclose(
        actual,
        expected,
        rel_tol=1e-12,
        abs_tol=1e-12
    ), (actual, expected)


def write_specification(path, specification):

    path.write_text(
        json.dumps(
            specification,
            allow_nan=False
        ),
        encoding="utf-8"
    )


def main():

    if DESTINATION.exists():

        raise FileExistsError(DESTINATION)

    assert verify_evidence()

    fingerprint = SystemFingerprint()
    before = fingerprint.generate()

    production_db = (
        ROOT / "memory" / "scientific_memory.db"
    )

    production_before = (
        sha256_file(production_db)
        if production_db.exists()
        else None
    )

    report = {
        "experiment": "EXP 026-C",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "system_fingerprint": before,
        "execution_mode": "isolated_cli_subprocesses",
        "workflows": [],
        "rejected_contracts": []
    }

    with tempfile.TemporaryDirectory() as directory:

        workspace = Path(directory)

        create_workspace(workspace)

        db_path = (
            workspace / "memory" / "scientific_memory.db"
        )

        assert not db_path.exists()

        print("\n=== CLI PLANNING ===")

        plan = cli(
            workspace,
            "--workflow",
            EXAMPLE,
            "--plan"
        )

        assert plan["status"] == "planned"
        assert plan["execution_started"] is False
        assert plan["validation_scope"] == "structural"
        assert plan["total_steps"] == 3

        assert plan["workflow_fingerprint"] == (
            EXPECTED_FINGERPRINT
        )

        assert not db_path.exists()

        report["plan"] = plan
        report["planning_without_database"] = True

        print("CLI planning: PASS")
        print("Scientific database not created: PASS")

        print("\n=== INVALID WORKFLOW FILE ===")

        malformed = workspace / "invalid.json"

        malformed.write_text(
            '{"schema_version":1,"schema_version":1}',
            encoding="utf-8"
        )

        rejection = cli(
            workspace,
            "--workflow",
            "invalid.json",
            expected_code=2
        )

        assert not db_path.exists()

        report["rejected_contracts"].append(rejection)

        print("Duplicate JSON keys rejected: PASS")

        print("\n=== REAL CLI WORKFLOW EXECUTION ===")

        archive = WorkflowMemory(db_path)

        def run_workflow(path, expected_code=0):

            result = cli(
                workspace,
                "--workflow",
                path,
                expected_code=expected_code
            )

            receipt = result["workflow_persistence"]

            assert receipt["status"] == "saved"
            assert receipt["run_id"] == result["run_id"]

            stored = archive.load(result["run_id"])

            expected = {
                key: value
                for key, value in result.items()
                if key != "workflow_persistence"
            }

            assert stored == expected

            expected_checksum = hashlib.sha256(
                canonical_json(stored).encode("utf-8")
            ).hexdigest()

            assert expected_checksum == receipt["payload_sha256"]

            report["workflows"].append(result)

            return result

        for index in range(2):

            result = run_workflow(EXAMPLE)

            assert result["status"] == "success"
            assert result["completed_steps"] == 3

            assert result["workflow_fingerprint"] == (
                EXPECTED_FINGERPRINT
            )

            assert result["workflow_persistence"][
                "linked_experiments"
            ] == 3

            matrix, regression, analysis = result["steps"]

            assert regression["resolved_inputs"]["x"] == (
                matrix["record"]["result"]["matrix"][0]
            )

            metrics = regression["record"]["result"]["metrics"]

            assert analysis["resolved_inputs"]["values"] == (
                metrics["residuals"]
            )

            statistics = analysis["record"]["result"]["statistics"]

            close(metrics["slope"], 2.2)
            close(metrics["r_squared"], 0.968)
            close(statistics["mean"], 0)
            close(statistics["sample_variance"], 0.4)
            close(statistics["population_variance"], 0.32)

            close(
                statistics["population_variance"],
                metrics["rmse"]**2
            )

            print(
                f"Workflow run {index + 1}:",
                "3/3 steps | Archive: PASS"
            )

        first, second = report["workflows"]

        assert first["run_id"] != second["run_id"]

        assert first["workflow_fingerprint"] == (
            second["workflow_fingerprint"]
        )

        report["distinct_run_identity"] = True

        print("Distinct run identifiers: PASS")
        print("Reproducible plan fingerprint: PASS")
        print("Cross-instrument consistency: PASS")

        print("\n=== CONTROLLED WORKFLOW FAILURES ===")

        missing = json.loads(
            (workspace / EXAMPLE).read_text()
        )

        missing["steps"][1]["inputs"]["x"] = {
            "$ref": {
                "step": "matrix",
                "path": ["missing"]
            }
        }

        write_specification(
            workspace / "missing.json",
            missing
        )

        result = run_workflow(
            "missing.json",
            expected_code=1
        )

        assert result["status"] == "failed"
        assert result["completed_steps"] == 1
        assert result["attempted_steps"] == 2
        assert result["skipped_steps"] == 1

        assert result["workflow_persistence"][
            "linked_experiments"
        ] == 1

        print("Missing reference path: PASS")
        print("Failed workflow archived: PASS")

        incompatible = json.loads(
            (workspace / EXAMPLE).read_text()
        )

        incompatible["steps"][1]["inputs"]["x"] = {
            "$ref": {
                "step": "matrix",
                "path": ["matrix"]
            }
        }

        write_specification(
            workspace / "incompatible.json",
            incompatible
        )

        result = run_workflow(
            "incompatible.json",
            expected_code=1
        )

        assert result["status"] == "failed"
        assert result["completed_steps"] == 1
        assert result["skipped_steps"] == 1

        assert result["steps"][1]["record"]["status"] == "error"

        assert result["workflow_persistence"][
            "linked_experiments"
        ] == 2

        print("Incompatible scientific input: PASS")
        print("Failed experiment linked: PASS")

        print("\n=== READ-ONLY CLI BOUNDARIES ===")

        database_before = sha256_file(db_path)

        rejection = cli(
            workspace,
            "--workflow",
            EXAMPLE,
            "--device",
            "GPU",
            expected_code=2
        )

        report["rejected_contracts"].append(rejection)

        plan_again = cli(
            workspace,
            "--workflow",
            EXAMPLE,
            "--plan"
        )

        assert plan_again == plan

        catalog = cli(
            workspace,
            "--list-modules"
        )

        assert catalog["module_count"] == 5
        assert catalog["task_count"] == 15

        assert sha256_file(db_path) == database_before

        report["read_only_cli_verified"] = True
        report["catalog"] = catalog

        print("Conflicting options rejected: PASS")
        print("Repeated planning read-only: PASS")
        print("Existing catalog preserved: PASS")

        print("\n=== SQLITE ARCHIVE INTEGRITY ===")

        with closing(sqlite3.connect(db_path)) as conn:

            assert conn.execute(
                "PRAGMA integrity_check"
            ).fetchall() == [("ok",)]

            assert conn.execute(
                "PRAGMA foreign_key_check"
            ).fetchall() == []

            assert conn.execute(
                "SELECT COUNT(*) FROM workflow_runs"
            ).fetchone() == (4,)

            assert conn.execute(
                "SELECT COUNT(*) FROM workflow_run_steps"
            ).fetchone() == (9,)

            assert conn.execute(
                "SELECT COUNT(*) FROM experiments"
            ).fetchone() == (9,)

            for workflow in report["workflows"]:

                actual_links = dict(conn.execute(
                    """
                    SELECT step_id, experiment_id
                    FROM workflow_run_steps
                    WHERE run_id = ?
                    """,
                    (workflow["run_id"],)
                ).fetchall())

                expected_links = {
                    step["step_id"]: step["record"]["memory_id"]
                    for step in workflow["steps"]
                    if "record" in step
                }

                assert actual_links == expected_links

                for step in workflow["steps"]:

                    if "record" not in step:

                        continue

                    record = step["record"]

                    stored_payload = conn.execute(
                        """
                        SELECT payload
                        FROM experiments
                        WHERE id = ?
                        """,
                        (record["memory_id"],)
                    ).fetchone()[0]

                    expected = {
                        key: value
                        for key, value in record.items()
                        if key != "memory_id"
                    }

                    assert canonical_json(
                        json.loads(stored_payload)
                    ) == canonical_json(expected)

        report["archive_integrity"] = {
            "workflow_runs": 4,
            "linked_experiments": 9,
            "verified_step_payloads": 9,
            "sqlite_integrity": "ok",
            "foreign_key_errors": 0
        }

        print("Archived workflows: 4/4")
        print("Verified experiment links: 9/9")
        print("Verified experiment payloads: 9/9")
        print("SQLite integrity: PASS")
        print("Foreign key integrity: PASS")

        print("\n=== QUANTUM NON-REGRESSION ===")

        quantum = cli(
            workspace,
            "ghz",
            "--device",
            "GPU",
            "--qubits",
            "26",
            "--shots",
            "4096"
        )

        assert quantum["status"] == "success"
        assert quantum["validation"]["passed"] is True

        assert quantum["result"]["qubits"] == 26
        assert quantum["result"]["shots"] == 4096
        assert quantum["result"]["device"] == "GPU"
        assert quantum["result"]["correlation_rate"] == 1.0

        assert type(quantum["memory_id"]) is int
        assert "memory_error" not in quantum

        report["quantum_regression"] = quantum

        print("GHZ 26 | GPU | 4096 shots | PASS")

        history_before = sha256_file(db_path)

        history = cli(
            workspace,
            "history"
        )

        assert history["status"] == "success"
        assert "memory_id" not in history

        assert sha256_file(db_path) == history_before

        with closing(sqlite3.connect(db_path)) as conn:

            assert conn.execute(
                "SELECT COUNT(*) FROM experiments"
            ).fetchone() == (10,)

            assert conn.execute(
                "SELECT COUNT(*) FROM workflow_runs"
            ).fetchone() == (4,)

            assert conn.execute(
                "PRAGMA integrity_check"
            ).fetchall() == [("ok",)]

            assert conn.execute(
                "PRAGMA foreign_key_check"
            ).fetchall() == []

        report["history_read_only"] = True
        report["temporary_experiment_records"] = 10

    production_after = (
        sha256_file(production_db)
        if production_db.exists()
        else None
    )

    report["production_memory_unchanged"] = (
        production_before == production_after
    )

    report["fingerprint_verified"] = (
        before == fingerprint.generate()
    )

    report["previous_evidence_unchanged"] = (
        verify_evidence()
    )

    report["successful_workflows"] = sum(
        item["status"] == "success"
        for item in report["workflows"]
    )

    report["failed_workflows"] = sum(
        item["status"] == "failed"
        for item in report["workflows"]
    )

    assert report["successful_workflows"] == 2
    assert report["failed_workflows"] == 2
    assert len(report["rejected_contracts"]) == 2

    assert report["production_memory_unchanged"]
    assert report["fingerprint_verified"]
    assert report["previous_evidence_unchanged"]

    report["operational_validation_passed"] = True

    with DESTINATION.open("x", encoding="utf-8") as file:

        json.dump(
            report,
            file,
            indent=4,
            allow_nan=False
        )

    print("\n=== FINAL QUALIFICATION ===")
    print("Successful CLI workflows: 2/2")
    print("Controlled failed workflows: 2/2")
    print("Rejected CLI requests: 2/2")
    print("Archived workflow reports: 4/4")
    print("Verified experiment links: 9/9")
    print("Temporary experiment records: 10")
    print("Production scientific memory preserved: PASS")
    print("System fingerprint verification: PASS")
    print("Previous experimental evidence: PASS")
    print("Report SHA256:", sha256_file(DESTINATION))
    print("OPERATIONAL VALIDATION: True")


if __name__ == "__main__":
    main()
