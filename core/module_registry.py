import re

from dataclasses import dataclass, asdict


def validate_identifier(value):

    if (
        type(value) is not str
        or re.fullmatch(r"[a-z][a-z0-9_]*", value) is None
    ):
        raise ValueError("Invalid identifier")


@dataclass(frozen=True)
class TaskSpec:

    name: str
    description: str
    supports_planning: bool = False
    default_qubits: int | None = None
    input_names: tuple[str, ...] = ()

    def __post_init__(self):

        validate_identifier(self.name)

        if (
            type(self.description) is not str
            or not self.description.strip()
        ):
            raise ValueError("Task description required")

        if type(self.supports_planning) is not bool:
            raise ValueError("Invalid planning capability")

        if type(self.input_names) is not tuple:
            raise ValueError("Invalid scientific input names")

        for name in self.input_names:
            validate_identifier(name)

        if len(set(self.input_names)) != len(self.input_names):
            raise ValueError("Duplicate scientific input names")

        if self.input_names and self.default_qubits is not None:
            raise ValueError("Incompatible input contracts")

        if self.default_qubits is not None:

            if (
                type(self.default_qubits) is not int
                or self.default_qubits < 1
            ):
                raise ValueError("Invalid default qubit count")


@dataclass(frozen=True)
class ModuleSpec:

    name: str
    description: str
    tasks: tuple[TaskSpec, ...]

    def __post_init__(self):

        validate_identifier(self.name)

        if (
            type(self.description) is not str
            or not self.description.strip()
        ):
            raise ValueError("Module description required")

        if (
            type(self.tasks) is not tuple
            or not self.tasks
            or any(
                not isinstance(task, TaskSpec)
                for task in self.tasks
            )
        ):
            raise ValueError("Invalid module tasks")

        names = [task.name for task in self.tasks]

        if len(names) != len(set(names)):
            raise ValueError("Duplicate task in module")


class ModuleRegistry:

    def __init__(self):

        self._modules = {}
        self._tasks = {}

    def register(self, module):

        if not isinstance(module, ModuleSpec):
            raise TypeError("ModuleSpec required")

        if module.name in self._modules:
            raise ValueError("Duplicate module")

        conflicts = [
            task.name
            for task in module.tasks
            if task.name in self._tasks
        ]

        if conflicts:

            raise ValueError(
                f"Duplicate registered tasks: {conflicts}"
            )

        self._modules[module.name] = module

        for task in module.tasks:

            self._tasks[task.name] = (module, task)

    def resolve(self, task_name):

        if type(task_name) is not str:
            return None

        return self._tasks.get(task_name)

    def modules(self):

        return tuple(
            self._modules[name]
            for name in sorted(self._modules)
        )

    def catalog(self):

        return {
            "schema_version": 2,
            "module_count": len(self._modules),
            "task_count": len(self._tasks),
            "modules": [
                asdict(module)
                for module in self.modules()
            ]
        }
