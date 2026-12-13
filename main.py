import argparse
import json

from core.engine import ScientificEngine


def main():

    parser = argparse.ArgumentParser(
        description="Scientific AI Engine V0.2.0-dev"
    )

    parser.add_argument("task")

    parser.add_argument(
        "--device",
        type=str.upper,
        choices=["CPU", "GPU", "AUTO"],
        default="CPU"
    )

    parser.add_argument(
        "--qubits",
        type=int,
        default=None
    )

    parser.add_argument(
        "--shots",
        type=int,
        default=1024
    )

    parser.add_argument(
        "--theta",
        type=float,
        default=90.0,
        help="Rotation angle in degrees"
    )

    parser.add_argument(
        "--precision",
        choices=["single", "double"],
        default="double"
    )

    parser.add_argument(
        "--cpu-threads",
        type=int,
        default=None,
        help="Maximum CPU threads for explicit CPU execution"
    )

    parser.add_argument(
        "--plan",
        action="store_true",
        help="Plan a scientific task without executing it"
    )

    args = parser.parse_args()

    engine = ScientificEngine()

    result = engine.execute(
        task=args.task,
        device=args.device,
        qubits=args.qubits,
        shots=args.shots,
        theta=args.theta,
        precision=args.precision,
        cpu_threads=args.cpu_threads,
        plan_only=args.plan
    )

    print(json.dumps(result, indent=4))

    return (
        0 if result["status"] in ("success", "planned")
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(main())
