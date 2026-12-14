import csv
import math
import hashlib
import statistics
from pathlib import Path


MAX_EVENTS = 1000
MAX_DATA_BYTES = 1048576


def validate_request(request):

    limits = {
        "events": (1, MAX_EVENTS),
        "energy_mev": (1000, 1000),
        "thickness_mm": (1, 1),
        "seed": (1, 10000)
    }

    if type(request) is not dict or set(request) != set(limits):
        raise ValueError("Invalid Geant4 request")

    for key, (low, high) in limits.items():
        value = request[key]

        if type(value) is not int or not low <= value <= high:
            raise ValueError(f"Invalid {key}")

    return dict(request)


def read_detector_data(path, expected_events):

    path = Path(path)

    if type(expected_events) is not int or not 1 <= expected_events <= MAX_EVENTS:
        raise ValueError("Invalid event count")

    if path.stat().st_size > MAX_DATA_BYTES:
        raise ValueError("Oversized detector data")

    events = []

    with path.open(newline="", encoding="utf-8") as stream:

        reader = csv.DictReader(stream)

        if reader.fieldnames != [
            "event_id", "energy_deposit_mev", "steps"
        ]:
            raise ValueError("Invalid detector schema")

        for index, row in enumerate(reader, 1):

            if index > expected_events:
                raise ValueError("Unexpected event count")

            if None in row or any(v is None for v in row.values()):
                raise ValueError("Malformed detector record")

            event_id = int(row["event_id"])
            energy = float(row["energy_deposit_mev"])
            steps = int(row["steps"])

            if event_id != index:
                raise ValueError("Invalid event identity")

            if not math.isfinite(energy) or energy < 0:
                raise ValueError("Invalid energy deposit")

            if steps < 1:
                raise ValueError("Missing detector steps")

            events.append({
                "event_id": event_id,
                "energy_deposit_mev": energy,
                "steps": steps
            })

    if len(events) != expected_events:
        raise ValueError("Event count mismatch")

    deposits = [e["energy_deposit_mev"] for e in events]

    total = math.fsum(deposits)

    if not math.isfinite(total) or total <= 0:
        raise ValueError("No valid detector energy deposition")

    return {
        "event_count": len(events),
        "events": events,
        "statistics": {
            "mean_mev": statistics.mean(deposits),
            "median_mev": statistics.median(deposits),
            "stddev_mev": (
                statistics.stdev(deposits)
                if len(deposits) > 1 else None
            ),
            "minimum_mev": min(deposits),
            "maximum_mev": max(deposits),
            "total_mev": total
        },
        "csv_sha256": hashlib.sha256(path.read_bytes()).hexdigest()
    }
