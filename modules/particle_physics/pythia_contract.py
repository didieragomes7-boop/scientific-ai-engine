import math

MAX_EVENTS = 1000
ENERGY_GEV = 7000
ENERGY_TOLERANCE = 0.007
CHARGE_TOLERANCE = 1e-6


def validate_request(request):
    if type(request) is not dict or set(request) != {
        "events", "energy_gev", "seed"
    }:
        raise ValueError("Invalid PYTHIA request")

    limits = {
        "events": (1, MAX_EVENTS),
        "energy_gev": (ENERGY_GEV, ENERGY_GEV),
        "seed": (1, 900000000)
    }

    for key, (low, high) in limits.items():
        value = request[key]
        if type(value) is not int or not low <= value <= high:
            raise ValueError(f"Invalid {key}")

    return dict(request)


def validate_result(result):
    request = validate_request(result["request"])
    events = result["event_summaries"]

    if result["instrument"] != "PYTHIA 8":
        raise ValueError("Unexpected instrument")

    if type(events) is not list or len(events) != request["events"]:
        raise ValueError("Event count mismatch")

    residuals = []

    for index, event in enumerate(events, 1):
        if set(event) != {
            "event_id", "multiplicity", "energy",
            "px", "py", "pz", "charge"
        }:
            raise ValueError("Invalid event structure")

        if type(event["event_id"]) is not int or event["event_id"] != index:
            raise ValueError("Invalid event identity")

        if type(event["multiplicity"]) is not int or event["multiplicity"] < 1:
            raise ValueError("Invalid multiplicity")

        for key in ("energy", "px", "py", "pz", "charge"):
            value = event[key]
            if type(value) not in (int, float) or not math.isfinite(value):
                raise ValueError("Invalid numerical result")

        residuals.append({
            "energy": abs(event["energy"] - request["energy_gev"]),
            "momentum": math.hypot(
                event["px"], event["py"], event["pz"]
            ),
            "charge": abs(event["charge"] - 2)
        })

    energy = max(r["energy"] for r in residuals)
    momentum = max(r["momentum"] for r in residuals)
    charge = max(r["charge"] for r in residuals)

    return {
        "method": "pp_final_state_conservation_v1",
        "passed": (
            energy <= ENERGY_TOLERANCE
            and momentum <= ENERGY_TOLERANCE
            and charge <= CHARGE_TOLERANCE
        ),
        "events_checked": len(events),
        "max_energy_residual_gev": energy,
        "max_momentum_residual_gev_c": momentum,
        "max_charge_residual_e": charge
    }
