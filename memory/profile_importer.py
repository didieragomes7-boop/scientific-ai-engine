import json
import hashlib

from pathlib import Path
from datetime import datetime, timezone

from memory.performance_memory import PerformanceMemory
from infrastructure.system_fingerprint import SystemFingerprint


class ProfileImporter:

    def __init__(self, memory=None):

        self.memory = (
            memory if memory is not None
            else PerformanceMemory()
        )

    def import_profile(
        self,
        path,
        profile_type,
        benchmark_path=None
    ):

        path = Path(path)

        raw = path.read_bytes()

        profile_hash = hashlib.sha256(
            raw
        ).hexdigest()

        profile = json.loads(raw)

        version = profile["profile_version"]

        supported = {
            ("device", "0.1.0"),
            ("device", "0.2.0"),
            ("cpu_threads", "0.1.0")
        }

        if (profile_type, version) not in supported:

            raise ValueError(
                "Unsupported profile format"
            )

        configuration = profile["configuration"]

        fingerprint = profile.get(
            "system_fingerprint"
        )

        system_hash = None

        if fingerprint is not None:

            computed = SystemFingerprint.digest(
                fingerprint["configuration"]
            )

            if computed != fingerprint["sha256"]:

                raise ValueError(
                    "Invalid system fingerprint"
                )

            system_hash = computed

        benchmark_hash = profile.get(
            "source_sha256"
        )

        if profile_type == "device" and version == "0.2.0":

            if system_hash is None or not benchmark_hash:

                raise ValueError(
                    "Missing profile provenance"
                )

        if benchmark_hash is not None:

            if benchmark_path is None:

                raise ValueError(
                    "Benchmark source required"
                )

            actual_hash = hashlib.sha256(
                Path(benchmark_path).read_bytes()
            ).hexdigest()

            if actual_hash != benchmark_hash:

                raise ValueError(
                    "Benchmark source hash mismatch"
                )

        entries = profile["entries"]

        if not isinstance(entries, list) or not entries:

            raise ValueError("Empty or invalid profile")

        normalized = []

        for entry in entries:

            task = entry["task"]
            qubits = entry["qubits"]

            shots = entry.get(
                "shots",
                configuration["shots"]
            )

            precision = entry.get(
                "precision",
                configuration["precision"]
            )

            if type(qubits) is not int or qubits < 1:

                raise ValueError("Invalid qubits")

            if type(shots) is not int or shots < 1:

                raise ValueError("Invalid shots")

            if precision not in ("single", "double"):

                raise ValueError("Invalid precision")

            if shots != configuration["shots"]:

                raise ValueError("Inconsistent shots")

            if precision != configuration["precision"]:

                raise ValueError(
                    "Inconsistent precision"
                )

            device = None
            threads = None

            if profile_type == "device":

                device = entry["recommended_device"]
                reason = entry["reason"]

                if device not in (None, "CPU", "GPU"):

                    raise ValueError(
                        "Invalid recommended device"
                    )

            else:

                threads = entry["recommended_threads"]

                if (
                    type(threads) is not int
                    or threads < 1
                    or threads not in configuration["threads"]
                ):

                    raise ValueError(
                        "Invalid thread recommendation"
                    )

                reason = (
                    "Provisional CPU thread optimization"
                )

            normalized.append((
                task,
                qubits,
                shots,
                precision,
                device,
                threads,
                reason,
                json.dumps(entry, allow_nan=False)
            ))

        with self.memory.connect() as conn:

            conn.execute("BEGIN IMMEDIATE")

            existing = conn.execute("""
                SELECT id, profile_type
                FROM performance_profiles
                WHERE source_sha256 = ?
            """, (profile_hash,)).fetchone()

            if existing is not None:

                if existing["profile_type"] != profile_type:

                    raise ValueError(
                        "Conflicting profile type"
                    )

                return {
                    "file": path.name,
                    "status": "already_imported",
                    "profile_id": existing["id"],
                    "entries_added": 0
                }

            cursor = conn.execute("""
                INSERT INTO performance_profiles (
                    profile_type,
                    profile_version,
                    source_sha256,
                    system_sha256,
                    imported_at,
                    payload
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                profile_type,
                version,
                profile_hash,
                system_hash,
                datetime.now(
                    timezone.utc
                ).isoformat(),
                raw.decode("utf-8")
            ))

            profile_id = cursor.lastrowid

            conn.executemany("""
                INSERT INTO performance_entries (
                    profile_id,
                    task,
                    qubits,
                    shots,
                    precision,
                    recommended_device,
                    recommended_threads,
                    reason,
                    payload
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, [
                (profile_id, *entry)
                for entry in normalized
            ])

        return {
            "file": path.name,
            "status": "imported",
            "profile_id": profile_id,
            "entries_added": len(normalized),
            "system_fingerprint_verified": (
                system_hash is not None
            ),
            "benchmark_hash_verified": (
                benchmark_hash is not None
            )
        }


if __name__ == "__main__":

    importer = ProfileImporter()

    profiles = [
        (
            "results/performance_profile_001.json",
            "device",
            None
        ),
        (
            "results/cpu_optimization_profile_001.json",
            "cpu_threads",
            None
        ),
        (
            "results/performance_profile_002.json",
            "device",
            "results/benchmark_005.json"
        )
    ]

    for path, kind, benchmark in profiles:

        report = importer.import_profile(
            path,
            kind,
            benchmark
        )

        print(json.dumps(report, indent=4))

    print("\nMEMORY SUMMARY:")

    print(json.dumps(
        importer.memory.summary(),
        indent=4
    ))
