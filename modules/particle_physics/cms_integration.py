import json
import tempfile

from pathlib import Path
from functools import partial

from core.engine import ScientificEngine
from core.module_registry import ModuleSpec, TaskSpec
from core.module_runtime import PreparedTask

from .root_integration import (
    HEP_ANALYSIS_MODULE, prepare_analysis_task
)

from .cms_adapter import (
    run_cms, validate_request, resolve_source,
    validate_root_summary, require, checksum,
    ARTIFACT_LIMIT
)

from .cms_reconstruction import analyze_stable_dataset


EXPERIMENTAL_HEP_MODULE = ModuleSpec(
    name="particle_physics",
    description="Particle simulation and experimental data analysis",
    tasks=HEP_ANALYSIS_MODULE.tasks + (
        TaskSpec(
            name="cms_dimuon_analysis",
            description="Reconstruct and analyze CMS dimuon data",
            input_names=("dataset_path", "dataset_sha256")
        ),
    )
)


def validate_cms_result(request, result):

    require(
        validate_request(result["request"]) == request,
        "Scientific request mismatch"
    )

    source = resolve_source(request)

    logs = (Path.home() / "scientific-lab/logs").resolve()

    reconstruction = result["reconstruction"]
    artifacts = result["artifacts"]

    names = {
        "stable_dimuons.csv",
        "cms_dimuons.root",
        "cms_mass_spectrum.png",
        "root_analysis.json"
    }

    require(set(artifacts) == names, "Artifact set mismatch")

    paths = {}

    for name in names:

        entry = artifacts[name]
        path = Path(entry["path"]).resolve(strict=True)

        require(
            path.is_relative_to(logs)
            and path.name == name
            and path.is_file()
            and 0 < path.stat().st_size <= ARTIFACT_LIMIT,
            "Invalid artifact location or size"
        )

        require(
            checksum(path) == entry["sha256"],
            f"Artifact digest mismatch: {name}"
        )

        paths[name] = path

    require(
        len({path.parent for path in paths.values()}) == 1,
        "Mixed analysis workspaces"
    )

    require(
        Path(reconstruction["output_csv_path"]).resolve()
        == paths["stable_dimuons.csv"],
        "Reconstructed CSV path mismatch"
    )

    require(
        reconstruction["output_csv_sha256"]
        == artifacts["stable_dimuons.csv"]["sha256"],
        "Reconstructed CSV digest mismatch"
    )

    # Recompute the complete reconstruction for readback validation.
    with tempfile.TemporaryDirectory(prefix="cms-validation-") as work:

        verified = analyze_stable_dataset(
            source, Path(work) / "stable_dimuons.csv"
        )

        require(
            {k: v for k, v in verified.items()
             if k != "output_csv_path"}
            == {k: v for k, v in reconstruction.items()
                if k != "output_csv_path"},
            "CMS reconstruction readback mismatch"
        )

    summary = json.loads(
        paths["root_analysis.json"].read_text()
    )

    require(
        summary == result["root_analysis"],
        "ROOT summary readback mismatch"
    )

    require(
        summary["root_file_sha256"]
        == artifacts["cms_dimuons.root"]["sha256"],
        "ROOT artifact digest mismatch"
    )

    require(
        summary["spectrum_png_sha256"]
        == artifacts["cms_mass_spectrum.png"]["sha256"],
        "Spectrum digest mismatch"
    )

    worker = Path(__file__).resolve().with_name(
        "cms_root_worker.py"
    )

    require(
        result["worker_sha256"] == checksum(worker),
        "ROOT worker source mismatch"
    )

    validation = validate_root_summary(
        summary, reconstruction
    )

    require(
        result["validation"] == validation,
        "Validation envelope mismatch"
    )

    return {
        **validation,
        "reconstruction_recomputed": True,
        "artifacts_sha256_verified": True
    }


def prepare_experimental_task(task, *, inputs):

    if task != "cms_dimuon_analysis":
        return prepare_analysis_task(task, inputs=inputs)

    request = validate_request(inputs)

    return PreparedTask(
        run=partial(run_cms, request),
        validate=partial(validate_cms_result, request)
    )


def enable_experimental_hep(engine):

    if not isinstance(engine, ScientificEngine):
        raise TypeError("ScientificEngine required")

    engine.module_registry.register(EXPERIMENTAL_HEP_MODULE)

    engine.module_runtime.register(
        "particle_physics", prepare_experimental_task
    )

    return engine
