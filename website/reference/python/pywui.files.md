---
outline: [2, 3]
---

# pywui.files

Give a file to the user: save it where they find it, and show it.

```toml
# app.toml
[plugins.files]
```

```python
from pywui import files

saved = await files.save(report, "May.pdf")
await files.show(saved)
```

| | `save()` puts it in | `show()` opens |
| --- | --- | --- |
| Computer | Downloads | the app of the user for this file |
| Android 10+ | Downloads | the app of the user for this file |
| iPhone | the app Files, in the folder of your app | a preview, with a button to share |

To send a file to another app: [`pywui.device.share`](/reference/python/pywui.device#pywui-device-share).

## save <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-files-save}

```python
async def save(
    path: Union[str, PathLike[str]],
    name: Optional[str] = None,
    *,
    mime: Optional[str] = None,
) -> str
```

Copy the file `path` where the user finds it; returns what [show](/reference/python/pywui.files#pywui-files-show) opens.

`name`: the one that the user sees, `path`'s by default. A file that is already there is
kept: the new one is then named `May (1).pdf`. What is returned can be stored: it stays
good after an update of the app.

## show <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-files-show}

```python
async def show(saved: str) -> None
```

Open a file that [save](/reference/python/pywui.files#pywui-files-save) saved, and nothing else.

`FileNotFoundError` if the user removed it.
