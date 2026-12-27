# Python Packages

Add a package like for any Python project:

```sh
uv add humanize
```

If `android dev` is running, the package goes to the phone and the app restarts. That is all.

## Which packages work?

Most of them. There are two kinds:

| | Examples | On Android |
| --- | --- | --- |
| Written in Python only | requests, rich, humanize, SQLAlchemy | always work |
| With compiled parts | numpy, pandas, pillow, pydantic, cryptography | need a version made for Android |

For the second kind, Pywui looks in this order:

1. **PyPI**, the usual site of Python packages. More and more have an Android version.
2. **The indexes of your project.** New projects have the one of [Flet](https://flet.dev), another Python project,
   which builds many packages for Android: pandas, scipy, opencv, pillow, lxml...

   ```toml
   # pyproject.toml
   [tool.pywui.android]
   index-urls = ["https://pypi.flet.dev"]
   ```

3. **The source code**, compiled on your computer. It needs more tools: see [below](#build-a-package-yourself).

[Look for a package at Flet](https://pypi.flet.dev), or simply try: `uv add` then `android dev` say if it is missing.

::: tip pydantic needs this index
Remove it only if your app does not use pydantic, or once pydantic is on PyPI for Android.

If this index does not answer, Pywui goes on without it: we keep a
[copy of the files of pydantic](https://github.com/pywui/pywui/releases/tag/wheels) for Android and iPhone. The other
packages of the index have no copy.
:::

**On iPhones**, it is the same, with the table `[tool.pywui.ios]`: numpy and pillow are on PyPI for iOS, and Flet
has pydantic and many others.

## What cannot work

- A package that runs **another program** (`ffmpeg`, `git`, `chrome`): a phone does not have it.
- A package that opens **its own windows** (tkinter, PyQt): the page is your window.
- **PyTorch** and **TensorFlow** have no version for this. For AI on the phone, look at `onnxruntime` or a server.

## My app is big, or slow to open

A small app is a file of 21 MB. Each package adds its size.

- Import the big ones where they are used, not at the top of the file. The app opens faster:

  ```python
  @commands.command()
  async def statistics() -> list[float]:
      import pandas as pd  # loaded the first time only
      ...
  ```

- Leave out what you do not use. The paths start in `site-packages`:

  ```toml
  [tool.pywui.android]
  exclude = ["numpy/f2py", "babel/locale-data/[!ef]*"]
  ```

`android run` writes the time that your page took to be ready.

## The versions can be different

The phone gets the versions of `uv.lock`, and exactly the same files: an index cannot replace a package by another.

Some versions have no build for phones yet. Then the newest one that has it is taken, and also for the packages that need
it: the terminal says which. To choose one, write it in `pyproject.toml`: `"pillow == 12.1.0"`.

## Build a package yourself

When there is no Android version anywhere, Pywui tries to compile it. Install, in Android Studio, **Settings →
Languages & Frameworks → Android SDK → SDK Tools → NDK (Side by side)**. Then:

- for a package in Rust: [Rust](https://rustup.rs), and `rustup target add aarch64-linux-android`;
- for a package in C: nothing more. The first time downloads 2.4 GB.

The next build starts by itself, once for each version. Some packages cannot be compiled for Android without changes in
their code.
