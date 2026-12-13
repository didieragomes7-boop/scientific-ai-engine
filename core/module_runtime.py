from dataclasses import dataclass
from collections.abc import Callable


@dataclass(frozen=True)
class PreparedTask:

    run: Callable
    validate: Callable | None = None

    def __post_init__(self):

        if not callable(self.run):

            raise TypeError("Execution callable required")

        if (
            self.validate is not None
            and not callable(self.validate)
        ):

            raise TypeError("Invalid validation callable")


class ModuleRuntime:

    def __init__(self, registry):

        self.registry = registry
        self._preparers = {}

    def register(self, module_name, prepare):

        names = {
            module.name
            for module in self.registry.modules()
        }

        if module_name not in names:

            raise ValueError("Unknown module")

        if module_name in self._preparers:

            raise ValueError("Module already bound")

        if not callable(prepare):

            raise TypeError("Module preparer must be callable")

        self._preparers[module_name] = prepare

    def prepare(self, task, **context):

        resolved = self.registry.resolve(task)

        if resolved is None:

            raise ValueError("Unknown scientific task")

        module, capability = resolved

        if module.name not in self._preparers:

            raise RuntimeError(
                f"Module {module.name} has no execution binding"
            )

        prepared = self._preparers[module.name](
            capability.name,
            **context
        )

        if not isinstance(prepared, PreparedTask):

            raise TypeError("Invalid prepared task")

        return prepared

    def bound_modules(self):

        return tuple(sorted(self._preparers))
