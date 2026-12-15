import csv
import math
import statistics

from pathlib import Path
from collections import Counter

from .cms_dimuon import (
    DATASET_SHA256,
    DATASET_DOI,
    COLUMNS,
    WINDOWS,
    checksum
)


MUON_MASS_GEV = 0.1056583755
COLLISION_ENERGY_GEV = 7000.0

# Exploratory numerical review threshold.
MASS_REVIEW_THRESHOLD_GEV = 0.01


def stable_mass(pt1, eta1, phi1, pt2, eta2, phi2):

    values = (pt1, eta1, phi1, pt2, eta2, phi2)

    if not all(math.isfinite(v) for v in values):
        raise ValueError("Nonfinite kinematics")

    if pt1 < 0 or pt2 < 0:
        raise ValueError("Negative transverse momentum")

    m2 = MUON_MASS_GEV**2

    mt1 = math.hypot(pt1, MUON_MASS_GEV)
    mt2 = math.hypot(pt2, MUON_MASS_GEV)

    y1 = math.asinh(pt1 * math.sinh(eta1) / mt1)
    y2 = math.asinh(pt2 * math.sinh(eta2) / mt2)

    dy = y1 - y2
    dphi = phi1 - phi2

    difference = (
        m2 * (pt1**2 + pt2**2) + m2**2
    ) / (mt1 * mt2 + pt1 * pt2)

    mass_squared = 2*m2 + 2*(
        difference
        + 2*mt1*mt2*math.sinh(dy/2)**2
        + 2*pt1*pt2*math.sin(dphi/2)**2
    )

    mass = math.sqrt(mass_squared)

    if not math.isfinite(mass):
        raise ValueError("Nonfinite reconstructed mass")

    return mass


def reconstruct_event(row):

    values = [
        float(row[key])
        for key in (
            "pt1", "eta1", "phi1",
            "pt2", "eta2", "phi2"
        )
    ]

    mass = stable_mass(*values)

    published = float(row["M"])
    e1 = float(row["E1"])
    e2 = float(row["E2"])

    if not all(
        math.isfinite(v) and v > 0
        for v in (published, e1, e2)
    ):
        raise ValueError("Invalid energy or reference mass")

    q1 = float(row["Q1"])
    q2 = float(row["Q2"])

    if q1 not in (-1, 1) or q2 not in (-1, 1):
        raise ValueError("Invalid muon charge")

    error = abs(mass - published)

    pt1, eta1, _, pt2, eta2, _ = values

    inferred_energy = (
        math.hypot(
            pt1 * math.cosh(eta1), MUON_MASS_GEV
        )
        + math.hypot(
            pt2 * math.cosh(eta2), MUON_MASS_GEV
        )
    )

    if not math.isfinite(inferred_energy):
        raise ValueError("Nonfinite inferred energy")

    flags = []

    if (
        e1 + e2 > COLLISION_ENERGY_GEV
        or inferred_energy > COLLISION_ENERGY_GEV
    ):
        flags.append("collision_energy_budget_exceeded")

    if error > MASS_REVIEW_THRESHOLD_GEV:
        flags.append("mass_reference_difference")

    return {
        "mass_gev": mass,
        "published_mass_gev": published,
        "absolute_error_gev": error,
        "opposite_sign": q1 * q2 == -1,
        "measured_pair_energy_gev": e1 + e2,
        "inferred_pair_energy_gev": inferred_energy,
        "quality_flags": flags,
        "screening_passed": not flags
    }


def error_statistics(errors):

    ordered = sorted(errors)

    return {
        "count": len(ordered),
        "mean_gev": statistics.mean(ordered),
        "median_gev": statistics.median(ordered),
        "p95_gev": ordered[
            math.ceil(0.95 * len(ordered)) - 1
        ],
        "maximum_gev": ordered[-1]
    }


