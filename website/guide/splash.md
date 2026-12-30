# Splash Screen

An app starts with nothing to show: Python loads, then the page, then its data. `pywui.splash` covers these moments with your image and
your colors, on phones and on computers. Your code can also show it again, whenever there is nothing useful to see.

```toml
# app.toml
[plugins.splash]
```

That is all: the icon of your app is shown until the page is drawn. It never waits for nothing. An app made with `pywui new` already has it;
remove the table to do without it.

## Your image, your colors

```toml
[plugins.splash]
image = "icons/logo.png"
background = "#ffffff"
image_dark = "icons/logo-dark.png"     # when the system is in dark mode
background_dark = "#17191c"
color = "#ffd43b"                      # of the progress bar
text = "Opening your notes"
```

| | Without it |
|---|---|
| `image` | the first PNG of `icon` in `[bundle]`; `""` shows none |
| `background` | the `backgroundColor` of the first window, else white |
| `image_dark`, `background_dark` | the same as in light mode |
| `color` | black or white, whichever is seen on the background |
| `text` | no text, and no bar |

The images are PNG files, square if possible, 512 pixels or more. They are drawn 112 points wide.

## Show it from Python

```python
from pywui import splash


@commands.command()
def open_project(path: str) -> None:
    with splash.during("Opening the project"):
        load(path)
        splash.step("Reading the pictures", 0.6)
        read_pictures(path)
```

`during` hides the screen at the end, even after an error. Without a `with`:

| | |
|---|---|
| `splash.show("Loading")` | covers the app until `hide()` |
| `splash.step("Almost there", 0.8)` | changes the text and the bar; `step(progress=0.9)` only the bar |
| `splash.hide()` | uncovers the app now |
| `splash.reload("Another language")` | loads the page again behind the screen |
| `splash.is_visible()` | |

They return at once, and work in `def`, in `async def` and in any thread.

## Show it from the page

```ts
import { splash } from "pywui";

await splash.during("Synchronizing", async () => {
  await synchronize();
});
```

`show`, `step`, `hide` and `reload` exist too, with the same meaning. It is the same screen: when Python and the page both work, it leaves
with the last one.

## Open the window before the slow modules

An AI library or `pandas` can take seconds to import, and an app opens its window only once its modules are loaded. `pywui startup` names the
slow ones. Import them inside the functions that use them, and give their names to `preload`:

```python
@commands.command()
def read_table(path: str) -> list[str]:
    import pandas  # not at the top of the file

    return list(pandas.read_csv(path).columns)


def main() -> int:
    return run(commands, preload=["pandas"])
```

The window opens at once. The modules load in a thread, and the splash screen leaves when they are ready. Without `[plugins.splash]`, the page
can be used right away, and the first function that needs a module waits for it. `preload` takes your own modules too (`"my_app.model"`), but
not those with commands: the page could call them too early.

## Decide when the start is over

By default, the screen leaves once something is drawn in the page. If your page first draws an empty frame, or prepares a 3D scene, say
yourself when it is ready:

```toml
[plugins.splash]
hide = "manual"
```

```ts
await loadEverything();
await splash.hide();
```

If nobody calls `hide()`, a warning is in the logs after 15 seconds.

## When to use something else

The screen covers the whole app: nothing can be touched behind it. For a list that loads or a button that works, show it in your page, at
its place.

## On each system

| | What draws it | |
|---|---|---|
| Android | the system, from the touch on the icon | the text and the bar come a moment later |
| iPhone | the system, from the touch on the icon | the same |
| macOS, Windows, Linux | the first window of `app.toml` | it opens once Python has started |

The first web page after Windows starts can take several seconds: Windows reads WebView2 from the disk. With `[plugins.splash]`, your image is
there during that time; without it, the window is empty.

On a phone, build the app again after a change of `[plugins.splash]`: the first image is in the app itself.
On a computer, it covers the first window; the other windows are not covered.
