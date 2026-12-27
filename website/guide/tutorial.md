# Tutorial: from zero to a self-updating release

In this tutorial you build a small app, ship it for macOS, Linux and Windows from
GitHub, then publish a second version that installed copies pick up by themselves.

The finished result is the
[Video Downloader example](https://github.com/pywui/pywui/tree/main/examples/video-downloader):
[download it](https://github.com/pywui/pywui/releases/latest) to see where
you are going.

You need [uv](https://docs.astral.sh/uv/), Node.js and a GitHub repository. No Rust.

## 1. Create the app

```bash
uvx pywui-cli new my-app -m npm -t react-ts -y
cd my-app
npm install
uv sync
uv run pywui dev
```

A window opens. Keep it running: every save below reloads it.

## 2. Add a Python command

In `src-python/my_app/__init__.py`, next to `greet`:

```python
import platform

from pydantic import BaseModel


class SystemInfo(BaseModel):
    os: str
    python: str


@commands.command()
async def system_info() -> SystemInfo:
    return SystemInfo(os=platform.platform(), python=platform.python_version())
```

Saving regenerates the TypeScript client (`src/client/`), so the frontend calls it
with types:

```tsx [src/App.tsx]
import { useEffect, useState } from "react";
import { pyInvoke } from "pywui";

const [info, setInfo] = useState<{ os: string; python: string }>();
useEffect(() => {
  pyInvoke<{ os: string; python: string }>("system_info").then(setInfo);
}, []);
// ...
<p>{info && `${info.os}, Python ${info.python}`}</p>
```

More: [Commands](/guide/commands),
[Events & Channels](/guide/events-channels).

## 3. Make it update itself

```bash
uv run pywui add updater     # check and install updates
uv run pywui add process     # restart after the update
uv run pywui signer generate # ~/.pywui/my-app.key (+ .pub)
```

Point the app at your GitHub releases (replace `me/my-app`), with the public key
`signer generate` printed. These tables **are already in the files**: add the lines under them, a table written twice is an error.

```toml [src-python/my_app/app.toml]
[bundle]
createUpdaterArtifacts = true

[plugins.updater]
pubkey = "dW50cnVzdGVkIGNvbW1lbnQ6..."
endpoints = ["https://github.com/me/my-app/releases/latest/download/latest.json"]
```

```toml [pyproject.toml]
[tool.pywui]
updater-url = "https://github.com/me/my-app/releases/latest/download"
```

Then offer the update when the app starts:

```tsx [src/App.tsx]
import { checkForUpdate, type AppUpdate } from "pywui/updater";

const [update, setUpdate] = useState<AppUpdate | null>(null);
useEffect(() => {
  checkForUpdate().then(setUpdate); // null: up to date, offline or no release yet
}, []);
// ...
{update && (
  <button onClick={() => update.install()}>
    Update to {update.version} and restart
  </button>
)}
```

## 4. Release from GitHub

Commit the project and push it to GitHub. Then, once:

```bash
uv run pywui ci --github     # writes .github/workflows/release.yml
uv run pywui ci secrets      # sends the key of the updates, with `gh`
git add -A && git commit -m "Release from GitHub" && git push
```

Ship version 0.1.0, the one in `app.toml`:

```bash
uv run pywui release 0.1.0
```

When the builds have ended (follow them in the *Actions* tab), a draft is in the *Releases* page, with the `.dmg`, the `.AppImage`,
the `.deb`, the Windows `-setup.exe` and the Android `.apk`. **Publish it**, then install one.

All the details: [Release from GitHub or GitLab](/guide/ci).

## 5. Ship an update

Change something visible, commit it, then:

```bash
uv run pywui release minor    # 0.1.0 → 0.2.0
```

Publish the draft, and open the installed 0.1.0: it offers 0.2.0, installs it and
restarts on the new version.

## Next steps

- Sign the app so that macOS and Windows open it without warnings:
  [macOS](/distribute/macos), [Windows](/distribute/windows).
- Other packages (`.deb`, `.rpm`, `.msi`): [Distribute](/distribute/).
- Store data: [Store](/guide/store), [SQL](/guide/sql).
