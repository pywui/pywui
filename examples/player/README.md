# Player

Your music and your videos, on your computer and on your phone: one project, no Kotlin.

```bash
npm install
uv sync
uv run pywui dev      # this computer
uv run pywui go       # a phone with Pywui Go
uv run pywui test
```

| | |
|---|---|
| Choose files | `files.pick()` |
| Music, also when the screen of the phone is off | `pywui.audio` |
| A video of the disk in the page | `files.page_url()`, then `<video>` |
| The buttons over the video | HTML and CSS: `src/Theater.tsx` |
| The whole screen, turned | `setFullscreen()`, `setOrientation()` of `pywui/screen` |

Keys: space, `f` for the whole screen, Escape.
