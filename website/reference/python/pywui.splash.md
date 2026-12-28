---
outline: [2, 3]
---

# pywui.splash

The splash screen: over the whole app, when there is nothing useful to see yet.

```toml
# app.toml
[plugins.splash]
background = "#17191c"
```

It is there from the start of the app, and leaves by itself once the page is drawn. Your app
can also show it later, while it opens a large file or loads a model:

```python
from pywui import splash

splash.show("Opening the project")
splash.step("Loading the model", 0.4)
splash.hide()

with splash.during("Synchronizing"):  # hidden at the end, even after an error
    synchronize()
```

The page has the same functions, without a command of the app:

```ts
import { splash } from "pywui";

await splash.during("Synchronizing", () => synchronize());
```

These functions return at once, and work in any thread, in `def` and in `async def`.

| In `[plugins.splash]` | |
| --- | --- |
| `hide` | `"auto"`: once the page is drawn. `"manual"`: only when you call `hide()` |
| `image` | a PNG, relative to `app.toml`; the icon of the app without it, `""` for none |
| `background` | `#rrggbb`; without it, the `backgroundColor` of the window, else white |
| `image_dark`, `background_dark` | the same, when the system is in dark mode |
| `color` | `#rrggbb` of the progress bar; without it, black or white |
| `text` | shown from the start |

On Android and on an iPhone, the system draws it before Python starts. On a computer, it is in
the first window of `app.toml`, which opens once Python has started.

## during <Badge type="info" text="function" /> {#pywui-splash-during}

```python
def during(text: str = '') -> Generator[None, None, None]
```

Cover the app until the end of the `with`, even after an error.

Several jobs can do it together, in Python and in the page: the screen leaves with the
last one.

## hide <Badge type="info" text="function" /> {#pywui-splash-hide}

```python
def hide() -> None
```

Uncover the app now, whoever covered it: Python or the page.

## is_visible <Badge type="info" text="function" /> {#pywui-splash-is_visible}

```python
def is_visible() -> bool
```

Whether the app is covered.

## reload <Badge type="info" text="function" /> {#pywui-splash-reload}

```python
def reload(text: str = '') -> None
```

Load the page again behind the screen, which leaves once the new page is drawn.

After a change of language or of account, for example.

## show <Badge type="info" text="function" /> {#pywui-splash-show}

```python
def show(text: str = '') -> None
```

Cover the app, until [hide](/reference/python/pywui.splash#pywui-splash-hide).

To cover it for the time of a job, [during](/reference/python/pywui.splash#pywui-splash-during) cannot be forgotten.

## step <Badge type="info" text="function" /> {#pywui-splash-step}

```python
def step(text: Optional[str] = None, progress: Optional[float] = None) -> None
```

Change what the screen says, if it is there: it is not shown by this.

`text`: `None` keeps the one before. `progress`: from 0 to 1; `None` when it is not known,
the bar then only moves.
