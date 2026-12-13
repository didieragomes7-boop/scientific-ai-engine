import json

from memory.performance_memory import PerformanceMemory


class KnowledgeRetriever:

    def __init__(self, memory=None):

        self.memory = (
            memory if memory is not None
            else PerformanceMemory()
        )

    def find(
        self,
        task,
        qubits,
        shots=4096,
        precision="double",
        profile_type=None
    ):

        if not isinstance(task, str) or not task.strip():
            raise ValueError("Invalid task")

        if type(qubits) is not int or qubits < 1:
            raise ValueError("Invalid qubits")

        if type(shots) is not int or shots < 1:
            raise ValueError("Invalid shots")

        if precision not in ("single", "double"):
            raise ValueError("Invalid precision")

        if profile_type not in (
            None, "device", "cpu_threads"
        ):
            raise ValueError("Invalid profile type")

        query = """
            SELECT
                e.*,
                p.profile_type,
                p.profile_version,
                p.source_sha256,
                p.system_sha256,
                p.imported_at,
                p.payload AS profile_payload

            FROM performance_entries AS e

            JOIN performance_profiles AS p
                ON e.profile_id = p.id

            WHERE e.task = ?
                AND e.qubits = ?
                AND e.shots = ?
                AND e.precision = ?
        """

        parameters = [
            task,
            qubits,
            shots,
            precision
        ]

        if profile_type is not None:

            query += " AND p.profile_type = ?"

            parameters.append(profile_type)

        query += """
            ORDER BY p.id DESC, e.id DESC
        """

        with self.memory.connect() as conn:

            rows = conn.execute(
                query,
                parameters
            ).fetchall()

        results = []

        for row in rows:

            profile = json.loads(
                row["profile_payload"]
            )

            entry = json.loads(
                row["payload"]
            )

            results.append({
                "entry_id": row["id"],
                "profile_id": row["profile_id"],
                "profile_type": row["profile_type"],
                "profile_version": row["profile_version"],
                "profile_status": profile.get(
                    "status", "historical"
                ),
                "profile_sha256": row["source_sha256"],
                "system_sha256": row["system_sha256"],
                "source_benchmark": profile.get(
                    "source_benchmark"
                ),
                "source_timestamp": profile.get(
                    "source_timestamp"
                ),
                "benchmark_sha256": profile.get(
                    "source_sha256"
                ),
                "task": row["task"],
                "qubits": row["qubits"],
                "shots": row["shots"],
                "precision": row["precision"],
                "recommended_device": row[
                    "recommended_device"
                ],
                "recommended_threads": row[
                    "recommended_threads"
                ],
                "reason": row["reason"],
                "policy": profile.get("policy"),
                "configuration": profile[
                    "configuration"
                ],
                "entry": entry
            })

        return results
