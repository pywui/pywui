import sys
from os import getenv
from types import ModuleType
from typing import TYPE_CHECKING, Any, NoReturn

# See: <https://pypi.org/project/backports.entry-points-selectable/>
# and: <https://docs.python.org/3/library/importlib.metadata.html#entry-points>
# Deprecated: once we no longer support versions Python 3.9, we can remove this dependency.
if sys.version_info >= (3, 10):
    from importlib.metadata import EntryPoint, distribution, entry_points
else:
    from importlib_metadata import (
        EntryPoint,
        distribution,
        entry_points,  # pyright: ignore[reportUnknownVariableType]
    )

__all__ = ["EXT_MOD", "computer_module", "pywui_mod"]

_SPECIFIC_DIST = getenv("_PYWUI_DIST")
"""specify the package distribution name of a pywui app to load the extension module."""


def _load_ext_mod() -> ModuleType:
    # See: `crates/pywui/src/_post_init_pyi.py`.
    for name in ("pywui", "pytauri"):  # the name before 0.10
        if getattr(sys, f"_{name}_standalone", False):
            return sys.modules[f"__{name}_ext_mod__"]

    group = "pywui"
    name = "ext_mod"
    eps = (
        entry_points(group=group, name=name)
        if not _SPECIFIC_DIST
        else distribution(_SPECIFIC_DIST).entry_points.select(group=group, name=name)  # pyright: ignore[reportUnknownMemberType]
    )
    eps = tuple[EntryPoint, ...](eps)
    if len(eps) == 0 and not _SPECIFIC_DIST:
        # an app that compiles its own extension with the crate `pytauri-next` (< 0.10)
        eps = tuple[EntryPoint, ...](entry_points(group="pytauri", name=name))

    if len(eps) == 0:
        raise RuntimeError("No `pywui` entry point is found")
    elif len(eps) > 1:
        msg_list: list[tuple[str, str]] = []
        for ep in eps:
            # See: <https://packaging.python.org/en/latest/specifications/core-metadata/#core-metadata>
            # for more attributes of `dist`.
            name = ep.dist.name if ep.dist else "UNKNOWN"
            msg_list.append((name, repr(ep)))

        prefix = "\n    - "
        msg = prefix.join(f"{name}: {ep}" for name, ep in msg_list)
        raise RuntimeError(
            f"Exactly one `pywui` entry point is expected, but got:{prefix}{msg}"
        )

    ext_mod = eps[0].load()
    assert isinstance(ext_mod, ModuleType)

    return ext_mod


def _load_pywui_mod(ext_mod: ModuleType) -> ModuleType:
    try:
        pywui_mod = getattr(ext_mod, "pywui", None) or ext_mod.pytauri
    except AttributeError as e:
        raise RuntimeError(
            "submodule `pywui` is not found in the extension module"
        ) from e

    assert isinstance(pywui_mod, ModuleType)
    return pywui_mod


class _ComputerOnly(type):
    """Stands for a class that is not on phones: imported anywhere, an error once used."""

    def __getattr__(cls, name: str) -> "_ComputerOnly":
        if name.startswith("__"):
            raise AttributeError(name)
        return _ComputerOnly(f"{cls.__name__}.{name}", (), {})

    def __call__(cls, *_args: object, **_kwargs: object) -> NoReturn:
        raise RuntimeError(
            f"`{cls.__name__}` only exists on a computer: use it after `if is_desktop():` "
            "(`from pywui import is_desktop`)"
        )


class _Missing:
    def __getattr__(self, name: str) -> _ComputerOnly:
        return _ComputerOnly(name, (), {})


def computer_module(name: str) -> Any:
    """The module `name` of `pywui_mod`, or what stands for it on a phone.

    So that an app can import `pywui.tray` at the top of a file, on every system.
    """
    if (module := getattr(pywui_mod, name, None)) is not None:
        return module
    return _Missing()


if TYPE_CHECKING:
    EXT_MOD: ModuleType
    """The extension module of `pywui` app.

    It will be loaded from `entry_points(group="pywui", name="ext_mod")`.

    Usually you don't need to use it, unless you want to write plugins for `pywui`.
    """
    pywui_mod: ModuleType
    """The python module of `pywui`.

    Equivalent to `EXT_MOD.pywui`.
    """

else:
    EXT_MOD = _load_ext_mod()
    pywui_mod = _load_pywui_mod(EXT_MOD)
