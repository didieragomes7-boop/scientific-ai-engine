from core.module_runtime import PreparedTask


def prepare_resource_task(task, *, resource_manager):

    if task != "resource_scan":

        raise ValueError("Unsupported infrastructure task")

    return PreparedTask(
        run=lambda: resource_manager.scan()
    )


def prepare_memory_task(task, *, memory):

    if task != "history":

        raise ValueError("Unsupported memory task")

    return PreparedTask(
        run=lambda: memory.history()
    )
