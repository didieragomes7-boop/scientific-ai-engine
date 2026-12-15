import os
import json
import tempfile
import subprocess

from pathlib import Path
from functools import partial

from core.engine import ScientificEngine
from core.module_registry import ModuleSpec, TaskSpec
from core.module_runtime import PreparedTask

from .contract import (
    require, checksum, validate_request,
    load_evidence, analyze_counts
)


IBM_MODULE = ModuleSpec(
    name="ibm_quantum",
    description="Physical quantum job retrieval and validation",
    tasks=(
        TaskSpec(
            name="ibm_bell_job_analysis",
            description="Retrieve and validate a completed Bell job",
            input_names=("evidence_path", "evidence_sha256")
        ),
    )
)


def retrieve_job(job_id):

    python = Path.home() / "scientific-lab/services/bin/python"

    worker = Path(__file__).resolve().with_name("worker.py")

    require(python.is_file(), "IBM environment unavailable")

    env = dict(os.environ)

    for key in ("PYTHONPATH", "PYTHONHOME", "PYTHONOPTIMIZE"):
        env.pop(key, None)

    with tempfile.TemporaryDirectory(prefix="ibm-retrieval-") as work:

        output = Path(work) / "remote_result.json"

        completed = subprocess.run(
            [
                str(python), "-E", str(worker),
                job_id, str(output)
            ],
            cwd=work,
            env=env,
            capture_output=True,
            timeout=180
        )

        if completed.returncode != 0:
            raise RuntimeError("IBM read-only retrieval failed")

        checksum(output)

        return json.loads(output.read_text())


def compare_remote(report, remote):

    require(
        remote["job_id"] == report["job_id"]
        and remote["backend"] == report["backend"]
        and remote["backend_qubits"] == report["backend_qubits"]
        and remote["status"] == "DONE",
        "Remote job metadata mismatch"
    )

    calculated = analyze_counts(remote["counts"])

    for basis in ("Z", "X"):

        require(
            remote["counts"][basis]
            == report["measurements"][basis]["counts"],
            "Remote counts differ from historical evidence"
        )

    return calculated


def run_ibm(request):

    request = validate_request(request)

    report, _ = load_evidence(request)

    remote = retrieve_job(report["job_id"])

    calculated = compare_remote(report, remote)

    worker = Path(__file__).resolve().with_name("worker.py")

    return {
        "instrument": "IBM Quantum",
        "request": request,
        "remote_result": remote,
        "physical_qubits": report["physical_qubits"],
        "circuit_sha256": report["circuit_sha256"],
        "worker_sha256": checksum(worker),
        "analysis": calculated,
        "new_qpu_jobs_submitted": 0
    }


def validate_ibm_result(request, result):

    report, expected = load_evidence(request)

    require(
        result["instrument"] == "IBM Quantum"
        and result["request"] == request,
        "IBM result envelope mismatch"
    )

    require(
        result["physical_qubits"] == report["physical_qubits"]
        and result["circuit_sha256"] == report["circuit_sha256"],
        "Circuit provenance mismatch"
    )

    worker = Path(__file__).resolve().with_name("worker.py")

    require(
        result["worker_sha256"] == checksum(worker),
        "Worker source mismatch"
    )

    verified = compare_remote(
        report, result["remote_result"]
    )

    require(
        verified == expected == result["analysis"],
        "IBM scientific analysis mismatch"
    )

    require(
        result["new_qpu_jobs_submitted"] == 0,
        "Unexpected new QPU submission"
    )

    return {
        "method": "ibm_bell_job_validation_v1",
        "passed": True,
        "shots_checked": verified["total_shots"],
        "historical_evidence_verified": True,
        "remote_counts_match_verified": True,
        "witness_recomputed": True,
        "local_circuit_digest_verified": True
    }


def prepare_ibm_task(task, *, inputs):

    require(
        task == "ibm_bell_job_analysis",
        "Unknown IBM task"
    )

    request = validate_request(inputs)

    return PreparedTask(
        run=partial(run_ibm, request),
        validate=partial(validate_ibm_result, request)
    )


def enable_ibm_quantum(engine):

    if not isinstance(engine, ScientificEngine):
        raise TypeError("ScientificEngine required")

    engine.module_registry.register(IBM_MODULE)

    engine.module_runtime.register(
        "ibm_quantum", prepare_ibm_task
    )

    return engine
