---
outline: [2, 3]
---

# pywui.keyring

Secrets of the app, in the keychain of the system: tokens, passwords.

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
and `keyring:delete`: see [Keyring](/reference/python/pywui_utils.keyring#pywui_utils-keyring-keyring).

## Keyring <Badge type="info" text="class" /> {#pywui-keyring-keyring}

```python
Keyring(
    name: str = 'keyring',
    *,
    service: Optional[str] = None,
    page: Optional[bool] = None,
    app_config: Optional[dict[str, Any]] = None,
)
```

**Bases:** `Plugin`

Secrets of the app in the OS keychain, under the service `service`.

### last <Badge type="info" text="attribute" /> {#pywui-keyring-keyring-last}

```python
last: Optional[Keyring] = None
```

The one of the app, that `pywui.keyring` uses.

### service <Badge type="info" text="attribute" /> {#pywui-keyring-keyring-service}

```python
service: str = str(service)
```

### get <Badge type="info" text="method" /> <Badge type="info" text="async" /> {#pywui-keyring-keyring-get}

```python
async def get(body: SecretKey) -> Optional[str]
```

The secret, or `None`.

### set <Badge type="info" text="method" /> <Badge type="info" text="async" /> {#pywui-keyring-keyring-set}

```python
async def set(body: Secret) -> None
```

Store a secret.

### delete <Badge type="info" text="method" /> <Badge type="info" text="async" /> {#pywui-keyring-keyring-delete}

```python
async def delete(body: SecretKey) -> bool
```

Remove a secret; `False` if there was none.

## Secret <Badge type="info" text="class" /> {#pywui-keyring-secret}

```python
class Secret
```

**Bases:** `SecretKey`

Body of `keyring:set`.

### value <Badge type="info" text="attribute" /> {#pywui-keyring-secret-value}

```python
value: str
```

## SecretKey <Badge type="info" text="class" /> {#pywui-keyring-secretkey}

```python
class SecretKey
```

**Bases:** `BaseModel`

Body of `keyring:get` and `keyring:delete`.

### key <Badge type="info" text="attribute" /> {#pywui-keyring-secretkey-key}

```python
key: str
```

## delete <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-keyring-delete}

```python
async def delete(key: str) -> bool
```

Remove a secret; `False` if there was none.

## get <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-keyring-get}

```python
async def get(key: str) -> Optional[str]
```

The secret `key`; `None` if there is none.

## set <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-keyring-set}

```python
async def set(key: str, value: str) -> None
```

Keep a secret, in the place of the previous one.
