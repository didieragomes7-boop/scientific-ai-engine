import sys
import json

from pathlib import Path
from importlib.metadata import version

from qiskit_ibm_runtime import QiskitRuntimeService


def main():

    if version("qiskit-ibm-runtime") != "0.52.1":
        raise RuntimeError("Unexpected IBM Runtime version")

    job_id, output = sys.argv[1:]

    accounts = QiskitRuntimeService.saved_accounts()

    compatible = [
        account for account in accounts.values()
        if account.get("channel") in (
            "ibm_quantum_platform", "ibm_cloud"
        )
        and account.get("token")
    ]

    if len(compatible) != 1:
        raise RuntimeError("Ambiguous IBM account")

    service = QiskitRuntimeService(
        channel="ibm_quantum_platform",
        token=compatible[0]["token"],
        instance="open-instance",
        region="us-east"
    )

    # Read-only retrieval. No Sampler and no submission.
    job = service.job(job_id)

    if job.job_id() != job_id or job.status() != "DONE":
        raise RuntimeError("Unexpected job identity or status")

    backend = job.backend()

    result = job.result(timeout=90)

    if len(result) != 2:
        raise RuntimeError("Unexpected PUB count")

    counts = {}

    for basis, pub in zip(("Z", "X"), result):

        bits = pub.data.meas

        if bits.num_bits != 2 or bits.num_shots != 1024:
            raise RuntimeError("Unexpected measurement shape")

        raw = bits.get_counts()

        if not set(raw).issubset(("00", "01", "10", "11")):
            raise RuntimeError("Unexpected measurement outcome")

        counts[basis] = {
            state: int(raw.get(state, 0))
            for state in ("00", "01", "10", "11")
        }

    with Path(output).open("x") as stream:

        json.dump({
            "job_id": job.job_id(),
            "backend": backend.name,
            "backend_qubits": backend.num_qubits,
            "status": "DONE",
            "counts": counts
        }, stream, allow_nan=False)


if __name__ == "__main__":

    try:
        main()

    except Exception as error:

        # Do not export credentials or provider response bodies.
        print(
            "IBM retrieval failed:",
            type(error).__name__,
            file=sys.stderr
        )

        sys.exit(1)
