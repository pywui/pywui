---
outline: [2, 3]
---

# pywui_utils.keyring

Secrets in the OS keychain for pywui apps.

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

::: warning
With `page = true`, the frontend can read every secret of the app's service. Only do it
if your frontend is trusted (it ships with your app and loads no remote content).
Without `page`, it still can, with a warning: that will stop in a later version.
:::


## Keyring <Badge type="info" text="class" /> {#pywui_utils-keyring-keyring}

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

### last <Badge type="info" text="attribute" /> {#pywui_utils-keyring-keyring-last}

```python
last: Optional[Keyring] = None
```

The one of the app, that `pywui.keyring` uses.

### service <Badge type="info" text="attribute" /> {#pywui_utils-keyring-keyring-service}

```python
service: str = str(service)
```

### get <Badge type="info" text="method" /> <Badge type="info" text="async" /> {#pywui_utils-keyring-keyring-get}

```python
async def get(body: SecretKey) -> Optional[str]
```

The secret, or `None`.

### set <Badge type="info" text="method" /> <Badge type="info" text="async" /> {#pywui_utils-keyring-keyring-set}

```python
async def set(body: Secret) -> None
```

Store a secret.

### delete <Badge type="info" text="method" /> <Badge type="info" text="async" /> {#pywui_utils-keyring-keyring-delete}

```python
async def delete(body: SecretKey) -> bool
```

Remove a secret; `False` if there was none.

## Secret <Badge type="info" text="class" /> {#pywui_utils-keyring-secret}

```python
class Secret
```

**Bases:** `SecretKey`

Body of `keyring:set`.

### value <Badge type="info" text="attribute" /> {#pywui_utils-keyring-secret-value}

```python
value: str
```

## SecretKey <Badge type="info" text="class" /> {#pywui_utils-keyring-secretkey}

```python
class SecretKey
```

**Bases:** `BaseModel`

Body of `keyring:get` and `keyring:delete`.

### key <Badge type="info" text="attribute" /> {#pywui_utils-keyring-secretkey-key}

```python
key: str
```
