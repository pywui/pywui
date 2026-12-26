"""`pytauri_plugins` is now `pywui_plugins`: this package gives its modules under their old name."""

import sys
import warnings
from importlib import import_module
from importlib.abc import Loader, MetaPathFinder
from importlib.machinery import ModuleSpec
from types import ModuleType
from typing import Optional

_OLD, _NEW = "pytauri_plugins", "pywui_plugins"


class _Alias(MetaPathFinder, Loader):
    """`pytauri_plugins.x` is the very module `pywui_plugins.x`, not a copy of it."""

    def find_spec(
        self, fullname: str, path: object = None, target: object = None
    ) -> Optional[ModuleSpec]:
        if not fullname.startswith(_OLD + "."):
            return None
        return ModuleSpec(fullname, self)

    def create_module(self, spec: ModuleSpec) -> ModuleType:
        module = import_module(_NEW + spec.name[len(_OLD) :])
        self._spec = module.__spec__
        return module

    def exec_module(self, module: ModuleType) -> None:
        module.__spec__ = self._spec  # the import system has just replaced it


warnings.warn(
    f"`{_OLD}` is now `{'pywui.plugins' if _NEW == 'pywui_plugins' else 'pywui'}`: "
    "run `pywui migrate` in your project (https://pywui.vercel.app/guide/migrate)",
    FutureWarning,
    stacklevel=2,
)
sys.meta_path.insert(0, _Alias())
sys.modules[__name__] = import_module(_NEW)
