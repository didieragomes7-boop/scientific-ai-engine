import json
import os
import stat

from core.workflow import MAX_WORKFLOW_BYTES


def unique_object(pairs):

    result = {}

    for key, value in pairs:

        if key in result:

            raise ValueError(
                f"Duplicate JSON key: {key}"
            )

        result[key] = value

    return result


def reject_constant(value):

    raise ValueError(
        f"Invalid JSON constant: {value}"
    )


def load_workflow(path):

    descriptor = os.open(
        path,
        os.O_RDONLY | getattr(os, "O_NONBLOCK", 0)
    )

    with os.fdopen(descriptor, "rb") as file:

        metadata = os.fstat(file.fileno())

        if not stat.S_ISREG(metadata.st_mode):

            raise ValueError(
                "Regular workflow file required"
            )

        if metadata.st_size > MAX_WORKFLOW_BYTES:

            raise ValueError(
                "Workflow file exceeds 128 KiB"
            )

        data = file.read(MAX_WORKFLOW_BYTES + 1)

    if len(data) > MAX_WORKFLOW_BYTES:

        raise ValueError(
            "Workflow file exceeds 128 KiB"
        )

    try:

        specification = json.loads(
            data.decode("utf-8"),
            object_pairs_hook=unique_object,
            parse_constant=reject_constant
        )

    except (UnicodeError, RecursionError) as error:

        raise ValueError(
            "Invalid workflow JSON encoding or depth"
        ) from error

    if type(specification) is not dict:

        raise ValueError(
            "Workflow JSON object required"
        )

    return specification


def plan_report(plan):

    return {
        "status": "planned",
        "mode": "workflow_planning",
        "validation_scope": "structural",
        "execution_started": False,
        "total_steps": len(plan.steps),
        "workflow_fingerprint": plan.fingerprint(),
        "workflow": plan.to_dict(),
        "resolved_modules": [
            step.module
            for step in plan.steps
        ]
    }
