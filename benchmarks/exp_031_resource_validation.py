import hashlib
import json
import subprocess

from dataclasses import asdict, replace
from datetime import datetime, timezone
from pathlib import Path

from infrastructure.inference_policy import (
    InferenceResources,
    REFERENCE_MODEL,
    REFERENCE_DIGEST,
    REFERENCE_CONTEXT,
    OBSERVED_MODEL_VRAM_BYTES,
    plan_inference,
    plan_scientific_handoff
)


ROOT = Path(__file__).resolve().parents[1]

BASE_URL = "http://127.0.0.1:11434"

REFERENCE_PROBE = (
    ROOT / "results/exp_031_runtime_probe.json"
)

REFERENCE_SHA256 = (
    "56b66ccbfc8e14eb54765d1009d8c02ce74877d064818f1803e2418178fae021"
)

DESTINATION = (
    ROOT / "results/exp_031_resource_validation.json"
)


def checksum(path):

    with path.open("rb") as file:

        return hashlib.file_digest(
            file, "sha256"
        ).hexdigest()


def memory_snapshot():

    result = {}

    for name in (
        "memory/scientific_memory.db",
        "memory/performance_memory.db",
        "knowledge/scientific_knowledge.db"
    ):

        for suffix in ("", "-wal", "-shm", "-journal"):

            path = ROOT / (name + suffix)

            result[name + suffix] = (
                checksum(path)
                if path.exists()
                else None
            )

    return result


def api(endpoint):

    if endpoint not in (
        "/api/version",
        "/api/tags",
        "/api/ps"
    ):

        raise ValueError(
            "Unsupported read-only endpoint"
        )

    raw = subprocess.check_output(
        [
            "curl",
            "--noproxy", "*",
            "-fsS",
            "--max-time", "5",
            "--max-filesize", "1048576",
            BASE_URL + endpoint
        ],
        timeout=10
    )

    return json.loads(raw)


def host_available_mib():

    for line in Path(
        "/proc/meminfo"
    ).read_text().splitlines():

        if line.startswith("MemAvailable:"):

            return int(line.split()[1]) // 1024

    raise RuntimeError(
        "Host memory information unavailable"
    )


def collect_resources():

    version = api("/api/version")["version"]

    active = api("/api/ps")["models"]

    loaded_models = tuple(
        sorted(item["name"] for item in active)
    )

    raw = subprocess.check_output(
        [
            "nvidia-smi",
            "--query-gpu=name,memory.total,memory.free",
            "--format=csv,noheader,nounits"
        ],
        text=True,
        timeout=10
    ).strip().splitlines()

    if len(raw) != 1:

        raise RuntimeError(
            "Exactly one GPU required by reference policy"
        )

    name, total, free = (
        value.strip()
        for value in raw[0].split(",")
    )

    return InferenceResources(
        gpu_name=name,
        gpu_total_mib=int(total),
        gpu_free_mib=int(free),
        host_available_mib=host_available_mib(),
        runtime_version=version,
        loaded_models=loaded_models
    )


