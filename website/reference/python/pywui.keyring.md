---
outline: [2, 3]
---

# pywui.keyring

See [`pywui_utils.keyring`](/reference/python/pywui_utils.keyring).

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

## Keyring <Badge type="info" text="class" /> {#pywui-keyring-keyring}

```python
Keyring(
    name: str = 'keyring',
    *,
    service: Optional[str] = None,
    app_config: Optional[dict[str, Any]] = None,
)
```

**Bases:** `Plugin`

Secrets of the app in the OS keychain, under the service `service`.

### service <Badge type="info" text="attribute" /> {#pywui-keyring-keyring-service}

```python
service: str = str(service)
```

### get <Badge type="info" text="method" /> <Badge type="info" text="async" /> {#pywui-keyring-keyring-get}

```python
async def get(body: SecretKey) -> Optional[str]
```

`keyring:get`: the secret, or `null`.

### set <Badge type="info" text="method" /> <Badge type="info" text="async" /> {#pywui-keyring-keyring-set}

```python
async def set(body: Secret) -> None
```

`keyring:set`: store a secret.

### delete <Badge type="info" text="method" /> <Badge type="info" text="async" /> {#pywui-keyring-keyring-delete}

```python
async def delete(body: SecretKey) -> bool
```

`keyring:delete`: remove a secret; `false` if there was none.
