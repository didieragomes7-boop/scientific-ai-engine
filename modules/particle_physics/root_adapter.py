import os
import re
import json
import math
import hashlib
import tempfile
import statistics
import subprocess

from pathlib import Path

from .geant4_data import read_detector_data


ROOT_VERSION = "6.40.04"
MAX_ARTIFACT_BYTES = 8 * 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def checksum(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate_request(request):

    require(
        type(request) is dict and set(request) == {
            "csv_path", "csv_sha256", "events"
        },
        "Invalid ROOT request"
    )

    require(
        type(request["events"]) is int
        and 100 <= request["events"] <= 1000,
        "Invalid event count"
    )

    require(
        type(request["csv_path"]) is str
        and 0 < len(request["csv_path"]) <= 4096
        and "\x00" not in request["csv_path"]
        and Path(request["csv_path"]).is_absolute(),
        "Invalid source path"
    )

    require(
        type(request["csv_sha256"]) is str
        and re.fullmatch(
            r"[0-9a-f]{64}", request["csv_sha256"]
        ) is not None,
        "Invalid source digest"
    )

    return dict(request)


def validate_analysis(report, detector, request):

    require(
        report["instrument"] == "ROOT"
        and report["instrument_version"].replace("/", ".")
            == ROOT_VERSION
        and report["source_instrument"] == "Geant4",
        "Invalid ROOT metadata"
    )

    require(
        report["source_csv_sha256"] == request["csv_sha256"],
        "Source integrity mismatch"
    )

    require(
        report["event_count"] == request["events"],
        "Analysis event count mismatch"
    )

    deposits = [
        event["energy_deposit_mev"]
        for event in detector["events"]
    ]

    expected = {
        "mean_mev": statistics.mean(deposits),
        "population_stddev_mev": statistics.pstdev(deposits),
        "sample_stddev_mev": statistics.stdev(deposits),
        "median_mev": statistics.median(deposits),
        "minimum_mev": min(deposits),
        "maximum_mev": max(deposits),
        "total_mev": math.fsum(deposits)
    }

    for key, value in expected.items():

        observed = report[key]

        require(
            type(observed) in (int, float)
            and math.isfinite(observed)
            and math.isclose(
                observed, value,
                rel_tol=1e-10, abs_tol=1e-12
            ),
            f"Statistical mismatch: {key}"
        )

    upper = max(2.0, float(math.ceil(max(deposits)) + 1))

    require(
        report["histogram_bins"] == 100
        and report["histogram_range_mev"] == [0.0, upper],
        "Invalid histogram configuration"
    )

    histogram = report["histogram"]

    require(
        type(histogram) is list and len(histogram) == 100,
        "Invalid histogram structure"
    )

    counts = [0] * 100

    for energy in deposits:
        index = min(99, int(100 * energy / upper))
        counts[index] += 1

    for index, entry in enumerate(histogram):

        require(
            entry["bin"] == index + 1
            and type(entry["count"]) is int
            and entry["count"] == counts[index],
            "Histogram count mismatch"
        )

        require(
            math.isclose(
                entry["lower_mev"], index * upper / 100,
                abs_tol=1e-12
            )
            and math.isclose(
                entry["upper_mev"], (index + 1) * upper / 100,
                abs_tol=1e-12
            ),
            "Histogram edge mismatch"
        )

    for key in (
        "tree_readback_verified",
        "histogram_readback_verified",
        "independent_statistics_verified"
    ):
        require(report[key] is True, f"Missing validation: {key}")

    return {
        "method": "root_detector_cross_validation_v1",
        "passed": True,
        "events_checked": len(deposits),
        "statistics_verified": True,
        "histogram_counts_verified": True,
        "source_sha256_verified": True
    }


def run_root(request):

    request = validate_request(request)

    lab = Path.home() / "scientific-lab"
    logs = (lab / "logs").resolve()

    source = Path(request["csv_path"]).resolve(strict=True)

    require(
        source.is_relative_to(logs)
        and source.name == "events.csv"
        and source.is_file(),
        "Source outside permitted detector workspace"
    )

    detector = read_detector_data(source, request["events"])

    require(
        detector["csv_sha256"] == request["csv_sha256"],
        "Source digest mismatch"
    )

    micromamba = lab / "bin/micromamba"

    if not micromamba.is_file():
        raise RuntimeError("ROOT environment unavailable")

    worker = Path(__file__).resolve().with_name("root_worker.py")

    work = Path(tempfile.mkdtemp(
        prefix="root-", dir=logs
    ))

    target = work / "geant4_events.csv"
    target.write_bytes(source.read_bytes())

    require(
        checksum(target) == request["csv_sha256"],
        "Transferred data integrity mismatch"
    )

    env = dict(os.environ)
    env["MAMBA_ROOT_PREFIX"] = str(lab / "mamba")

    for key in ("PYTHONPATH", "PYTHONHOME", "PYTHONOPTIMIZE"):
        env.pop(key, None)

    log = work / "analysis.log"

    with log.open("wb") as stream:

        completed = subprocess.run(
            [
                "timeout", "--kill-after=10s", "180",
                str(micromamba), "run", "-n", "hep",
                "python", "-E", str(worker),
                str(request["events"])
            ],
            cwd=work,
            env=env,
            stdout=stream,
            stderr=subprocess.STDOUT
        )

    if completed.returncode != 0:
        raise RuntimeError(
            f"ROOT failed: {completed.returncode}; log: {log}"
        )

    analysis_path = work / "analysis.json"
    root_path = work / "detector_analysis.root"

    for path in (analysis_path, root_path):

        require(
            path.is_file()
            and 0 < path.stat().st_size <= MAX_ARTIFACT_BYTES,
            "Missing or oversized ROOT artifact"
        )

    report = json.loads(analysis_path.read_text())

    validation = validate_analysis(
        report, detector, request
    )

    require(
        checksum(root_path) == report["root_file_sha256"],
        "ROOT file integrity mismatch"
    )

    return {
        **report,
        "request": request,
        "root_path": str(root_path),
        "analysis_path": str(analysis_path),
        "analysis_sha256": checksum(analysis_path),
        "worker_sha256": checksum(worker),
        "validation": validation
    }
