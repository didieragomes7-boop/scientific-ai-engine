import hashlib
import importlib
import json
import subprocess
import sys

from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from core.llm_client import LocalLLMClient

from infrastructure.system_fingerprint import (
    SystemFingerprint
)

from benchmarks.exp_035_operational_validation import (
    ROOT,
    checksum,
    production_snapshot,
    assert_idle
)

from benchmarks.exp_039_operational_validation import (
    verify_baseline,
    source_snapshot,
    run_regression_tests
)


METHOD = "global_scientific_engine_qualification_v1"

REFERENCE_COMMIT = (
    "df2e20b603dd91ea7d2c35866353e8976419cd5f"
)

REFERENCE_BRANCH = "development/v1.0.0"

PERMANENT_TESTS = 692

DESTINATION = (
    ROOT / "results/exp_040_operational_validation.json"
)

BENCHMARK = (
    ROOT / "benchmarks/exp_040_operational_validation.py"
)

HISTORICAL_EVIDENCE = {
    "release_v0.5.0_validation.json":
        "cc5a4d59eba3efd534c330cf8645027003aa093abbad8e06e87196821b191541",
    "exp_036_operational_validation.json":
        "372bf8ac469663e449726e9b55e592b0d1fb73e66fd9abd25ec8c77c1a09a9d1",
    "exp_037_operational_validation.json":
        "b3d099263945fb7c91415de6332d0ea6b06434a8d3fa14a75ff30eb66ceb557f",
    "exp_038_operational_validation.json":
        "3abbae3a6b4e0465e14a8dc34db7a76e4847a4bb3dfc50a937c5ae53ec7a590b",
    "exp_039_operational_validation.json":
        "a41bb44c14a2f0bdfa2e9859347bba2015eb5976410501d41c9f4985b545f2c7"
}

PROTOCOLS = (
    {
        "experiment": "036",
        "historical_test_count": 582,
        "expected_inferences": 11,
        "expected_executions": 6,
        "execution_field":
            "validated_scientific_executions",
        "expected_archives": 6,
        "expected_shots": 8192,
        "required_metrics": {
            "qualified_session_actions": 5,
            "session_dispatches": 31,
            "qualified_tools": 6,
            "qualified_instruments": 4
        }
    },
    {
        "experiment": "037",
        "historical_test_count": 634,
        "expected_inferences": 22,
        "expected_executions": 6,
        "execution_field":
            "validated_scientific_executions",
        "expected_archives": 6,
        "expected_shots": 8192,
        "required_metrics": {
            "qualified_intent_actions": 4,
            "reference_intent_cases_passed": 12,
            "explicit_control_requests": 16,
            "qualified_tools": 6,
            "qualified_instruments": 4
        }
    },
    {
        "experiment": "038",
        "historical_test_count": 666,
        "expected_inferences": 23,
        "expected_executions": 6,
        "execution_field":
            "validated_scientific_executions",
        "expected_archives": 6,
        "expected_shots": 8192,
        "required_metrics": {
            "qualified_programs": 5,
            "completed_programs": 1,
            "correctly_interrupted_programs": 4,
            "maximum_qualified_plan_steps": 8,
            "explicit_control_requests": 21
        }
    },
    {
        "experiment": "039",
        "historical_test_count": 692,
        "expected_inferences": 16,
        "expected_executions": 3,
        "execution_field":
            "real_scientific_executions",
        "expected_archives": 2,
        "expected_shots": 4096,
        "required_metrics": {
            "qualified_programs": 9,
            "completed_programs": 1,
            "correctly_interrupted_programs": 8,
            "injected_transport_failures": 1,
            "explicit_control_requests": 16,
            "fresh_healthy_program_verified": True
        }
    }
)


def git(*arguments):

    return subprocess.check_output(
        ["git", *arguments],
        cwd=ROOT,
        text=True,
        timeout=30
    ).strip()


def canonical_digest(value):

    encoded = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False
    ).encode("utf-8")

    return hashlib.sha256(encoded).hexdigest()


def tracked_snapshot():

    names = subprocess.check_output(
        ["git", "ls-files", "-z"],
        cwd=ROOT,
        timeout=30
    ).decode("utf-8").split("\0")

    result = {}

    for name in sorted(filter(None, names)):

        path = ROOT / name

        assert path.is_file(), name

        result[name] = checksum(path)

    return result


def verify_repository():

    assert git("branch", "--show-current") == (
        REFERENCE_BRANCH
    )

    assert git("rev-parse", "HEAD") == (
        REFERENCE_COMMIT
    )

    assert git(
        "rev-parse", "origin/development/v1.0.0"
    ) == REFERENCE_COMMIT

    assert git("rev-parse", "main") == git(
        "rev-parse", "v0.5.0^{commit}"
    )

    subprocess.run(
        ["git", "diff", "HEAD", "--quiet"],
        cwd=ROOT,
        check=True,
        timeout=30
    )

    untracked = git(
        "ls-files",
        "--others",
        "--exclude-standard"
    ).splitlines()

    assert set(untracked) == {
        "benchmarks/exp_040_operational_validation.py"
    }, untracked


