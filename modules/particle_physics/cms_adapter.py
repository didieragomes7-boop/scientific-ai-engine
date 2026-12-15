import os
import json
import tempfile
import subprocess

from pathlib import Path

from .cms_dimuon import DATASET_SHA256, checksum
from .cms_reconstruction import analyze_stable_dataset


ARTIFACT_LIMIT = 32 * 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_request(request):

    require(
        type(request) is dict
        and set(request) == {"dataset_path", "dataset_sha256"},
        "Invalid CMS request"
    )

    path = request["dataset_path"]

    require(
        type(path) is str
        and 0 < len(path) <= 4096
        and "\x00" not in path
        and Path(path).is_absolute(),
        "Invalid dataset path"
    )

    require(
        request["dataset_sha256"] == DATASET_SHA256,
        "Unqualified CMS dataset"
    )

    return dict(request)


def resolve_source(request):

    logs = (Path.home() / "scientific-lab/logs").resolve()

    source = Path(request["dataset_path"]).resolve(strict=True)

    require(
        source.is_relative_to(logs)
        and source.name == "cms_dimuon.csv"
        and source.is_file(),
        "Dataset outside permitted workspace"
    )

    require(
        0 < source.stat().st_size <= ARTIFACT_LIMIT,
        "Invalid dataset size"
    )

    require(
        checksum(source) == request["dataset_sha256"],
        "Dataset digest mismatch"
    )

    return source


def validate_root_summary(summary, reconstruction):

    require(
        summary["instrument"] == "ROOT"
        and summary["instrument_version"] == "6.40.04",
        "Unexpected ROOT instrument"
    )

    require(
        summary["source_csv_sha256"]
        == reconstruction["output_csv_sha256"],
        "Reconstructed dataset digest mismatch"
    )

    require(
        summary["tree_entries"] == reconstruction["input_events"],
        "TTree event count mismatch"
    )

    require(
        summary["flagged_tree_entries"]
        == reconstruction["flagged_event_count"],
        "Flagged event count mismatch"
    )

    require(
        summary["tree_readback_verified"] is True
        and summary["histogram_readback_verified"] is True,
        "Missing ROOT readback verification"
    )

    require(
        set(summary["histograms"])
        == set(reconstruction["histograms"]),
        "Histogram category mismatch"
    )

    for name, counts in reconstruction["histograms"].items():

        observed = summary["histograms"][name]

        require(
            observed["counts"] == counts,
            f"ROOT histogram mismatch: {name}"
        )

        require(
            observed["underflow"] == 0
            and observed["overflow"]
                == reconstruction["events_outside_histogram"].get(name, 0)
            and observed["entries"]
                == reconstruction["category_counts"][name],
            f"Histogram accounting failure: {name}"
        )

    return {
        "method": "cms_root_cross_validation_v1",
        "passed": True,
        "events_checked": summary["tree_entries"],
        "histograms_checked": len(summary["histograms"]),
        "flagged_events_preserved": summary["flagged_tree_entries"],
        "source_integrity_verified": True
    }


def run_cms(request):

    request = validate_request(request)
    source = resolve_source(request)

    lab = Path.home() / "scientific-lab"
    micromamba = lab / "bin/micromamba"

    if not micromamba.is_file():
        raise RuntimeError("ROOT environment unavailable")

    work = Path(tempfile.mkdtemp(
        prefix="cms-engine-", dir=lab / "logs"
    ))

    reconstruction = analyze_stable_dataset(
        source, work / "stable_dimuons.csv"
    )

    worker = Path(__file__).resolve().with_name(
        "cms_root_worker.py"
    )

    env = dict(os.environ)
    env["MAMBA_ROOT_PREFIX"] = str(lab / "mamba")

    for key in ("PYTHONPATH", "PYTHONHOME", "PYTHONOPTIMIZE"):
        env.pop(key, None)

    log = work / "root_analysis.log"

    with log.open("wb") as stream:

        status = subprocess.run(
            [
                "timeout", "--kill-after=10s", "180",
                str(micromamba), "run", "-n", "hep",
                "python", "-E", str(worker)
            ],
            cwd=work,
            env=env,
            stdout=stream,
            stderr=subprocess.STDOUT
        )

    if status.returncode != 0:
        raise RuntimeError(
            f"CMS ROOT failed: {status.returncode}; log: {log}"
        )

    artifacts = {}

    for name in (
        "stable_dimuons.csv",
        "cms_dimuons.root",
        "cms_mass_spectrum.png",
        "root_analysis.json"
    ):

        path = work / name

        require(
            path.is_file()
            and 0 < path.stat().st_size <= ARTIFACT_LIMIT,
            f"Invalid artifact: {name}"
        )

        artifacts[name] = {
            "path": str(path),
            "sha256": checksum(path)
        }

    summary = json.loads(
        (work / "root_analysis.json").read_text()
    )

    validation = validate_root_summary(
        summary, reconstruction
    )

    require(
        artifacts["cms_dimuons.root"]["sha256"]
        == summary["root_file_sha256"],
        "ROOT artifact digest mismatch"
    )

    require(
        artifacts["cms_mass_spectrum.png"]["sha256"]
        == summary["spectrum_png_sha256"],
        "Spectrum artifact digest mismatch"
    )

    return {
        "request": request,
        "reconstruction": reconstruction,
        "root_analysis": summary,
        "artifacts": artifacts,
        "worker_sha256": checksum(worker),
        "validation": validation
    }
