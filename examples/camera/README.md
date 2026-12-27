# Camera

A camera of your own: a frame, filters and a gallery, on your computer and on your phone. One project, no Kotlin.

```bash
npm install
uv sync
uv run pywui dev            # this computer
uv run pywui android dev    # a phone with a cable
uv run pywui test
```

| | |
|---|---|
| The camera | a `<video>`, with `getUserMedia()`: `src/App.tsx` |
| The frame and the buttons over it | HTML and CSS |
| The filters | CSS while you look, the same matrix on the picture that is kept: `src/filters.ts` |
| The files | Python: `src-python/camera_app/__init__.py` |

`[plugins.camera] page = true` in `app.toml` lets the page of an Android app ask for the camera.
To take a picture without a page of your own, `await camera.take_picture(path)` is enough.
