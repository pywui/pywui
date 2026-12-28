"""Secrets in the OS keychain for pywui apps.

Keychain (macOS), Credential Manager (Windows) or Secret Service (Linux), through the
`keyring` package: `pip install "pywui[keyring]"`. On a phone, `pywui` does it alone.

```toml
[plugins.keyring]
page = false   # only Python reads them: the best choice when the page does not need it
# service = "com.example.my-app"   # default: the app's identifier
```

```ts
await api.keyringSet({ key: "token", value: "s3cret" });
const token = await api.keyringGet({ key: "token" }); // "s3cret", or null
```

!!! warning
    With `page = true`, the frontend can read every secret of the app's service. Only do it
    if your frontend is trusted (it ships with your app and loads no remote content).
    Without `page`, it still can, with a warning: that will stop in a later version.
"""

import logging
import sys
import warnings
from typing import Any, ClassVar, Optional

from anyio import to_thread
from pydantic import BaseModel

from pywui_utils.plugin import Plugin

__all__ = ["Keyring", "Secret", "SecretKey"]


_logger = logging.getLogger(__name__)


class SecretKey(BaseModel):
    """Body of `keyring:get` and `keyring:delete`."""

    key: str


class Secret(SecretKey):
    """Body of `keyring:set`."""

    value: str


class Keyring(Plugin):
    """Secrets of the app in the OS keychain, under the service `service`."""

    last: ClassVar[Optional["Keyring"]] = None
    """The one of the app, that `pywui.keyring` uses."""

    def __init__(
        self,
        name: str = "keyring",
        *,
        service: Optional[str] = None,
        page: Optional[bool] = None,
        app_config: Optional[dict[str, Any]] = None,
    ) -> None:
        """Create the plugin.

        Args:
            name: the command prefix.
            service: the keychain service; default: the `identifier` of `app_config`.
            page: whether the page has the commands `keyring:get`, `keyring:set` and
                `keyring:delete`. Not said: it has them, with a `DeprecationWarning`.
            app_config: the app config (`app.toml`, passed by `pywui.lib.plugins`).
        """
        super().__init__(name)
        if service is None and app_config:
            service = app_config.get("identifier")
        if not service:
            raise ValueError(
                "Keyring needs `service` or an app config with an `identifier`"
            )
        self.service: str = str(service)
        Keyring.last = self
        self._warned = page is not None
        if page is False:
            return
        self.command("get")(self._page_get)
        self.command("set")(self._page_set)
        self.command("delete")(self._page_delete)

    @staticmethod
    def _keyring() -> Any:
        if hasattr(sys, "getandroidapilevel") or sys.platform == "ios":
            from pywui import keyring as phone  # noqa: PLC0415

            return phone._Phone  # pyright: ignore[reportPrivateUsage]
        try:
            import keyring  # noqa: PLC0415  # pyright: ignore[reportMissingImports]
        except ImportError as e:
            raise RuntimeError(
                'the keyring plugin needs the keyring package: pip install "pywui[keyring]"'
            ) from e
        return keyring

    def _from_the_page(self) -> None:
        if not self._warned:
            self._warned = True
            message = (
                "the page uses the secrets of `[plugins.keyring]`: write `page = true` "
                "there to go on, or `page = false` to keep them in Python"
            )
            _logger.warning(message)
            warnings.warn(message, DeprecationWarning, stacklevel=2)

    async def _page_get(self, body: SecretKey) -> Optional[str]:
        """`keyring:get`: the secret, or `null`."""
        self._from_the_page()
        return await self.get(body)

    async def _page_set(self, body: Secret) -> None:
        """`keyring:set`: store a secret."""
        self._from_the_page()
        await self.set(body)

    async def _page_delete(self, body: SecretKey) -> bool:
        """`keyring:delete`: remove a secret; `false` if there was none."""
        self._from_the_page()
        return await self.delete(body)

    async def get(self, body: SecretKey) -> Optional[str]:
        """The secret, or `None`."""
        return await to_thread.run_sync(
            self._keyring().get_password, self.service, body.key
        )

    async def set(self, body: Secret) -> None:
        """Store a secret."""
        await to_thread.run_sync(
            self._keyring().set_password, self.service, body.key, body.value
        )

    async def delete(self, body: SecretKey) -> bool:
        """Remove a secret; `False` if there was none."""
        keyring = self._keyring()

        def delete() -> bool:
            try:
                keyring.delete_password(self.service, body.key)
            except keyring.errors.PasswordDeleteError:
                return False
            return True

        return await to_thread.run_sync(delete)
