---
outline: [2, 3]
---

# pywui.reports

See [`pywui_utils.reports`](/reference/python/pywui_utils.reports).

## Report <Badge type="info" text="class" /> {#pywui-reports-report}

```python
class Report
```

**Bases:** `BaseModel`

One error, with what is needed to understand it from far away.

### id <Badge type="info" text="attribute" /> {#pywui-reports-report-id}

```python
id: str
```

### kind <Badge type="info" text="attribute" /> {#pywui-reports-report-kind}

```python
kind: Literal['python', 'page', 'crash']
```

`crash`: the native code stopped the last run.

### error <Badge type="info" text="attribute" /> {#pywui-reports-report-error}

```python
error: str
```

The last line: `ValueError: ...`.

### trace <Badge type="info" text="attribute" /> {#pywui-reports-report-trace}

```python
trace: str
```

### log <Badge type="info" text="attribute" /> {#pywui-reports-report-log}

```python
log: list[str] = []
```

The last lines of `logging` before it.

### count <Badge type="info" text="attribute" /> {#pywui-reports-report-count}

```python
count: int = 1
```

### first <Badge type="info" text="attribute" /> {#pywui-reports-report-first}

```python
first: datetime
```

### last <Badge type="info" text="attribute" /> {#pywui-reports-report-last}

```python
last: datetime
```

### app <Badge type="info" text="attribute" /> {#pywui-reports-report-app}

```python
app: str
```

### app_version <Badge type="info" text="attribute" /> {#pywui-reports-report-app_version}

```python
app_version: str
```

### pywui <Badge type="info" text="attribute" /> {#pywui-reports-report-pywui}

```python
pywui: str
```

### python <Badge type="info" text="attribute" /> {#pywui-reports-report-python}

```python
python: str
```

### system <Badge type="info" text="attribute" /> {#pywui-reports-report-system}

```python
system: str
```

## PageError <Badge type="info" text="class" /> {#pywui-reports-pageerror}

```python
class PageError
```

**Bases:** `BaseModel`

Body of `reports:page`.

### message <Badge type="info" text="attribute" /> {#pywui-reports-pageerror-message}

```python
message: str
```

### stack <Badge type="info" text="attribute" /> {#pywui-reports-pageerror-stack}

```python
stack: str = ''
```

## Reports <Badge type="info" text="class" /> {#pywui-reports-reports}

```python
Reports(
    name: str = 'reports',
    *,
    keep: int = 20,
    dir: Optional[Union[str, Path]] = None,
    app_config: Optional[dict[str, Any]] = None,
)
```

**Bases:** `Plugin`

Keeps the errors of the app in files, for its developer.

### path <Badge type="info" text="attribute" /> {#pywui-reports-reports-path}

```python
path = Path(dir)
```

### saved <Badge type="info" text="method" /> {#pywui-reports-reports-saved}

```python
def saved() -> list[Report]
```

The reports, the last one first.

### clear <Badge type="info" text="method" /> {#pywui-reports-reports-clear}

```python
def clear() -> None
```

Remove all the reports.

### write <Badge type="info" text="method" /> {#pywui-reports-reports-write}

```python
def write(kind: Literal['python', 'page', 'crash'], error: str, trace: str) -> None
```

Keep an error; never raises: it is called while something else fails.

## saved <Badge type="info" text="function" /> {#pywui-reports-saved}

```python
def saved() -> list[Report]
```

The reports of the app, the last one first.

## clear <Badge type="info" text="function" /> {#pywui-reports-clear}

```python
def clear() -> None
```

Remove all the reports, once they are sent for example.

## capture <Badge type="info" text="function" /> {#pywui-reports-capture}

```python
def capture(error: BaseException) -> None
```

Report an error that the app handles; nothing when the plugin is not enabled.
