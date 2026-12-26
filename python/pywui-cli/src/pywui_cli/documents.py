"""`[plugins.documents] extensions = ["csv"]`: the app is in *Open with* for these files.

It never takes the place of the app that the user has for a common file, like a `.csv`. A file
that only this app knows opens with it.
"""

from __future__ import annotations

import mimetypes
import re
from typing import Any
from xml.sax.saxutils import escape

# programs: the executable of a bundle, Python, would run them
_REFUSED = {"exe", "bat", "cmd", "com", "msi", "lnk", "ps1", "py", "pyw", "pyc", "pyz"}
_REFUSED |= {"app", "sh", "command", "desktop"}


def extensions(config: dict[str, Any]) -> list[str]:
    """Those of `app.toml` (`config`), checked: they are written in XML, and in scripts."""
    tables: dict[str, Any] = config.get("plugins", {})
    if "documents" not in tables:
        return []
    found = (tables["documents"] or {}).get("extensions")
    if not isinstance(found, list) or not found:
        raise ValueError('app.toml: [plugins.documents] needs extensions = ["csv"]')
    for extension in found:
        if not re.fullmatch(r"[a-z0-9]{1,20}", str(extension)) or extension in _REFUSED:
            raise ValueError(
                f"app.toml: [plugins.documents] {extension!r} cannot be an extension: "
                "like `csv`, in lowercase, without the dot, and not that of a program"
            )
    return [str(e) for e in found]


def _known(extension: str) -> str | None:
    """The MIME type of a common file; `None` for a file of this app."""
    return mimetypes.MimeTypes().guess_type(f"a.{extension}", strict=False)[0]


def apple(config: dict[str, Any], identifier: str) -> dict[str, Any]:
    """What `Info.plist` says of them, on macOS."""
    found = extensions(config)
    if not found:
        return {}
    documents: list[dict[str, Any]] = []
    own: list[dict[str, Any]] = []
    for extension in found:
        name = f"{extension.upper()} document"
        kind = {"CFBundleTypeName": name, "CFBundleTypeRole": "Editor"}
        if _known(extension):
            kind |= {
                "LSHandlerRank": "Alternate",
                "CFBundleTypeExtensions": [extension],
            }
        else:
            uti = f"{identifier}.{extension}"
            kind |= {"LSHandlerRank": "Owner", "LSItemContentTypes": [uti]}
            own.append(
                {
                    "UTTypeIdentifier": uti,
                    "UTTypeDescription": name,
                    "UTTypeConformsTo": ["public.data"],
                    "UTTypeTagSpecification": {
                        "public.filename-extension": [extension]
                    },
                }
            )
        documents.append(kind)
    info: dict[str, Any] = {"CFBundleDocumentTypes": documents}
    return info | ({"UTExportedTypeDeclarations": own} if own else {})


def mime_types(config: dict[str, Any], slug: str) -> list[str]:
    """For the `.desktop` file."""
    return [_known(e) or f"application/x-{slug}-{e}" for e in extensions(config)]


def shared_mime_info(config: dict[str, Any], slug: str) -> str | None:
    """`/usr/share/mime/packages/<slug>.xml`: the files that Linux does not know."""
    kinds = "".join(
        f'  <mime-type type="application/x-{slug}-{extension}">\n'
        f"    <comment>{extension.upper()} document</comment>\n"
        f'    <glob pattern="*.{extension}"/>\n'
        "  </mime-type>\n"
        for extension in extensions(config)
        if not _known(extension)
    )
    if not kinds:
        return None
    space = "http://www.freedesktop.org/standards/shared-mime-info"
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<mime-info xmlns="{space}">\n{kinds}</mime-info>\n'


def nsis(config: dict[str, Any], product: str, identifier: str) -> tuple[str, str]:
    """The lines of the installer of Windows, and of its uninstaller."""
    add: list[str] = []
    remove: list[str] = []
    for extension in extensions(config):
        kind = f"{identifier}.{extension}"
        key, dot = f"Software\\Classes\\{kind}", f"Software\\Classes\\.{extension}"
        command = f'\'"$INSTDIR\\{product}.exe" "%1"\''
        add += [
            f'  WriteRegStr HKCU "{key}" "" "{extension.upper()} document"',
            f'  WriteRegStr HKCU "{key}\\shell\\open\\command" "" {command}',
            f'  WriteRegStr HKCU "{dot}\\OpenWithProgids" "{kind}" ""',
        ]
        remove += [
            f'  DeleteRegKey HKCU "{key}"',
            f'  DeleteRegValue HKCU "{dot}\\OpenWithProgids" "{kind}"',
        ]
        if not _known(extension):
            add.append(f'  WriteRegStr HKCU "{dot}" "" "{kind}"')
            remove.append(f'  DeleteRegValue HKCU "{dot}" ""')
        remove += [
            f'  DeleteRegKey /ifempty HKCU "{dot}\\OpenWithProgids"',
            f'  DeleteRegKey /ifempty HKCU "{dot}"',
        ]
    if add:  # the Explorer reads them again
        tell = "  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'"
        add.append(tell)
        remove.append(tell)
    return "\n".join(add), "\n".join(remove)


def wix(config: dict[str, Any], product: str, identifier: str) -> str:
    """The same for the `.msi`; `product` is escaped."""
    lines: list[str] = []
    for extension in extensions(config):
        kind = f"{escape(identifier)}.{extension}"
        key = f'Root="HKLM" Key="Software\\Classes\\{kind}'
        dot = f'Root="HKLM" Key="Software\\Classes\\.{extension}'
        command = f"&quot;[INSTALLFOLDER]{product}.exe&quot; &quot;%1&quot;"
        values = [
            f'{key}" Type="string" Value="{extension.upper()} document"',
            f'{key}\\shell\\open\\command" Type="string" Value="{command}"',
            f'{dot}\\OpenWithProgids" Name="{kind}" Type="string" Value=""',
        ]
        if not _known(extension):
            values.append(f'{dot}" Type="string" Value="{kind}"')
        lines += [f"        <RegistryValue {value} />" for value in values]
    return "\n".join(lines)
