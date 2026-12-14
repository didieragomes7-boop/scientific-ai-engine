import hashlib

from pathlib import Path
from functools import partial

from core.engine import ScientificEngine
from core.module_registry import ModuleSpec, TaskSpec
from core.module_runtime import PreparedTask

from .madgraph_integration import (
    EXTENDED_PARTICLE_PHYSICS_MODULE,
    prepare_combined_task
)

from .geant4_adapter import GEANT4_VERSION, run_geant4
from .geant4_data import validate_request, read_detector_data


HEP_MODULE = ModuleSpec(
    name="particle_physics",
    description="Particle generation and detector simulation",
    tasks=EXTENDED_PARTICLE_PHYSICS_MODULE.tasks + (
        TaskSpec(
            name="geant4_silicon_detector",
            description="Simulate muon energy deposition in silicon",
            input_names=(
                "events", "energy_mev", "thickness_mm", "seed"
            )
        ),
    )
)


def native_source_hashes():

    native = Path(__file__).resolve().with_name("geant4_native")

    return {
        name: hashlib.sha256(
            (native / name).read_bytes()
        ).hexdigest()
        for name in ("CMakeLists.txt", "detector.cc")
    }


def validate_geant4_result(request, result):

    expected = {
        "instrument": "Geant4",
        "instrument_version": GEANT4_VERSION,
        "process": "muon_silicon_energy_deposition",
        "physics_list": "FTFP_BERT",
        "particle_pdg_id": 13,
        "material": "G4_Si"
    }

    for key, value in expected.items():
        if result.get(key) != value:
            raise ValueError(f"Invalid detector metadata: {key}")

    if validate_request(result["request"]) != request:
        raise ValueError("Scientific request mismatch")

    if result["native_source_sha256"] != native_source_hashes():
        raise ValueError("Native source mismatch")

    verified = read_detector_data(
        result["csv_path"], request["events"]
    )

    for key, value in verified.items():
        if result.get(key) != value:
            raise ValueError(f"Detector data mismatch: {key}")

    return {
        "method": "geant4_detector_readback_v1",
        "passed": True,
        "events_checked": verified["event_count"],
        "mean_deposit_mev": verified["statistics"]["mean_mev"],
        "csv_sha256_verified": True,
        "native_source_sha256_verified": True
    }


def prepare_hep_task(task, *, inputs):

    if task != "geant4_silicon_detector":
        return prepare_combined_task(task, inputs=inputs)

    request = validate_request(inputs)

    return PreparedTask(
        run=partial(run_geant4, request),
        validate=partial(validate_geant4_result, request)
    )


def enable_hep(engine):

    if not isinstance(engine, ScientificEngine):
        raise TypeError("ScientificEngine required")

    engine.module_registry.register(HEP_MODULE)
    engine.module_runtime.register("particle_physics", prepare_hep_task)

    return engine
