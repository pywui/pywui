"""Read a QR code or a bar code with the camera of the phone, or of the computer.

```toml
# app.toml
[plugins.scanner]
reason = "To scan the code of a product."  # iOS shows it when it asks for the camera
```

```python
from pywui import scanner

code = await scanner.scan("The code is on the back of the box")
if code:
    print(code.kind, code.text)  # "ean13", "3017620422003"
```

On a computer, the app needs `pywui[scanner]`: it adds what reads the codes, 1 MB.

A code comes from a stranger: check its text before you open an address or run anything.
"""

from collections.abc import Collection
from dataclasses import dataclass
from typing import Literal, Optional, get_args

from pywui._page_capture import check_reader, page
from pywui.mobile import IS_MOBILE, MobilePlugin, MobilePluginError

__all__ = ["Code", "Kind", "scan"]

Kind = Literal[
    "qr",
    "aztec",
    "datamatrix",
    "pdf417",
    "ean13",
    "ean8",
    "upce",
    "code39",
    "code93",
    "code128",
    "itf",
]
"""A UPC-A code of America is an `ean13` that starts with 0."""

_native = MobilePlugin("pywui-scanner")


@dataclass(frozen=True)
class Code:
    """What was read."""

    text: str
    kind: Kind


async def scan(
    hint: str = "", *, kinds: Collection[Kind] = get_args(Kind)
) -> Optional[Code]:
    """Open the camera until a code is read; `None` if the user closed it.

    `hint` is written under the picture. With fewer `kinds`, another code on the same box is
    not read by mistake. `PermissionError` if the user does not allow the camera.
    """
    unknown = set(kinds) - set(get_args(Kind))
    if unknown or not kinds:
        raise ValueError(f"kinds are some of {', '.join(get_args(Kind))}")
    if not IS_MOBILE:
        check_reader()
        args = {"hint": hint, "close": "Close", "quality": 1280}
        found, _ = await page.ask("scanner", "scan", args, kinds)
        return found and Code(**found)
    try:
        found = await _native.call("scan", {"hint": hint, "kinds": sorted(kinds)})
    except MobilePluginError as e:
        if str(e).endswith(": denied"):  # Scanner.kt, Scanner.swift
            raise PermissionError("the camera is not allowed") from None
        raise
    return found and Code(**found)
