import gzip
import math
import hashlib
import xml.etree.ElementTree as ET

from pathlib import Path


MAX_LHE_BYTES = 8 * 1024 * 1024
MOMENTUM_TOLERANCE = 1e-5


def require(condition, message):
    if not condition:
        raise ValueError(message)


def rows(text):
    return [
        line.split()
        for line in (text or "").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]


def read_lhe(path, expected_events):

    path = Path(path)

    require(
        type(expected_events) is int
        and 1 <= expected_events <= 1000,
        "Invalid expected event count"
    )

    require(
        path.stat().st_size <= MAX_LHE_BYTES,
        "Oversized compressed LHE file"
    )

    with gzip.open(path, "rb") as stream:
        raw = stream.read(MAX_LHE_BYTES + 1)

    require(len(raw) <= MAX_LHE_BYTES, "Oversized LHE data")

    root = ET.fromstring(raw)

    require(root.tag == "LesHouchesEvents", "Invalid LHE root")

    init = root.find("init")

    require(init is not None, "Missing LHE initialization")

    initialization = rows(init.text)
    beams = initialization[0]

    require(
        sorted(map(int, beams[:2])) == [-11, 11],
        "Unexpected incoming beams"
    )

    require(
        list(map(float, beams[2:4])) == [50.0, 50.0],
        "Unexpected beam energy"
    )

    require(
        len(initialization) - 1 == int(beams[9]),
        "Invalid subprocess count"
    )

    subprocesses = []

    for line in initialization[1:]:

        sigma, error = map(float, line[:2])

        require(
            math.isfinite(sigma) and sigma >= 0
            and math.isfinite(error) and error >= 0,
            "Invalid cross-section data"
        )

        subprocesses.append({
            "cross_section_pb": sigma,
            "integration_error_pb": error
        })

    cross_section = math.fsum(
        p["cross_section_pb"] for p in subprocesses
    )

    require(
        math.isfinite(cross_section) and cross_section > 0,
        "Invalid total cross section"
    )

    events = []

    for index, event in enumerate(root.findall("event"), 1):

        data = rows(event.text)
        count = int(data[0][0])
        particles = data[1:count + 1]

        require(len(particles) == count, "Incomplete event")

        incoming = [p for p in particles if int(p[1]) == -1]
        outgoing = [p for p in particles if int(p[1]) == 1]

        require(
            sorted(int(p[0]) for p in incoming) == [-11, 11],
            "Invalid incoming particles"
        )

        require(
            sorted(int(p[0]) for p in outgoing) == [-13, 13],
            "Invalid outgoing particles"
        )

        vectors = []

        for particle in incoming + outgoing:

            vector = list(map(float, particle[6:10]))

            require(
                len(vector) == 4
                and all(math.isfinite(v) for v in vector)
                and vector[3] > 0,
                "Invalid four-momentum"
            )

            vectors.append(vector)

        for vector in vectors[:2]:
            require(
                abs(vector[3] - 50.0) < MOMENTUM_TOLERANCE,
                "Invalid incoming energy"
            )

        residual = max(
            abs(
                math.fsum(v[k] for v in vectors[:2])
                - math.fsum(v[k] for v in vectors[2:])
            )
            for k in range(4)
        )

        require(
            residual < MOMENTUM_TOLERANCE,
            "Four-momentum conservation failure"
        )

        events.append({
            "event_id": index,
            "max_four_momentum_residual": residual,
            "muons": [
                {
                    "pdg_id": int(p[0]),
                    "px": v[0],
                    "py": v[1],
                    "pz": v[2],
                    "energy": v[3]
                }
                for p, v in zip(outgoing, vectors[2:])
            ]
        })

    require(
        len(events) == expected_events,
        "Unexpected event count"
    )

    return {
        "cross_section_pb": cross_section,
        "subprocesses": subprocesses,
        "event_count": len(events),
        "events": events,
        "max_four_momentum_residual": max(
            e["max_four_momentum_residual"] for e in events
        ),
        "lhe_sha256": hashlib.sha256(path.read_bytes()).hexdigest()
    }