def main():

    if DESTINATION.exists():

        raise FileExistsError(DESTINATION)

    assert checksum(REFERENCE_PROBE) == REFERENCE_SHA256

    probe = json.loads(
        REFERENCE_PROBE.read_text(encoding="utf-8")
    )

    assert probe["runtime_probe_passed"] is True
    assert probe["model_digest"] == REFERENCE_DIGEST
    assert probe["context_length_requested"] == REFERENCE_CONTEXT

    assert (
        probe["model_vram_bytes"]
        == OBSERVED_MODEL_VRAM_BYTES
    )

    before = memory_snapshot()

    print("=== PERMANENT REGRESSION TESTS ===")

    completed = subprocess.run(
        [
            __import__("sys").executable,
            "-m", "unittest", "discover",
            "-s", "tests", "-q"
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=180
    )

    output = completed.stdout + completed.stderr

    print(output)

    assert completed.returncode == 0
    assert "Ran 447 tests" in output

    subprocess.run(
        [
            __import__("sys").executable,
            "-m", "pip", "check"
        ],
        check=True,
        timeout=60
    )

    print("=== LIVE RESOURCE INVENTORY ===")

    installed = [
        item
        for item in api("/api/tags")["models"]
        if item["name"] == REFERENCE_MODEL
    ]

    assert len(installed) == 1

    digest = installed[0]["digest"]

    resources = collect_resources()

    print(json.dumps(
        asdict(resources),
        indent=4
    ))

    print("=== LIVE INFERENCE PREFLIGHT ===")

    live = plan_inference(
        resources,
        model_digest=digest
    )

    print(json.dumps(live, indent=4))

    assert live["status"] == "eligible", live

    print("=== CONTROLLED RESOURCE BOUNDARIES ===")

    reference = replace(
        resources,
        gpu_free_mib=7326,
        host_available_mib=7000,
        loaded_models=()
    )

    cases = [
        (
            "reference_resources",
            reference,
            REFERENCE_DIGEST,
            4096,
            "eligible"
        ),
        (
            "exact_vram_boundary",
            replace(reference, gpu_free_mib=5558),
            REFERENCE_DIGEST,
            4096,
            "eligible"
        ),
        (
            "insufficient_vram",
            replace(reference, gpu_free_mib=5557),
            REFERENCE_DIGEST,
            4096,
            "blocked"
        ),
        (
            "insufficient_host_ram",
            replace(reference, host_available_mib=3071),
            REFERENCE_DIGEST,
            4096,
            "blocked"
        ),
        (
            "resident_model",
            replace(
                reference,
                loaded_models=("qwen2.5:7b",)
            ),
            REFERENCE_DIGEST,
            4096,
            "blocked"
        ),
        (
            "unqualified_context",
            reference,
            REFERENCE_DIGEST,
            8192,
            "blocked"
        ),
        (
            "unqualified_digest",
            reference,
            "0" * 64,
            4096,
            "blocked"
        ),
        (
            "unqualified_runtime",
            replace(
                reference,
                runtime_version="unknown"
            ),
            REFERENCE_DIGEST,
            4096,
            "blocked"
        )
    ]

    results = []

    for name, snapshot, digest, context, expected in cases:

        decision = plan_inference(
            snapshot,
            model_digest=digest,
            num_ctx=context
        )

        assert decision["status"] == expected

        assert decision == plan_inference(
            snapshot,
            model_digest=digest,
            num_ctx=context
        )

        results.append({
            "case": name,
            "expected_status": expected,
            "decision": decision,
            "passed": True
        })

        print(
            f"{name:26s} | "
            f"{decision['status']:8s} | PASS"
        )

    print("=== SCIENTIFIC HANDOFF POLICY ===")

    idle = plan_scientific_handoff(
        collect_resources()
    )

    resident = plan_scientific_handoff(
        replace(
            reference,
            loaded_models=(REFERENCE_MODEL,)
        )
    )

    assert idle["status"] == "eligible", idle
    assert resident["status"] == "blocked"

    assert idle[
        "scientific_resource_check_required"
    ] is True

    assert idle[
        "scientific_execution_authorized"
    ] is False

    assert memory_snapshot() == before

    assert checksum(REFERENCE_PROBE) == REFERENCE_SHA256

    report = {
        "experiment": "EXP 031-C",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "runtime_probe_sha256": REFERENCE_SHA256,
        "permanent_tests_passed": 447,
        "live_resources": asdict(resources),
        "live_inference_preflight": live,
        "controlled_cases": results,
        "validated_resource_cases": len(results),
        "scientific_handoff": {
            "idle": idle,
            "resident_model": resident
        },
        "scientific_handoff_cases": 2,
        "inference_executed": False,
        "scientific_calculation_executed": False,
        "memory_reserved": False,
        "concurrent_execution_qualified": False,
        "production_memories_preserved": True,
        "reference_probe_preserved": True,
        "resource_validation_passed": True
    }

    with DESTINATION.open(
        "x", encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False,
            allow_nan=False
        )

    print("=== FINAL RESOURCE QUALIFICATION ===")
    print("Permanent software tests: 447/447")
    print("Live inference preflight: PASS")
    print("Controlled resource cases: 8/8")
    print("Scientific handoff cases: 2/2")
    print("Production memories preserved: PASS")
    print("Reference inference evidence preserved: PASS")
    print("Report SHA256:", checksum(DESTINATION))
    print("RESOURCE VALIDATION: True")


if __name__ == "__main__":
    main()
