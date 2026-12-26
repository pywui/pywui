---
outline: [2, 3]
---

# pywui.store

See [`pywui_utils.store`](/reference/python/pywui_utils.store).

## StoreFile <Badge type="info" text="class" /> {#pywui-store-storefile}

```python
class StoreFile
```

**Bases:** `BaseModel`

Body of `store:keys`, `store:entries`, `store:clear`.

### path <Badge type="info" text="attribute" /> {#pywui-store-storefile-path}

```python
path: str
```

A `.json` file, relative to the app data directory.

## StoreKey <Badge type="info" text="class" /> {#pywui-store-storekey}

```python
class StoreKey
```

**Bases:** `StoreFile`

Body of `store:get`, `store:has`, `store:delete`.

### key <Badge type="info" text="attribute" /> {#pywui-store-storekey-key}

```python
key: str
```

## StoreEntry <Badge type="info" text="class" /> {#pywui-store-storeentry}

```python
class StoreEntry
```

**Bases:** `StoreKey`

Body of `store:set`.

### value <Badge type="info" text="attribute" /> {#pywui-store-storeentry-value}

```python
value: JsonValue
```

## Store <Badge type="info" text="class" /> {#pywui-store-store}

```python
Store(name: str = 'store', *, base_dir: Optional[Union[str, Path]] = None)
```

**Bases:** `Plugin`

JSON key-value stores in the app data directory.

### path <Badge type="info" text="method" /> {#pywui-store-store-path}

```python
def path(app_handle: Optional[AppHandle], path: str) -> Path
```

The file of the store `path` (relative, `.json`).

### get <Badge type="info" text="method" /> {#pywui-store-store-get}

```python
def get(app_handle: Optional[AppHandle], path: str, key: str) -> JsonValue
```

The value of `key`, or `None`.

### set <Badge type="info" text="method" /> {#pywui-store-store-set}

```python
def set(app_handle: Optional[AppHandle], path: str, key: str, value: JsonValue) -> None
```

Set `key` and save the store.

### delete <Badge type="info" text="method" /> {#pywui-store-store-delete}

```python
def delete(app_handle: Optional[AppHandle], path: str, key: str) -> bool
```

Remove `key` and save the store; `False` if it was not there.

### entries <Badge type="info" text="method" /> {#pywui-store-store-entries}

```python
def entries(app_handle: Optional[AppHandle], path: str) -> dict[str, Any]
```

A copy of the whole store.

### clear <Badge type="info" text="method" /> {#pywui-store-store-clear}

```python
def clear(app_handle: Optional[AppHandle], path: str) -> None
```

Remove every key and save the store.
