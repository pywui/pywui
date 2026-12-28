---
outline: [2, 3]
---

# pywui.share_target

What the user shares with the app: a picture, a file, a text, a web page.

```toml
# app.toml
[plugins.share-target]
accept = ["image", "text"]  # or "video", "audio", "pdf", "any"
```

The app is then in the share sheet of the phone. In a background task:

```python
from pywui import share_target


async def shared(app_handle: AppHandle) -> None:
    async with share_target.received() as items:
        async for item in items:  # also the one that started the app
            print(item.files, item.text)


def main() -> int:
    return run(commands, background=[shared])
```

| | Android | iPhone |
| --- | --- | --- |
| Files, pictures | yes, several at once | yes, from the apps that share a file |
| Text, web pages | yes | no: Apple wants another program for them |

On a computer, there is no share sheet: nothing ever comes.

The files are copies, in the temporary folder of the app: move those to keep. They come from
another app: check them like any file that you did not make.

To send something to another app: [`pywui.device.share`](/reference/python/pywui.device#pywui-device-share).

## Shared <Badge type="info" text="class" /> {#pywui-share_target-shared}

```python
Shared(
    files: list[Path] = list[Path](),
    text: Optional[str] = None,
    title: Optional[str] = None,
)
```

What the user shared, once.

### files <Badge type="info" text="attribute" /> {#pywui-share_target-shared-files}

```python
files: list[Path] = field(default_factory=(list[Path]))
```

### text <Badge type="info" text="attribute" /> {#pywui-share_target-shared-text}

```python
text: Optional[str] = None
```

The text; the address, for a web page.

### title <Badge type="info" text="attribute" /> {#pywui-share_target-shared-title}

```python
title: Optional[str] = None
```

The one of the web page or of the mail, when the other app gives it.

## received <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-share_target-received}

```python
async def received() -> AsyncIterator[AsyncIterator[Shared]]
```

What is shared from now on, and what started the app.
