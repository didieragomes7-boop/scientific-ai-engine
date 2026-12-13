import argparse
import json

from core.engine import ScientificEngine


def main():
    parser = argparse.ArgumentParser(
        description="Scientific AI Engine V0.1.0"
    )

    parser.add_argument("task")
    args = parser.parse_args()

    engine = ScientificEngine()
    result = engine.execute(args.task)

    print(json.dumps(result, indent=4))


if __name__ == "__main__":
    main()
