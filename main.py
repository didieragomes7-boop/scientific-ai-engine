import argparse
import json

from core.engine import ScientificEngine
from modules.catalog import build_registry
from core.workflow import compile_workflow
from core.workflow_executor import execute_archived_workflow
from core.workflow_cli import load_workflow, plan_report


def main():

    parser = argparse.ArgumentParser(
        description="Scientific AI Engine V0.3.0-dev"
    )

    parser.add_argument("task", nargs="?")

    parser.add_argument(
        "--workflow",
        help="Load a scientific workflow JSON file"
    )

    parser.add_argument(
        "--list-modules",
        action="store_true",
        help="List registered modules and task capabilities"
    )

    parser.add_argument(
        "--device",
        type=str.upper,
        choices=["CPU", "GPU", "AUTO"],
        default=argparse.SUPPRESS
    )

    parser.add_argument(
        "--qubits",
        type=int,
        default=argparse.SUPPRESS
    )

    parser.add_argument(
        "--shots",
        type=int,
        default=argparse.SUPPRESS
    )

    parser.add_argument(
        "--theta",
        type=float,
        default=argparse.SUPPRESS,
        help="Rotation angle in degrees"
    )

    parser.add_argument(
        "--precision",
        choices=["single", "double"],
        default=argparse.SUPPRESS
    )

    parser.add_argument(
        "--cpu-threads",
        type=int,
        default=argparse.SUPPRESS,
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
        default=argparse.SUPPRESS,
        help="Scientific task inputs as a JSON object"
    )

    args = parser.parse_args()

    task_defaults = {
        "device": "CPU",
        "qubits": None,
        "shots": 1024,
        "theta": 90.0,
        "precision": "double",
        "cpu_threads": None,
        "inputs": None
    }

    if args.workflow is not None:

        if args.task is not None or args.list_modules:

            parser.error(
                "--workflow cannot be combined with "
                "a task or --list-modules"
            )

        if any(
            hasattr(args, name)
            for name in task_defaults
        ):

            parser.error(
                "Individual task options are not "
                "supported with --workflow"
            )

        try:

            specification = load_workflow(
                args.workflow
            )

            plan = compile_workflow(
                specification,
                build_registry()
            )

        except (OSError, ValueError, RecursionError) as error:

            parser.error(
                f"Invalid workflow: {error}"
            )

        if args.plan:

            result = plan_report(plan)

        else:

            engine = ScientificEngine()

            result = execute_archived_workflow(
                engine,
                plan.to_dict()
            )

        print(json.dumps(
            result,
            indent=4,
            allow_nan=False
        ))

        if not args.plan:

            if result["workflow_persistence"]["status"] != "saved":

                return 1

        return (
            0 if result["status"] in (
                "success", "planned"
            )
            else 1
        )

    for name, value in task_defaults.items():

        if not hasattr(args, name):

            setattr(args, name, value)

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
