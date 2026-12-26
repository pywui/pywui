"""`[plugins.deep-link] schemes = ["my-app"]`: `my-app://...` opens the app.

Each system learns it from the app: `Info.plist`, the Android manifest, the `.desktop` file, or
the registry that the installer of Windows writes.
"""

from __future__ import annotations

import re
from typing import Any

_TAKEN = {"about", "blob", "content", "data", "file", "ftp", "http", "https"}
_TAKEN |= {"intent", "javascript", "mailto", "sms", "tel", "ws", "wss"}


def schemes(config: dict[str, Any]) -> list[str]:
    """Those of `app.toml` (`config`), checked: they are written in XML, and in scripts."""
    table: dict[str, Any] = config.get("plugins", {}).get("deep-link") or {}
    found = table.get("schemes")
    if found is None:  # the keys of Tauri
        desktop: Any = table.get("desktop") or []
        lists = desktop if isinstance(desktop, list) else [desktop]
        found = [s for d in lists for s in d.get("schemes", [])]
    if not isinstance(found, list):
        raise ValueError('app.toml: [plugins.deep-link] schemes = ["my-app"]')
    for scheme in found:
        if not re.fullmatch(r"[a-z][a-z0-9+.-]*", str(scheme)) or scheme in _TAKEN:
            raise ValueError(
                f"app.toml: [plugins.deep-link] {scheme!r} cannot be a scheme: one of your "
                "own, like `my-app`, in lowercase"
            )
    return [str(s) for s in found]


def not_on_linux(config: dict[str, Any]) -> list[str]:
    """Those that `xdg-open` 1.1 (Ubuntu 22.04, Debian 12) takes for the name of a file."""
    return [s for s in schemes(config) if re.search(r"\d", s)]


def url_types(config: dict[str, Any], identifier: str) -> dict[str, Any]:
    """What `Info.plist` says of them, on macOS and iOS."""
    found = schemes(config)
    if not found:
        return {}
    kind = {"CFBundleURLName": identifier, "CFBundleURLSchemes": found}
    return {"CFBundleURLTypes": [{"CFBundleTypeRole": "Viewer", **kind}]}


def nsis(config: dict[str, Any], product: str) -> tuple[str, str]:
    """The lines of the installer of Windows, and of its uninstaller."""
    add: list[str] = []
    remove: list[str] = []
    for scheme in schemes(config):
        key = f"Software\\Classes\\{scheme}"
        command = f'\'"$INSTDIR\\{product}.exe" "%1"\''
        add += [
            f'  WriteRegStr HKCU "{key}" "" "URL:{product}"',
            f'  WriteRegStr HKCU "{key}" "URL Protocol" ""',
            f'  WriteRegStr HKCU "{key}\\shell\\open\\command" "" {command}',
        ]
        remove.append(f'  DeleteRegKey HKCU "{key}"')
    return "\n".join(add), "\n".join(remove)


def wix(config: dict[str, Any], product: str) -> str:
    """The same for the `.msi`; `product` is escaped."""
    lines: list[str] = []
    for scheme in schemes(config):
        key = f'Root="HKLM" Key="Software\\Classes\\{scheme}'
        command = f"&quot;[INSTALLFOLDER]{product}.exe&quot; &quot;%1&quot;"
        lines += [
            f'        <RegistryValue {key}" Type="string" Value="URL:{product}" />',
            f'        <RegistryValue {key}" Name="URL Protocol" Type="string" Value="" />',
            f'        <RegistryValue {key}\\shell\\open\\command" Type="string" Value="{command}" />',
        ]
    return "\n".join(lines)
