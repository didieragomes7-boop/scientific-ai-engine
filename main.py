import argparse
import json

from core.engine import ScientificEngine
from modules.catalog import build_registry


def main():

    parser = argparse.ArgumentParser(
        description="Scientific AI Engine V0.3.0-dev"
    )

    parser.add_argument("task", nargs="?")

    parser.add_argument(
        "--list-modules",
        action="store_true",
        help="List registered modules and task capabilities"
    )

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

    parser.add_argument(
        "--inputs",
        type=json.loads,
        default=None,
        help="Scientific task inputs as a JSON object"
    )

    args = parser.parse_args()

    if args.inputs is not None and type(args.inputs) is not dict:
        parser.error("--inputs requires a JSON object")

    if args.list_modules:

        if (
            args.task is not None
            or args.plan
            or args.inputs is not None
        ):

            parser.error(
                "--list-modules cannot execute or plan a task"
            )

        print(json.dumps(
            build_registry().catalog(),
            indent=4
        ))

        return 0

    if args.task is None:

        parser.error("A scientific task is required")

    engine = ScientificEngine()

    result = engine.execute(
        task=args.task,
        device=args.device,
        qubits=args.qubits,
        shots=args.shots,
        theta=args.theta,
        precision=args.precision,
        cpu_threads=args.cpu_threads,
        plan_only=args.plan,
        task_inputs=args.inputs
    )

    print(json.dumps(result, indent=4))

    return (
        0 if result["status"] in ("success", "planned")
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(main())
