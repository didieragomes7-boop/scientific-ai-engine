import os
import hashlib
import tempfile
import subprocess

from pathlib import Path

from .geant4_data import validate_request, read_detector_data


GEANT4_VERSION = "11.4.3"


def run_geant4(request):

    request = validate_request(request)

    lab = Path.home() / "scientific-lab"
    micromamba = lab / "bin/micromamba"
    prefix = lab / "mamba/envs/geant4"

    native = Path(__file__).resolve().with_name("geant4_native")

    if not micromamba.is_file():
        raise RuntimeError("Geant4 environment unavailable")

    env = dict(os.environ)
    env["MAMBA_ROOT_PREFIX"] = str(lab / "mamba")
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)

    command = [str(micromamba), "run", "-n", "geant4"]

    version = subprocess.check_output(
        command + ["geant4-config", "--version"],
        env=env, text=True, timeout=30
    ).strip()

    if version != GEANT4_VERSION:
        raise RuntimeError("Unqualified Geant4 version")

    work = Path(tempfile.mkdtemp(
        prefix="geant4-", dir=lab / "logs"
    ))

    build = work / "build"

    def execute(args, name, timeout):

        log = work / name

        with log.open("wb") as stream:

            completed = subprocess.run(
                ["timeout", "--kill-after=10s",
                 str(timeout), *command, *args],
                cwd=work,
                env=env,
                stdout=stream,
                stderr=subprocess.STDOUT
            )

        if completed.returncode != 0:
            raise RuntimeError(
                f"Geant4 failed: {completed.returncode}; log: {log}"
            )

    execute([
        "cmake", "-S", str(native), "-B", str(build),
        f"-DCMAKE_PREFIX_PATH={prefix}",
        f"-DCMAKE_BUILD_RPATH={prefix / 'lib'}",
        "-DCMAKE_BUILD_TYPE=Release"
    ], "configure.log", 180)

    execute([
        "cmake", "--build", str(build), "--parallel", "2"
    ], "build.log", 300)

    execute([
        str(build / "silicon_detector"),
        str(request["events"]),
        str(request["seed"])
    ], "simulation.log", 300)

    csv_path = work / "events.csv"

    return {
        "instrument": "Geant4",
        "instrument_version": version,
        "process": "muon_silicon_energy_deposition",
        "physics_list": "FTFP_BERT",
        "particle_pdg_id": 13,
        "material": "G4_Si",
        "request": request,
        "csv_path": str(csv_path),
        "native_source_sha256": {
            name: hashlib.sha256(
                (native / name).read_bytes()
            ).hexdigest()
            for name in ("CMakeLists.txt", "detector.cc")
        },
        **read_detector_data(csv_path, request["events"])
    }