def analyze_stable_dataset(source, output):

    source = Path(source)
    output = Path(output)

    if source.stat().st_size > 32 * 1024 * 1024:
        raise ValueError("Oversized CMS dataset")

    if checksum(source) != DATASET_SHA256:
        raise ValueError("Unexpected dataset digest")

    errors = []
    screened_errors = []

    identities = set()
    flags = Counter()
    charges = Counter()

    flagged_events = []

    histograms = {
        "all": [0] * 1200,
        "opposite_sign": [0] * 1200,
        "screened": [0] * 1200,
        "screened_opposite_sign": [0] * 1200
    }

    outside = Counter()

    with source.open(
        encoding="utf-8-sig", newline=""
    ) as stream, output.open(
        "x", encoding="utf-8", newline=""
    ) as target:

        reader = csv.DictReader(stream)

        headers = tuple(
            name.strip() for name in reader.fieldnames
        )

        if headers != COLUMNS:
            raise ValueError("Unexpected CMS schema")

        reader.fieldnames = list(headers)

        writer = csv.writer(target)

        writer.writerow([
            "row_id", "run", "event",
            "mass_gev", "published_mass_gev",
            "absolute_error_gev", "opposite_sign",
            "screening_passed", "quality_flags"
        ])

        count = 0

        for count, row in enumerate(reader, 1):

            if None in row or any(v is None for v in row.values()):
                raise ValueError("Malformed CMS row")

            identity = (int(row["Run"]), int(row["Event"]))

            if identity in identities:
                raise ValueError("Duplicate run/event pair")

            identities.add(identity)

            result = reconstruct_event(row)

            mass = result["mass_gev"]
            error = result["absolute_error_gev"]
            opposite = result["opposite_sign"]
            screened = result["screening_passed"]

            errors.append(error)

            charges[
                "opposite_sign" if opposite else "same_sign"
            ] += 1

            categories = ["all"]

            if opposite:
                categories.append("opposite_sign")

            if screened:

                screened_errors.append(error)
                categories.append("screened")

                if opposite:
                    categories.append("screened_opposite_sign")

            else:

                flags.update(result["quality_flags"])

                flagged_events.append({
                    "row_id": count,
                    "run": identity[0],
                    "event": identity[1],
                    **result
                })

            for category in categories:

                if 0 <= mass < 120:

                    index = min(1199, int(mass * 10))

                    histograms[category][index] += 1

                else:
                    outside[category] += 1

            writer.writerow([
                count, *identity, mass,
                result["published_mass_gev"],
                error, int(opposite),
                int(screened),
                ";".join(result["quality_flags"])
            ])

    if count != 100000:
        raise ValueError("Unexpected event count")

    if count != len(screened_errors) + len(flagged_events):
        raise ValueError("Screening accounting failure")

    expected = {
        "all": count,
        "opposite_sign": charges["opposite_sign"],
        "screened": len(screened_errors),
        "screened_opposite_sign": (
            charges["opposite_sign"]
            - sum(
                e["opposite_sign"]
                for e in flagged_events
            )
        )
    }

    for category, total in expected.items():

        if sum(histograms[category]) + outside[category] != total:
            raise ValueError("Histogram accounting failure")

    resonance_windows = {}

    for name, (low, high) in WINDOWS.items():

        indices = [
            i for i in range(1200)
            if low <= (i + 0.5)/10 < high
        ]

        data = histograms["screened_opposite_sign"]

        peak = max(indices, key=lambda i: data[i])

        resonance_windows[name] = {
            "window_gev": [low, high],
            "screened_opposite_sign_count": sum(
                data[i] for i in indices
            ),
            "maximum_bin_center_gev": (
                (peak + 0.5)/10 if data[peak] else None
            ),
            "maximum_bin_count": data[peak]
        }

    return {
        "instrument": "CMS Open Data",
        "analysis_method": "cms_stable_reconstruction_v2",
        "dataset_doi": DATASET_DOI,
        "dataset_sha256": DATASET_SHA256,
        "input_events": count,
        "reconstructed_events": len(errors),
        "screening_passed_events": len(screened_errors),
        "flagged_event_count": len(flagged_events),
        "quality_flag_counts": dict(flags),
        "flagged_events": flagged_events,
        "charge_counts": dict(charges),
        "error_statistics": error_statistics(errors),
        "screened_error_statistics": error_statistics(
            screened_errors
        ),
        "histogram_bin_width_gev": 0.1,
        "histogram_range_gev": [0, 120],
        "histograms": histograms,
        "events_outside_histogram": dict(outside),
        "category_counts": expected,
        "resonance_windows": resonance_windows,
        "collision_energy_gev": COLLISION_ENERGY_GEV,
        "mass_review_threshold_gev": MASS_REVIEW_THRESHOLD_GEV,
        "output_csv_path": str(output),
        "output_csv_sha256": checksum(output),
        "source_integrity_verified": True,
        "histogram_accounting_verified": True,
        "all_rows_preserved": True,
        "precision_physics_measurement": False
    }