def verify_history():

    baseline = verify_baseline()

    for name, digest in HISTORICAL_EVIDENCE.items():

        assert checksum(
            ROOT / "results" / name
        ) == digest, name

    previous = json.loads(
        (
            ROOT
            / "results/exp_039_operational_validation.json"
        ).read_text(encoding="utf-8")
    )

    assert previous["operational_validation_passed"] is True

    assert previous["source_sha256"] == source_snapshot()

    assert previous["permanent_tests_passed"] == 692

    return baseline


def verify_replay(protocol, report, baseline):

    number = protocol["experiment"]

    assert report["experiment"] == (
        f"EXP {number}-C"
    )

    assert report["operational_validation_passed"] is True

    # Historical protocol metadata is retained verbatim.
    # The current software regression is qualified separately.

    assert report["permanent_tests_passed"] == (
        protocol["historical_test_count"]
    )

    assert report["system_fingerprint"] == (
        baseline["system_fingerprint"]
    )

    assert report["model"] == baseline["model"]

    assert report["model_digest"] == (
        baseline["model_digest"]
    )

    assert report["real_model_inferences"] == (
        protocol["expected_inferences"]
    )

    assert report[protocol["execution_field"]] == (
        protocol["expected_executions"]
    )

    assert report["verified_scientific_archives"] == (
        protocol["expected_archives"]
    )

    assert report["quantum_shots"] == (
        protocol["expected_shots"]
    )

    assert report["maximum_qualified_ghz_qubits"] == 26

    for key, value in protocol["required_metrics"].items():

        assert report[key] == value, (
            number, key, report[key], value
        )

    for key in (
        "production_memories_preserved",
        "previous_evidence_preserved",
        "sqlite_integrity_verified",
        "knowledge_read_only_verified",
        "model_idle_verified"
    ):

        assert report[key] is True, (
            number, key
        )

    assert report["physical_qpu_execution_performed"] is False


