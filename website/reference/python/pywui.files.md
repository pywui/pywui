---
outline: [2, 3]
---

# pywui.files

Exchange files with the user: ask for one, save one where they find it, show it.

```toml
# app.toml
[plugins.files]
```

```python
from pywui import files

for picture in await files.pick("image", multiple=True):
    ...  # a `Path`

saved = await files.save(report, "May.pdf")
await files.show(saved)

video = files.page_url(clip)  # for the page: `<video src={video}>`
```

| | `save()` puts it in | `show()` opens |
| --- | --- | --- |
| Computer | Downloads | the app of the user for this file |
| Android 10+ | Downloads | the app of the user for this file |
| iPhone | the app Files, in the folder of your app | a preview, with a button to share |

To send a file to another app: [`pywui.device.share`](/reference/python/pywui.device#pywui-device-share).

## Kind <Badge type="info" text="attribute" /> {#pywui-files-kind}

```python
Kind = Literal['any', 'image', 'video']
```

What the user can choose.

## page_url <Badge type="info" text="function" /> {#pywui-files-page_url}

```python
def page_url(path: Union[str, PathLike[str]]) -> str
```

The address of a file of the disk, for `<video>`, `<audio>` or `<img>` in the page.

Only for this app, while it runs: do not store it, ask again. The page gets this file, and
no other of its folder. On an iPhone, the file has to be in the folders of the app, as
those of [pick](/reference/python/pywui.files#pywui-files-pick) are.

## pick <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-files-pick}

```python
async def pick(kind: Kind = 'any', *, multiple: bool = False) -> list[Path]
```

Let the user choose a file, or several; `[]` if they gave up.

`"image"` and `"video"` open the gallery on a phone. It asks for no permission: the app
only gets what is chosen.

On a phone, these are copies, in the temporary folder of the app: move those to keep. On a
computer, they are the files themselves.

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
