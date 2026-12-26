---
outline: [2, 3]
---

# pywui.log

See [`pywui_utils.log`](/reference/python/pywui_utils.log).

## app_log_dir <Badge type="info" text="function" /> {#pywui-log-app_log_dir}

```python
def app_log_dir(identifier: str) -> Path
```

The OS's log directory of the app `identifier` (like Tauri's `app_log_dir`).

## LogLine <Badge type="info" text="class" /> {#pywui-log-logline}

```python
class LogLine
```

**Bases:** `BaseModel`

Body of `log:write`.

### message <Badge type="info" text="attribute" /> {#pywui-log-logline-message}

```python
message: str
```

### level <Badge type="info" text="attribute" /> {#pywui-log-logline-level}

```python
level: Level = 'INFO'
```

## Tail <Badge type="info" text="class" /> {#pywui-log-tail}

```python
class Tail
```

**Bases:** `BaseModel`

Body of `log:tail`.

### lines <Badge type="info" text="attribute" /> {#pywui-log-tail-lines}

```python
lines: int = 200
```

## Log <Badge type="info" text="class" /> {#pywui-log-log}

```python
Log(
    name: str = 'log',
    *,
    level: Union[Level, int] = 'INFO',
    dir: Optional[Union[str, Path]] = None,
    file: str = 'app.log',
    max_bytes: int = 1000000,
    backups: int = 3,
    app_config: Optional[dict[str, Any]] = None,
)
```

**Bases:** `Plugin`

A rotating log file for the app's Python code and its frontend.

### path <Badge type="info" text="attribute" /> {#pywui-log-log-path}

```python
path = directory / file
```

The current log file.

### write <Badge type="info" text="method" /> <Badge type="info" text="async" /> {#pywui-log-log-write}

```python
async def write(body: LogLine) -> None
```

`log:write`: log a frontend message (logger `frontend`).

### tail <Badge type="info" text="method" /> <Badge type="info" text="async" /> {#pywui-log-log-tail}

```python
async def tail(body: Tail) -> list[str]
```

`log:tail`: the last `lines` lines of the log file.
