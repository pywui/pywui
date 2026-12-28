"""Secrets of the app, in the keychain of the system: tokens, passwords.

```toml
# app.toml
[plugins.keyring]
page = false
```

```python
from pywui import keyring

await keyring.set("token", "s3cret")
token = await keyring.get("token")  # `None` if there is none
await keyring.delete("token")
```

| | Where |
| --- | --- |
| macOS, iPhone | the Keychain |
| Windows | the Credential Manager |
| Linux | the Secret Service |
| Android | a file of the app, encrypted by a key that never leaves the Keystore of the phone |

On a computer, it needs `uv add "pywui[keyring]"`. On an iPhone, a secret stays when the user
removes the app, and is there again if they install it back.

With `page = true`, the page can do the same with the commands `keyring:get`, `keyring:set`
and `keyring:delete`: see [Keyring][pywui_utils.keyring.Keyring].
"""

from typing import Optional

from pywui_utils.keyring import Keyring, Secret, SecretKey

from pywui.mobile import MobilePlugin

__all__ = ["Keyring", "Secret", "SecretKey", "delete", "get", "set"]

_native = MobilePlugin("pywui-keyring")


class _DeleteError(Exception):
    pass


class _Phone:
    """What the package `keyring` does on a computer: `pywui_utils` calls it."""

    class errors:  # noqa: N801
        PasswordDeleteError = _DeleteError

    @staticmethod
    def get_password(_service: str, key: str) -> Optional[str]:
        return _native.call_sync("get", {"key": key})

    @staticmethod
    def set_password(_service: str, key: str, value: str) -> None:
        _native.call_sync("set", {"key": key, "value": value})

    @staticmethod
    def delete_password(_service: str, key: str) -> None:
        if not _native.call_sync("delete", {"key": key}):
            raise _DeleteError(key)


def _plugin() -> Keyring:
    if Keyring.last is None:
        raise RuntimeError("secrets need [plugins.keyring] in app.toml")
    return Keyring.last


async def get(key: str) -> Optional[str]:
    """The secret `key`; `None` if there is none."""
    return await _plugin().get(SecretKey(key=key))


async def set(key: str, value: str) -> None:  # noqa: A001
    """Keep a secret, in the place of the previous one."""
    await _plugin().set(Secret(key=key, value=value))


async def delete(key: str) -> bool:
    """Remove a secret; `False` if there was none."""
    return await _plugin().delete(SecretKey(key=key))
