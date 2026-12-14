from functools import partial

from core.engine import ScientificEngine
from core.module_registry import ModuleSpec, TaskSpec
from core.module_runtime import PreparedTask

from .pythia_adapter import run_pythia
from .pythia_contract import validate_request, validate_result


PARTICLE_PHYSICS_MODULE = ModuleSpec(
    name="particle_physics",
    description="Controlled high-energy particle collision simulation",
    tasks=(
        TaskSpec(
            name="pythia_pp_collision",
            description="Simulate non-diffractive proton-proton collisions",
            input_names=("events", "energy_gev", "seed")
        ),
    )
)


def prepare_particle_physics_task(task, *, inputs):

    if task != "pythia_pp_collision":
        raise ValueError("Unsupported particle physics task")

    request = validate_request(inputs)

    def validate(result):

        if result["request"] != request:
            raise ValueError("Scientific request mismatch")

        if result["process"] != "pp_non_diffractive":
            raise ValueError("Unexpected physics process")

        return validate_result(result)

    return PreparedTask(
        run=partial(run_pythia, request),
        validate=validate
    )


def enable_pythia(engine):

    if not isinstance(engine, ScientificEngine):
        raise TypeError("ScientificEngine required")

    engine.module_registry.register(
        PARTICLE_PHYSICS_MODULE
    )

    engine.module_runtime.register(
        "particle_physics",
        prepare_particle_physics_task
    )

    return engine
