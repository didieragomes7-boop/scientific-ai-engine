import csv
import math
import hashlib
import statistics

from decimal import Decimal, localcontext
from pathlib import Path
from collections import Counter


DATASET_SHA256 = (
    "1ac3a44aa66562fa201882ac6e7fd550ac186df3586c0478095df4c77c529710"
)

DATASET_DOI = "10.7483/OPENDATA.CMS.4M97.3SQ9"

COLUMNS = (
    "Type", "Run", "Event",
    "E1", "px1", "py1", "pz1",
    "pt1", "eta1", "phi1", "Q1",
    "E2", "px2", "py2", "pz2",
    "pt2", "eta2", "phi2", "Q2", "M"
)

WINDOWS = {
    "Jpsi": (2.8, 3.4),
    "psi2S": (3.55, 3.85),
    "Upsilon": (8.5, 11.0),
    "Z": (80.0, 100.0)
}


def checksum(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def number(value):
    result = Decimal(value)

    if not result.is_finite():
        raise ValueError("Nonfinite numerical data")

    return result


def resolution(value):
    # Conservative allowance of one displayed decimal unit.
    return Decimal(1).scaleb(value.as_tuple().exponent)


def reconstruct(row):

    with localcontext() as context:

        context.prec = 50

        components = []

        for key in ("E", "px", "py", "pz"):

            first = number(row[key + "1"])
            second = number(row[key + "2"])

            if key == "E" and (first <= 0 or second <= 0):
                raise ValueError("Invalid muon energy")

            central = first + second
            radius = resolution(first) + resolution(second)

            components.append((central, radius))

        energy, px, py, pz = [
            value for value, _ in components
        ]

        mass_squared = energy**2 - px**2 - py**2 - pz**2

        energy_low = max(
            Decimal(0), energy - components[0][1]
        )

        energy_high = energy + components[0][1]

        lower_squared = energy_low**2
        upper_squared = energy_high**2

        for value, radius in components[1:]:

            minimum = max(Decimal(0), abs(value) - radius)
            maximum = abs(value) + radius

            lower_squared -= maximum**2
            upper_squared -= minimum**2

        published = number(row["M"])

        if published <= 0:
            raise ValueError("Invalid published mass")

        published_low = max(
            Decimal(0), published - resolution(published)
        )

        published_high = published + resolution(published)

        compatible = (
            upper_squared >= published_low**2
            and lower_squared <= published_high**2
        )

        mass = (
            mass_squared.sqrt()
            if mass_squared >= 0 else None
        )

        return {
            "mass_gev": float(mass) if mass is not None else None,
            "published_mass_gev": float(published),
            "absolute_error_gev": (
                float(abs(mass - published))
                if mass is not None else None
            ),
            "rounding_compatible": compatible
        }


def analyze_dataset(source, output):

    source = Path(source)
    output = Path(output)

    if source.stat().st_size > 32 * 1024 * 1024:
        raise ValueError("Oversized dataset")

    if checksum(source) != DATASET_SHA256:
        raise ValueError("Unexpected CMS dataset digest")

    errors = []
    masses = []
    identities = set()

    charge_counts = Counter()
    type_counts = Counter()

    incompatible = []
    incompatible_count = 0

    negative_mass_squared = 0
    duplicates = 0

    bins = [0] * 1200
    opposite_sign_bins = [0] * 1200

    outside_histogram = 0

    windows = {
        name: {"all": 0, "opposite_sign": 0}
        for name in WINDOWS
    }

    with source.open(
        encoding="utf-8-sig", newline=""
    ) as stream, output.open(
        "x", encoding="utf-8", newline=""
    ) as target:

        reader = csv.DictReader(stream)

        headers = tuple(
            name.strip() for name in (reader.fieldnames or ())
        )

        if len(headers) != len(set(headers)):
            raise ValueError("Duplicate CMS columns")

        if headers != COLUMNS:
            raise ValueError("Unexpected CMS schema")

        reader.fieldnames = list(headers)

        writer = csv.writer(target)

        writer.writerow([
            "row_id", "run", "event",
            "charge1", "charge2",
            "published_mass_gev",
            "reconstructed_mass_gev",
            "absolute_error_gev",
            "rounding_compatible"
        ])

        count = 0

        for count, row in enumerate(reader, 1):

            if None in row or any(v is None for v in row.values()):
                raise ValueError(f"Malformed row: {count}")

            identity = (int(row["Run"]), int(row["Event"]))

            if identity in identities:
                duplicates += 1

            identities.add(identity)

            q1 = number(row["Q1"])
            q2 = number(row["Q2"])

            if q1 not in (-1, 1) or q2 not in (-1, 1):
                raise ValueError("Unexpected muon charge")

            opposite = q1 * q2 == -1

            charge_counts[
                "opposite_sign" if opposite else "same_sign"
            ] += 1

            type_counts[row["Type"]] += 1

            result = reconstruct(row)

            mass = result["mass_gev"]
            error = result["absolute_error_gev"]

            if not result["rounding_compatible"]:

                incompatible_count += 1

                if len(incompatible) < 20:
                    incompatible.append({
                        "row_id": count,
                        **result
                    })

            if mass is None:
                negative_mass_squared += 1

            else:

                masses.append(mass)
                errors.append(error)

                if 0 <= mass < 120:

                    index = min(1199, int(mass * 10))

                    bins[index] += 1

                    if opposite:
                        opposite_sign_bins[index] += 1

                else:
                    outside_histogram += 1

                for name, (low, high) in WINDOWS.items():

                    if low <= mass < high:

                        windows[name]["all"] += 1

                        if opposite:
                            windows[name]["opposite_sign"] += 1

            writer.writerow([
                count, *identity, int(q1), int(q2),
                result["published_mass_gev"],
                mass, error,
                int(result["rounding_compatible"])
            ])

    if count != 100000:
        raise ValueError("Unexpected dataset event count")

    if not masses:
        raise ValueError("No reconstructed masses")

    if sum(bins) + outside_histogram != len(masses):
        raise ValueError("Histogram accounting failure")

    errors.sort()

    for name, (low, high) in WINDOWS.items():

        indices = [
            i for i in range(1200)
            if low <= (i + 0.5) / 10 < high
        ]

        peak = max(
            indices, key=lambda i: opposite_sign_bins[i]
        )

        windows[name]["window_gev"] = [low, high]

        windows[name]["maximum_bin_center_gev"] = (
            (peak + 0.5) / 10
            if opposite_sign_bins[peak] else None
        )

        windows[name]["maximum_bin_count"] = (
            opposite_sign_bins[peak]
        )

    return {
        "instrument": "CMS Open Data",
        "analysis_method": "cms_dimuon_reconstruction_v1",
        "dataset_doi": DATASET_DOI,
        "dataset_sha256": DATASET_SHA256,
        "recorded_year": 2010,
        "input_events": count,
        "reconstructed_events": len(masses),
        "negative_mass_squared_events": negative_mass_squared,
        "unique_run_event_pairs": len(identities),
        "duplicate_run_event_pairs": duplicates,
        "charge_counts": dict(charge_counts),
        "muon_type_counts": dict(type_counts),
        "rounding_compatible_events": count - incompatible_count,
        "rounding_incompatible_events": incompatible_count,
        "rounding_incompatible_examples": incompatible,
        "mass_statistics_gev": {
            "minimum": min(masses),
            "maximum": max(masses),
            "mean": statistics.mean(masses),
            "median": statistics.median(masses)
        },
        "absolute_error_gev": {
            "mean": statistics.mean(errors),
            "median": statistics.median(errors),
            "p95": errors[math.ceil(0.95 * len(errors)) - 1],
            "maximum": errors[-1]
        },
        "histogram_bin_width_gev": 0.1,
        "histogram_range_gev": [0, 120],
        "histogram_counts": bins,
        "opposite_sign_histogram_counts": opposite_sign_bins,
        "events_outside_histogram": outside_histogram,
        "resonance_windows": windows,
        "output_csv_path": str(output),
        "output_csv_sha256": checksum(output),
        "source_integrity_verified": True,
        "histogram_accounting_verified": True,
        "reconstruction_consistency_passed": (
            incompatible_count == 0
            and negative_mass_squared == 0
        ),
        "precision_physics_measurement": False
    }
