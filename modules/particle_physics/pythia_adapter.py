import json
import os
import subprocess
import signal
import tempfile

from pathlib import Path

from .pythia_contract import validate_request, validate_result


def run_pythia(request):
    request = validate_request(request)

    lab = Path.home() / "scientific-lab"
    micromamba = lab / "bin/micromamba"
    worker = Path(__file__).resolve().with_name("pythia_worker.py")

    if not micromamba.is_file():
        raise RuntimeError("Scientific environment unavailable")

    env = dict(os.environ)
    env["MAMBA_ROOT_PREFIX"] = str(lab / "mamba")
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)

    with tempfile.TemporaryDirectory(prefix="pythia-") as directory:
        work = Path(directory)
        inputs = work / "request.json"
        outputs = work / "result.json"
        log = work / "worker.log"

        inputs.write_text(json.dumps(request))

        command = [
            str(micromamba), "run", "-n", "hep",
            "python", str(worker), str(inputs), str(outputs)
        ]

        with log.open("wb") as stream:
            process = subprocess.Popen(
                command,
                cwd=work,
                env=env,
                stdout=stream,
                stderr=subprocess.STDOUT,
                start_new_session=True
            )

            try:
                process.wait(timeout=180)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
                raise RuntimeError("PYTHIA execution timed out")

        if process.returncode != 0:
            with log.open("rb") as stream:
                stream.seek(max(0, log.stat().st_size - 4096))
                details = stream.read().decode(errors="replace")
            raise RuntimeError(f"PYTHIA worker failed: {details}")

        if not outputs.is_file() or outputs.stat().st_size > 1048576:
            raise RuntimeError("Missing or oversized PYTHIA result")

        result = json.loads(outputs.read_text())

        if result["request"] != request:
            raise ValueError("Scientific request mismatch")

        if result["process"] != "pp_non_diffractive":
            raise ValueError("Unexpected physics process")

        validate_result(result)

        return result
