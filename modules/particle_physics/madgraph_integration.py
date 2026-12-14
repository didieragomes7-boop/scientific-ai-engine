from functools import partial
from pathlib import Path

from core.engine import ScientificEngine
from core.module_registry import ModuleSpec, TaskSpec
from core.module_runtime import PreparedTask

from .integration import (
    PARTICLE_PHYSICS_MODULE,
    prepare_particle_physics_task
)
from .madgraph_adapter import (
    MADGRAPH_COMMIT,
    run_madgraph,
    validate_request
)
from .madgraph_lhe import read_lhe


EXTENDED_PARTICLE_PHYSICS_MODULE = ModuleSpec(
    name="particle_physics",
    description="Controlled particle physics simulation",
    tasks=PARTICLE_PHYSICS_MODULE.tasks + (
        TaskSpec(
            name="madgraph_ee_collision",
            description="Generate electron-positron to dimuon events",
            input_names=("events", "energy_gev", "seed")
        ),
    )
)


def validate_madgraph_result(request, result):

    if result["instrument"] != "MadGraph5_aMC@NLO":
        raise ValueError("Unexpected instrument")

    if result["instrument_commit"] != MADGRAPH_COMMIT:
        raise ValueError("Unexpected instrument revision")

    if result["process"] != "ee_to_mumu":
        raise ValueError("Unexpected physics process")

    if validate_request(result["request"]) != request:
        raise ValueError("Scientific request mismatch")

    verified = read_lhe(
        Path(result["lhe_path"]),
        request["events"]
    )

    for key, value in verified.items():
        if result.get(key) != value:
            raise ValueError(f"LHE result mismatch: {key}")

    return {
        "method": "madgraph_lhe_readback_v1",
        "passed": True,
        "events_checked": verified["event_count"],
        "cross_section_pb": verified["cross_section_pb"],
        "max_four_momentum_residual":
            verified["max_four_momentum_residual"],
        "lhe_sha256_verified": True
    }


def prepare_combined_task(task, *, inputs):

    if task == "pythia_pp_collision":
        return prepare_particle_physics_task(task, inputs=inputs)

    if task != "madgraph_ee_collision":
        raise ValueError("Unsupported particle physics task")

    request = validate_request(inputs)

    return PreparedTask(
        run=partial(run_madgraph, request),
        validate=partial(validate_madgraph_result, request)
    )


def enable_particle_physics(engine):

    if not isinstance(engine, ScientificEngine):
        raise TypeError("ScientificEngine required")

    engine.module_registry.register(
        EXTENDED_PARTICLE_PHYSICS_MODULE
    )

    engine.module_runtime.register(
        "particle_physics",
        prepare_combined_task
    )

    return engine
