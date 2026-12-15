import json

from pathlib import Path
from functools import partial

from core.engine import ScientificEngine
from core.module_registry import ModuleSpec, TaskSpec
from core.module_runtime import PreparedTask

from .geant4_integration import HEP_MODULE, prepare_hep_task
from .geant4_data import read_detector_data

from .root_adapter import (
    run_root,
    validate_request,
    validate_analysis,
    checksum,
    require,
    MAX_ARTIFACT_BYTES
)


HEP_ANALYSIS_MODULE = ModuleSpec(
    name="particle_physics",
    description="Particle simulation and scientific analysis",
    tasks=HEP_MODULE.tasks + (
        TaskSpec(
            name="root_detector_analysis",
            description="Analyze validated detector energy deposits",
            input_names=("csv_path", "csv_sha256", "events")
        ),
    )
)


def validate_root_result(request, result):

    require(
        validate_request(result["request"]) == request,
        "Scientific request mismatch"
    )

    logs = (Path.home() / "scientific-lab/logs").resolve()

    source = Path(request["csv_path"]).resolve(strict=True)

    require(
        source.is_relative_to(logs)
        and source.name == "events.csv",
        "Invalid source location"
    )

    detector = read_detector_data(source, request["events"])

    require(
        detector["csv_sha256"] == request["csv_sha256"],
        "Source integrity mismatch"
    )

    analysis = Path(result["analysis_path"]).resolve(strict=True)
    artifact = Path(result["root_path"]).resolve(strict=True)

    require(
        analysis.is_relative_to(logs)
        and artifact.is_relative_to(logs)
        and analysis.parent == artifact.parent
        and analysis.name == "analysis.json"
        and artifact.name == "detector_analysis.root",
        "Invalid analysis artifact location"
    )

    for path in (analysis, artifact):
        require(
            path.is_file()
            and 0 < path.stat().st_size <= MAX_ARTIFACT_BYTES,
            "Invalid analysis artifact size"
        )

    require(
        checksum(analysis) == result["analysis_sha256"],
        "Analysis digest mismatch"
    )

    require(
        checksum(artifact) == result["root_file_sha256"],
        "ROOT artifact digest mismatch"
    )

    worker = Path(__file__).resolve().with_name("root_worker.py")

    require(
        checksum(worker) == result["worker_sha256"],
        "Worker source mismatch"
    )

    report = json.loads(analysis.read_text())

    require(
        report["analysis_method"] == "root_detector_analysis_v1",
        "Unexpected analysis method"
    )

    envelope = {
        "request", "root_path", "analysis_path",
        "analysis_sha256", "worker_sha256", "validation"
    }

    require(
        {k: v for k, v in result.items() if k not in envelope}
        == report,
        "Analysis readback mismatch"
    )

    validation = validate_analysis(report, detector, request)

    require(
        result["validation"] == validation,
        "Validation mismatch"
    )

    return {
        **validation,
        "analysis_sha256_verified": True,
        "root_file_sha256_verified": True,
        "worker_sha256_verified": True
    }


def prepare_analysis_task(task, *, inputs):

    if task != "root_detector_analysis":
        return prepare_hep_task(task, inputs=inputs)

    request = validate_request(inputs)

    return PreparedTask(
        run=partial(run_root, request),
        validate=partial(validate_root_result, request)
    )


def enable_hep_with_root(engine):

    if not isinstance(engine, ScientificEngine):
        raise TypeError("ScientificEngine required")

    engine.module_registry.register(HEP_ANALYSIS_MODULE)

    engine.module_runtime.register(
        "particle_physics", prepare_analysis_task
    )

    return engine
