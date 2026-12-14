import os
import re
import sys
import tempfile
import subprocess

from pathlib import Path

from .madgraph_lhe import read_lhe


MADGRAPH_COMMIT = "a5b17913ef0b6e1c872016f94d0fb610207dab47"


def validate_request(request):

    if type(request) is not dict or set(request) != {
        "events", "energy_gev", "seed"
    }:
        raise ValueError("Invalid MadGraph request")

    limits = {
        "events": (100, 100),
        "energy_gev": (100, 100),
        "seed": (1, 10000)
    }

    for key, (low, high) in limits.items():

        value = request[key]

        if type(value) is not int or not low <= value <= high:
            raise ValueError(f"Invalid {key}")

    return dict(request)


def run_madgraph(request):

    request = validate_request(request)

    lab = Path.home() / "scientific-lab"
    mg = lab / "software/mg5amcnlo"

    commit = subprocess.check_output(
        ["git", "-C", str(mg), "rev-parse", "HEAD"],
        text=True
    ).strip()

    if commit != MADGRAPH_COMMIT:
        raise RuntimeError("Unqualified MadGraph version")

    work = Path(tempfile.mkdtemp(
        prefix="madgraph-",
        dir=lab / "logs"
    ))

    process = work / "process"

    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)

    def execute(command, directory, name, timeout):

        log = work / name

        with log.open("wb") as stream:

            status = subprocess.run(
                ["timeout", "--kill-after=10s",
                 str(timeout), *command],
                cwd=directory,
                env=env,
                stdout=stream,
                stderr=subprocess.STDOUT
            )

        if status.returncode != 0:
            raise RuntimeError(
                f"MadGraph failed: {status.returncode}; log: {log}"
            )

    commands = work / "process.mg5"

    commands.write_text(
        "import model sm\n"
        "generate e+ e- > mu+ mu-\n"
        f"output {process}\n"
        "quit\n"
    )

    execute(
        [sys.executable, str(mg / "bin/mg5_aMC"), str(commands)],
        work, "generation.log", 180
    )

    card = process / "Cards/run_card.dat"
    content = card.read_text()

    parameters = {
        "nevents": request["events"],
        "iseed": request["seed"],
        "lpp1": 0,
        "lpp2": 0,
        "ebeam1": 50.0,
        "ebeam2": 50.0
    }

    for key, value in parameters.items():

        content, count = re.subn(
            rf"(?m)^[ \t]*[^#!\n=]+=\s*{key}\b[^\n]*",
            f" {value} = {key}",
            content
        )

        if count != 1:
            raise RuntimeError(f"Invalid run card: {key}")

    card.write_text(content)

    execute(
        [sys.executable, "bin/generate_events",
         "run_01", "-f", "--laststep=parton"],
        process, "execution.log", 600
    )

    files = list(
        (process / "Events").rglob("unweighted_events.lhe.gz")
    )

    if len(files) != 1:
        raise RuntimeError("Unexpected LHE output count")

    result = read_lhe(files[0], request["events"])

    return {
        "instrument": "MadGraph5_aMC@NLO",
        "instrument_commit": commit,
        "process": "ee_to_mumu",
        "request": request,
        "lhe_path": str(files[0]),
        **result
    }
