import json
import math
import sys
from pathlib import Path

import pythia8

from pythia_contract import validate_request


request = validate_request(
    json.loads(Path(sys.argv[1]).read_text())
)

p = pythia8.Pythia()

settings = [
    "Print:quiet = on",
    "Beams:idA = 2212",
    "Beams:idB = 2212",
    f"Beams:eCM = {request['energy_gev']}",
    "SoftQCD:nonDiffractive = on",
    "Random:setSeed = on",
    f"Random:seed = {request['seed']}"
]

for setting in settings:
    if not p.readString(setting):
        raise RuntimeError(f"Rejected setting: {setting}")

if not p.init():
    raise RuntimeError("PYTHIA initialization failed")

events = []

for index in range(1, request["events"] + 1):

    if not p.next():
        raise RuntimeError(f"Event generation failed: {index}")

    particles = [
        (
            p.event[j].e(),
            p.event[j].px(),
            p.event[j].py(),
            p.event[j].pz(),
            p.event[j].charge()
        )
        for j in range(p.event.size())
        if p.event[j].isFinal()
    ]

    totals = [
        math.fsum(particle[k] for particle in particles)
        for k in range(5)
    ]

    events.append({
        "event_id": index,
        "multiplicity": len(particles),
        **dict(zip(
            ("energy", "px", "py", "pz", "charge"),
            totals
        ))
    })

result = {
    "instrument": "PYTHIA 8",
    "process": "pp_non_diffractive",
    "request": request,
    "event_summaries": events
}

Path(sys.argv[2]).write_text(
    json.dumps(result, allow_nan=False),
    encoding="utf-8"
)
