---
outline: [2, 3]
---

# pywui_utils.reports

Error reports: what went wrong on the computer or the phone of a user.

Enable it in `app.toml`:

```toml
[plugins.reports]
# keep = 20    # the last reports to keep
```

Each error becomes a small JSON file, `<app log dir>/reports/`: the errors of commands and
background tasks, of threads, whatever `logging` gets with a traceback, the errors of the
page, and on a computer the crash of the last run, native code included. The same error
again only adds to its `count`.

**Nothing is sent.** The app shows the reports, or sends them if the user agrees:

```python
from pywui import reports

for report in reports.saved():
    print(report.error, report.count)
```

The page watches its own errors with one call:

```ts
import { savedReports, watchErrors } from "pywui/reports";

watchErrors();
```

## PageError <Badge type="info" text="class" /> {#pywui_utils-reports-pageerror}

```python
class PageError
```

**Bases:** `BaseModel`

Body of `reports:page`.

### message <Badge type="info" text="attribute" /> {#pywui_utils-reports-pageerror-message}

```python
message: str
```

### stack <Badge type="info" text="attribute" /> {#pywui_utils-reports-pageerror-stack}

```python
stack: str = ''
```

## Report <Badge type="info" text="class" /> {#pywui_utils-reports-report}

```python
class Report
```

**Bases:** `BaseModel`

One error, with what is needed to understand it from far away.

### id <Badge type="info" text="attribute" /> {#pywui_utils-reports-report-id}

```python
id: str
```

### kind <Badge type="info" text="attribute" /> {#pywui_utils-reports-report-kind}

```python
kind: Literal['python', 'page', 'crash']
```

`crash`: the native code stopped the last run.

### error <Badge type="info" text="attribute" /> {#pywui_utils-reports-report-error}

```python
error: str
```

The last line: `ValueError: ...`.

### trace <Badge type="info" text="attribute" /> {#pywui_utils-reports-report-trace}

```python
trace: str
```

### log <Badge type="info" text="attribute" /> {#pywui_utils-reports-report-log}

```python
log: list[str] = []
```

The last lines of `logging` before it.

### count <Badge type="info" text="attribute" /> {#pywui_utils-reports-report-count}

```python
count: int = 1
```

### first <Badge type="info" text="attribute" /> {#pywui_utils-reports-report-first}

```python
first: datetime
```

### last <Badge type="info" text="attribute" /> {#pywui_utils-reports-report-last}

```python
last: datetime
```

### app <Badge type="info" text="attribute" /> {#pywui_utils-reports-report-app}

```python
app: str
```

### app_version <Badge type="info" text="attribute" /> {#pywui_utils-reports-report-app_version}

```python
app_version: str
```

### pywui <Badge type="info" text="attribute" /> {#pywui_utils-reports-report-pywui}

```python
pywui: str
```

### python <Badge type="info" text="attribute" /> {#pywui_utils-reports-report-python}

```python
python: str
```

### system <Badge type="info" text="attribute" /> {#pywui_utils-reports-report-system}

```python
system: str
```

## Reports <Badge type="info" text="class" /> {#pywui_utils-reports-reports}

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

### path <Badge type="info" text="attribute" /> {#pywui_utils-reports-reports-path}

```python
path = Path(dir)
```

### saved <Badge type="info" text="method" /> {#pywui_utils-reports-reports-saved}

```python
def saved() -> list[Report]
```

The reports, the last one first.

### clear <Badge type="info" text="method" /> {#pywui_utils-reports-reports-clear}

```python
def clear() -> None
```

Remove all the reports.

### write <Badge type="info" text="method" /> {#pywui_utils-reports-reports-write}

```python
def write(kind: Literal['python', 'page', 'crash'], error: str, trace: str) -> None
```

Keep an error; never raises: it is called while something else fails.

## capture <Badge type="info" text="function" /> {#pywui_utils-reports-capture}

```python
def capture(error: BaseException) -> None
```

Report an error that the app handles; nothing when the plugin is not enabled.

## clear <Badge type="info" text="function" /> {#pywui_utils-reports-clear}

```python
def clear() -> None
```

Remove all the reports, once they are sent for example.

## saved <Badge type="info" text="function" /> {#pywui_utils-reports-saved}

```python
def saved() -> list[Report]
```

The reports of the app, the last one first.
