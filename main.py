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
        choices=["CPU", "GPU"],
        default="CPU",
        help="Quantum simulation device"
    )

    args = parser.parse_args()

    engine = ScientificEngine()

    result = engine.execute(
        args.task,
        device=args.device
    )

    print(json.dumps(result, indent=4))


if __name__ == "__main__":
    main()
