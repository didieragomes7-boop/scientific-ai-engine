import json

from datetime import datetime, timezone
from uuid import uuid4

from core.workflow import (
    compile_workflow,
    resolve_step_inputs
)


def utc_timestamp():

    return datetime.now(timezone.utc).isoformat()


def check_record(record, expected_task):

    if type(record) is not dict:

        return "Invalid execution record"

    if record.get("task") != expected_task:

        return "Unexpected execution task"

    if record.get("status") != "success":

        return "Scientific execution did not succeed"

    if type(record.get("result")) is not dict:

        return "Missing scientific result"

    validation = record.get("validation")

    if (
        type(validation) is not dict
        or validation.get("passed") is not True
    ):

        return "Scientific validation not confirmed"

    memory_id = record.get("memory_id")

    if (
        "memory_error" in record
        or type(memory_id) is not int
        or memory_id < 1
    ):

        return "Scientific persistence not confirmed"

    return None


def execute_workflow(engine, specification):

    # Compile the entire structural contract before
    # executing any scientific operation.

    plan = compile_workflow(
        specification,
        engine.module_registry
    )

    bound_modules = set(
        engine.module_runtime.bound_modules()
    )

    for step in plan.steps:

        if step.module not in bound_modules:

            raise ValueError(
                f"Unbound workflow module: {step.module}"
            )

    report = {
        "schema_version": 1,
        "run_id": uuid4().hex,
        "workflow_id": plan.workflow_id,
        "workflow_fingerprint": plan.fingerprint(),
        "workflow": plan.to_dict(),
        "started_at": utc_timestamp(),
        "status": "running",
        "total_steps": len(plan.steps),
        "attempted_steps": 0,
        "completed_steps": 0,
        "skipped_steps": 0,
        "steps": [],
        "failure": None
    }

    completed_results = {}

    for step in plan.steps:

        entry = {
            "step_id": step.step_id,
            "module": step.module,
            "task": step.task
        }

        if report["failure"] is not None:

            entry["status"] = "skipped"
            entry["reason"] = "Previous step failed"

            report["skipped_steps"] += 1
            report["steps"].append(entry)

            continue

        report["attempted_steps"] += 1

        try:

            resolved_inputs = resolve_step_inputs(
                step,
                completed_results
            )

            entry["resolved_inputs"] = json.loads(
                json.dumps(
                    resolved_inputs,
                    allow_nan=False
                )
            )

            record = engine.execute(
                step.task,
                task_inputs=resolved_inputs
            )

            failure = check_record(
                record,
                step.task
            )

            # Isolate returned records and ensure
            # that the workflow remains JSON-compatible.

            entry["record"] = json.loads(
                json.dumps(
                    record,
                    allow_nan=False
                )
            )

        except Exception as error:

            failure = (
                f"{type(error).__name__}: {error}"
            )

        if failure is None:

            entry["status"] = "success"

            completed_results[step.step_id] = (
                entry["record"]["result"]
            )

            report["completed_steps"] += 1

        else:

            entry["status"] = "failed"
            entry["reason"] = failure

            report["failure"] = {
                "step_id": step.step_id,
                "reason": failure
            }

        report["steps"].append(entry)

    report["status"] = (
        "success"
        if report["failure"] is None
        else "failed"
    )

    report["finished_at"] = utc_timestamp()

    # Individual scientific operations are persisted
    # by ScientificEngine. The aggregate report is
    # returned to the caller, not yet stored separately.

    return report



def execute_archived_workflow(engine, specification):

    from memory.workflow_memory import WorkflowMemory

    report = execute_workflow(
        engine,
        specification
    )

    try:

        archive = WorkflowMemory(
            engine.memory.db_path
        )

        receipt = archive.save(report)

    except Exception as error:

        receipt = {
            "status": "error",
            "message": f"{type(error).__name__}: {error}"
        }

    report["workflow_persistence"] = receipt

    return report