def main():

    assert __debug__

    if len(sys.argv) != 2:

        raise ValueError(
            "A dedicated replay workspace is required"
        )

    workspace = Path(sys.argv[1]).resolve()

    assert workspace.is_dir()

    assert not workspace.is_relative_to(ROOT)

    if DESTINATION.exists():
        raise FileExistsError(DESTINATION)

    verify_repository()

    baseline = verify_history()

    tracked_before = tracked_snapshot()

    assert len(tracked_before) == 239

    benchmark_before = checksum(BENCHMARK)

    production_before = production_snapshot()

    fingerprint = SystemFingerprint()

    system_before = fingerprint.generate()

    assert system_before == baseline["system_fingerprint"]

    client = LocalLLMClient()

    initial = assert_idle(client)

    replays = []

    regression_passed = False

    def verify_integrity():

        verify_repository()

        verify_history()

        assert tracked_snapshot() == tracked_before

        assert checksum(BENCHMARK) == benchmark_before

        assert production_snapshot() == production_before

        assert fingerprint.generate() == system_before

    def global_regression_gate():

        assert regression_passed is True

        verify_integrity()

        print(
            "Current global regression: "
            "692/692 already verified."
        )

        print(
            "Legacy protocol test-count labels "
            "are historical metadata."
        )

    started = perf_counter()

    try:

        print("\n=== EXP 040-A: GLOBAL SOFTWARE REGRESSION ===")

        run_regression_tests()

        regression_passed = True

        verify_integrity()

        print("Permanent software tests: 692/692")
        print("Tracked repository integrity: PASS")
        print("Reference system fingerprint: PASS")

        print("\n=== EXP 040-B: OPERATIONAL REPLAYS ===")

        for protocol in PROTOCOLS:

            number = protocol["experiment"]

            module_name = (
                f"benchmarks.exp_{number}_operational_validation"
            )

            module = importlib.import_module(module_name)

            replay_path = (
                workspace / f"exp_{number}_replay.json"
            )

            assert not replay_path.exists()

            verify_integrity()

            print("\n" + "=" * 65)
            print("REPLAYING EXP", number)
            print("=" * 65)

            replay_started = perf_counter()

            # Redirect only the report destination and the
            # historical regression-count gate.
            #
            # The actual scientific qualification remains
            # unchanged: real inference, calculations,
            # authorization checks and temporary databases.

            with (
                patch.object(
                    module,
                    "DESTINATION",
                    replay_path
                ),
                patch.object(
                    module,
                    "run_regression_tests",
                    global_regression_gate
                )
            ):

                module.main()

            elapsed = (
                perf_counter() - replay_started
            )

            report = json.loads(
                replay_path.read_text(encoding="utf-8")
            )

            verify_replay(
                protocol,
                report,
                baseline
            )

            verify_integrity()

            assert_idle(client)

            replay = {
                "experiment": number,
                "protocol_module": module_name,
                "qualified_source_commit":
                    REFERENCE_COMMIT,
                "elapsed_seconds": elapsed,
                "current_global_regression_tests":
                    PERMANENT_TESTS,
                "historical_protocol_test_count":
                    protocol["historical_test_count"],
                "real_model_inferences":
                    report["real_model_inferences"],
                "real_scientific_executions":
                    report[protocol["execution_field"]],
                "verified_scientific_archives":
                    report["verified_scientific_archives"],
                "quantum_shots":
                    report["quantum_shots"],
                "raw_replay_report_sha256":
                    checksum(replay_path),
                "embedded_report_canonical_sha256":
                    canonical_digest(report),
                "protocol_report": report,
                "replay_passed": True
            }

            replays.append(replay)

            print(f"\nEXP {number} REPLAY: PASS")
            print("Elapsed seconds:", round(elapsed, 3))
            print("Replay SHA256:", checksum(replay_path))

        final = assert_idle(client)

    finally:

        verify_integrity()

        print("\nHistorical evidence preserved: PASS")
        print("Production memories preserved: PASS")
        print("Qualified source files preserved: PASS")

    assert len(replays) == 4

    assert all(
        replay["replay_passed"] is True
        for replay in replays
    )

    totals = {
        key: sum(
            replay[key]
            for replay in replays
        )
        for key in (
            "real_model_inferences",
            "real_scientific_executions",
            "verified_scientific_archives",
            "quantum_shots"
        )
    }

    assert totals == {
        "real_model_inferences": 72,
        "real_scientific_executions": 21,
        "verified_scientific_archives": 20,
        "quantum_shots": 28672
    }, totals

    report = {
        "experiment": "EXP 040-AB",
        "qualification_method": METHOD,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "candidate_release": "v1.0.0",
        "stable_baseline": "v0.5.0",
        "qualified_source_commit": REFERENCE_COMMIT,
        "qualified_source_branch": REFERENCE_BRANCH,
        "tracked_files_qualified": len(tracked_before),
        "tracked_file_sha256": tracked_before,
        "global_benchmark_sha256": benchmark_before,
        "historical_evidence_sha256":
            HISTORICAL_EVIDENCE,
        "system_fingerprint": system_before,
        "model": baseline["model"],
        "model_digest": baseline["model_digest"],
        "runtime_version": baseline["runtime_version"],
        "initial_resources": initial,
        "final_resources": final,
        "permanent_tests_passed": PERMANENT_TESTS,
        "new_permanent_tests_in_exp040": 0,
        "new_permanent_tests_since_v0.5.0": 138,
        "historical_test_metadata_preserved": True,
        "global_regression_executed": True,
        "operational_protocols_replayed": len(replays),
        "operational_protocols_passed": len(replays),
        "qualified_tools": 6,
        "qualified_instruments": 4,
        "maximum_qualified_plan_steps": 8,
        "maximum_qualified_ghz_qubits": 26,
        **totals,
        "replays": replays,
        "qualification_elapsed_seconds":
            perf_counter() - started,
        "source_integrity_verified": True,
        "historical_evidence_preserved": True,
        "production_memories_preserved": True,
        "model_idle_verified": True,
        "dependency_check_passed": True,
        "system_fingerprint_verified": True,
        "experimental_reference_approval_used": True,
        "interactive_human_approval_performed": False,
        "general_user_intent_accuracy_qualified": False,
        "autonomous_plan_generation_qualified": False,
        "persistent_resume_qualified": False,
        "concurrent_execution_qualified": False,
        "physical_qpu_execution_performed": False,
        "unrestricted_autonomous_execution": False,
        "cross_platform_qualification_performed": False,
        "release_publication_performed": False,
        "operational_validation_passed": True
    }

    serialized = json.dumps(
        report,
        indent=4,
        ensure_ascii=False,
        allow_nan=False
    )

    with DESTINATION.open(
        "x", encoding="utf-8"
    ) as file:

        file.write(serialized + "\n")

    print("\n=== FINAL GLOBAL QUALIFICATION ===")

    for key in (
        "permanent_tests_passed",
        "operational_protocols_replayed",
        "operational_protocols_passed",
        "real_model_inferences",
        "real_scientific_executions",
        "verified_scientific_archives",
        "qualified_tools",
        "qualified_instruments",
        "maximum_qualified_plan_steps",
        "maximum_qualified_ghz_qubits",
        "quantum_shots",
        "tracked_files_qualified"
    ):

        print(f"{key}: {report[key]}")

    print("Qualification duration:", round(
        report["qualification_elapsed_seconds"], 3
    ), "seconds")

    print("Unified scientific interface: PASS")
    print("Scientific intent and decision: PASS")
    print("Semi-autonomous orchestration: PASS")
    print("Operational robustness: PASS")
    print("Historical evidence: PASS")
    print("Production memories: PASS")
    print("Source integrity: PASS")
    print("Model unloading: PASS")
    print("Report SHA256:", checksum(DESTINATION))
    print("GLOBAL OPERATIONAL VALIDATION: True")


if __name__ == "__main__":
    main()
