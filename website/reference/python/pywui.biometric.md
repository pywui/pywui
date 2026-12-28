---
outline: [2, 3]
---

# pywui.biometric

Check that the user is the owner: fingerprint, face, or the code of the phone.

```toml
# app.toml
[plugins.biometric]
```

```python
from pywui import biometric

if await biometric.authenticate("Open the safe"): ...
```

On a Mac: Touch ID, or the password of the session. On Windows and Linux, `available()` is
`False`, and `authenticate()` raises [MobilePluginError](/reference/python/pywui.mobile#pywui-mobile-mobilepluginerror).

It says yes or no, and encrypts nothing: keep the secrets in [`pywui.keyring`](/reference/python/pywui.keyring).

## authenticate <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-biometric-authenticate}

```python
async def authenticate(reason: str) -> bool
```

Ask the user, who reads `reason`; whether it is them.

## available <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-biometric-available}

```python
async def available() -> bool
```

Whether there is a fingerprint, a face, a code or a password to check.
