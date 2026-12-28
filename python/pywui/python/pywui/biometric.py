"""Check that the user is the owner: fingerprint, face, or the code of the phone.

```toml
# app.toml
[plugins.biometric]
```

```python
from pywui import biometric

if await biometric.authenticate("Open the safe"): ...
```

On a Mac: Touch ID, or the password of the session. On Windows and Linux, `available()` is
`False`, and `authenticate()` raises [MobilePluginError][pywui.mobile.MobilePluginError].

It says yes or no, and encrypts nothing: keep the secrets in [pywui.keyring][].
"""

import sys

from pywui.mobile import IS_MOBILE, MobilePlugin

__all__ = ["authenticate", "available"]

if sys.platform == "darwin":
    from pywui._biometric_mac import Computer

    _native: MobilePlugin = Computer()
else:
    _native = MobilePlugin("pywui-biometric")


async def available() -> bool:
    """Whether there is a fingerprint, a face, a code or a password to check."""
    if not IS_MOBILE and sys.platform != "darwin":
        return False
    return bool(await _native.call("available"))


async def authenticate(reason: str) -> bool:
    """Ask the user, who reads `reason`; whether it is them."""
    if not reason:
        raise ValueError("say why: the user reads it")
    return bool(await _native.call("authenticate", {"reason": reason}))
