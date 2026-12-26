---
outline: [2, 3]
---

# pywui.documents

The documents that the user opens with the app, by a double click or by *Open with*.

```toml
# app.toml
[plugins.documents]
extensions = ["csv", "coins"]
```

In a background task:

```python
from pywui import documents


async def open_documents(app_handle: AppHandle) -> None:
    async with documents.opened() as paths:
        async for path in paths:  # also the one that started the app
            print(path.read_text())


def main() -> int:
    return run(commands, background=[open_documents])
```

It is the document of the user, not a copy: write in it when they save.

On computers, once the app is **installed**. On a phone, nothing ever comes: an app there gets
copies, with [`pywui.share_target`](/reference/python/pywui.share_target).

## opened <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-documents-opened}

```python
async def opened() -> AsyncIterator[AsyncIterator[Path]]
```

The documents opened from now on, and those that came before, like that of the start.
