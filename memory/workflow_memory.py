import hashlib
import json
import re
import sqlite3

from contextlib import closing
from pathlib import Path

from core.workflow import canonical_json


def digest(payload):

    return hashlib.sha256(
        payload.encode("utf-8")
    ).hexdigest()


class WorkflowMemory:

    def __init__(self, db_path):

        self.db_path = Path(db_path)

    def save(self, report):

        run_id = report["run_id"]

        if (
            type(run_id) is not str
            or re.fullmatch(r"[0-9a-f]{32}", run_id) is None
        ):

            raise ValueError("Invalid workflow run identifier")

        if report["status"] not in ("success", "failed"):

            raise ValueError("Workflow is not finalized")

        workflow = report["workflow"]

        fingerprint = digest(
            canonical_json(workflow)
        )

        if (
            fingerprint != report["workflow_fingerprint"]
            or workflow["workflow_id"] != report["workflow_id"]
        ):

            raise ValueError("Workflow fingerprint mismatch")

        if "workflow_persistence" in report:

            raise ValueError("Archive requires original report")

        if len(report["steps"]) != len(workflow["steps"]):

            raise ValueError("Workflow step count mismatch")

        payload = canonical_json(report)
        checksum = digest(payload)

        with closing(
            sqlite3.connect(self.db_path)
        ) as conn:

            conn.execute("PRAGMA foreign_keys = ON")

            with conn:

                conn.execute("BEGIN IMMEDIATE")

                conn.execute("""
                    CREATE TABLE IF NOT EXISTS workflow_runs (
                        run_id TEXT PRIMARY KEY NOT NULL,
                        workflow_id TEXT NOT NULL,
                        fingerprint TEXT NOT NULL,
                        status TEXT NOT NULL
                            CHECK(status IN ('success', 'failed')),
                        payload_sha256 TEXT NOT NULL,
                        payload TEXT NOT NULL
                    )
                """)

                conn.execute("""
                    CREATE TABLE IF NOT EXISTS workflow_run_steps (
                        run_id TEXT NOT NULL,
                        step_id TEXT NOT NULL,
                        experiment_id INTEGER NOT NULL,
                        PRIMARY KEY (run_id, step_id),
                        UNIQUE (run_id, experiment_id),
                        FOREIGN KEY (run_id)
                            REFERENCES workflow_runs(run_id),
                        FOREIGN KEY (experiment_id)
                            REFERENCES experiments(id)
                    )
                """)

                links = []

                for step, definition in zip(
                    report["steps"],
                    workflow["steps"]
                ):

                    if (
                        step["step_id"] != definition["id"]
                        or step["task"] != definition["task"]
                    ):

                        raise ValueError(
                            "Workflow step identity mismatch"
                        )

                    record = step.get("record")

                    memory_id = (
                        record.get("memory_id")
                        if type(record) is dict
                        else None
                    )

                    confirmed = (
                        type(memory_id) is int
                        and memory_id > 0
                        and "memory_error" not in record
                    )

                    if not confirmed:

                        if step["status"] == "success":

                            raise ValueError(
                                "Successful step lacks persistence"
                            )

                        continue

                    row = conn.execute(
                        """
                        SELECT payload
                        FROM experiments
                        WHERE id = ?
                        """,
                        (memory_id,)
                    ).fetchone()

                    if row is None:

                        raise ValueError(
                            "Referenced experiment not found"
                        )

                    expected = {
                        key: value
                        for key, value in record.items()
                        if key != "memory_id"
                    }

                    if (
                        record.get("task") != step["task"]
                        or canonical_json(json.loads(row[0]))
                        != canonical_json(expected)
                    ):

                        raise ValueError(
                            "Persisted experiment payload mismatch"
                        )

                    links.append((
                        run_id,
                        step["step_id"],
                        memory_id
                    ))

                conn.execute(
                    """
                    INSERT INTO workflow_runs
                    (
                        run_id,
                        workflow_id,
                        fingerprint,
                        status,
                        payload_sha256,
                        payload
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        run_id,
                        report["workflow_id"],
                        fingerprint,
                        report["status"],
                        checksum,
                        payload
                    )
                )

                conn.executemany(
                    """
                    INSERT INTO workflow_run_steps
                    (run_id, step_id, experiment_id)
                    VALUES (?, ?, ?)
                    """,
                    links
                )

        return {
            "status": "saved",
            "run_id": run_id,
            "payload_sha256": checksum,
            "linked_experiments": len(links)
        }

    def load(self, run_id):

        # Read-only access: no database creation
        # or schema modification during retrieval.

        uri = self.db_path.resolve().as_uri() + "?mode=ro"

        with closing(
            sqlite3.connect(uri, uri=True)
        ) as conn:

            row = conn.execute(
                """
                SELECT payload, payload_sha256
                FROM workflow_runs
                WHERE run_id = ?
                """,
                (run_id,)
            ).fetchone()

        if row is None:

            return None

        payload, checksum = row

        if digest(payload) != checksum:

            raise ValueError(
                "Stored workflow checksum mismatch"
            )

        report = json.loads(payload)

        if report["run_id"] != run_id:

            raise ValueError(
                "Stored workflow identity mismatch"
            )

        return report
