# Distribute

## Contents

- Build outputs per OS
- Icons
- Code signing (macOS, Windows)
- Auto-updates
- CI for all three OSes
- Publishing the wheel

## Build

```bash
uv run pywui build                # frontend → target/wheels/ → target/bundle/
uv run pywui build -b dmg         # only some bundles
uv run pywui build --no-bundle    # wheel + sdist only
uv run pywui bundle               # bundles again from the last wheel
```

| OS | `-b` values | Output in `target/bundle/` | Extra tools |
|---|---|---|---|
| macOS | `app,dmg` | `macos/My App.app`, `macos/My App_0.1.0.dmg` | none |
| Linux | `deb,appimage,rpm` | `deb/*.deb`, `appimage/*.AppImage`, `rpm/*.rpm` | `rpmbuild` for rpm; appimagetool auto-downloaded |
| Windows | `app,nsis,msi` | `app/My App/My App.exe`, `nsis/*-setup.exe`, `msi/*.msi` | NSIS (`pywui doctor -y` installs it), WiX 6 for msi |

- Bundles embed a trimmed Python (bytecode only, zipped stdlib): users install nothing.
  A new project is ~49 MB installed on macOS (~19 MB `.dmg`).
- A machine builds only its own OS's bundles (no cross-compiling): use CI.
- Linux: build on the oldest distro to support; the runtime needs glibc ≥ 2.35
  (Ubuntu 22.04+).
- `uv run pywui info` checks the build tools of the current OS; run it first when
  a build fails.

## Icons

```bash
uv run pywui icon my-logo.png    # square, 1024×1024 PNG recommended
```

Writes `icons/` next to `app.toml` (PNGs, `icon.ico`, `icon.icns`). Keep `bundle.icon` in
`app.toml` listing them.

## Code signing

Unsigned apps work locally but are blocked or warned about elsewhere (Gatekeeper,
SmartScreen). `build` signs automatically when credentials are set:

macOS (Developer ID + notarization):

```bash
export APPLE_SIGNING_IDENTITY="Developer ID Application: Your Name (TEAMID)"
export APPLE_ID=you@example.com APPLE_PASSWORD=app-specific-password APPLE_TEAM_ID=TEAMID
# or API key: APPLE_API_KEY, APPLE_API_ISSUER, APPLE_API_KEY_PATH
# CI: APPLE_CERTIFICATE (base64 .p12) + APPLE_CERTIFICATE_PASSWORD
```

Windows (signtool):

```bash
export WINDOWS_CERTIFICATE="$(base64 -w0 certificate.pfx)" WINDOWS_CERTIFICATE_PASSWORD=...
# or in app.toml: [bundle.windows] certificateThumbprint = "..." (cert store)
# or a key in a cloud HSM (Azure Trusted Signing...): [bundle.windows] signCommand = "sign code ... %1"
```

Never write certificates, passwords or private keys into the repo; use environment
variables or CI secrets.

## Auto-updates

1. Key pair: `uv run pywui signer generate` → `~/.pywui/<project>.key`
   (+ `.pub`). The secret key must stay private and must not be lost: installed apps only
   accept updates signed with it.
2. Config:

   ```toml
   # app.toml
   [plugins.updater]
   pubkey = "<content of the .key.pub>"
   endpoints = ["https://github.com/me/my-app/releases/latest/download/latest.json"]
   [plugins.process]            # to relaunch after installing
   [bundle]
   createUpdaterArtifacts = true
   ```

   ```toml
   # pyproject.toml
   [tool.pywui]
   updater-url = "https://github.com/me/my-app/releases/latest/download"
   ```

3. In the app:

   ```ts
   import { checkForUpdate } from "pywui/updater";
   const update = await checkForUpdate();     // null if up to date / offline
   if (update && confirm(`Install ${update.version}?`)) await update.install((p) => setPct(p));
   // or in the background: await update.download(); later: await update.restart();
   // update.notes: PYWUI_UPDATER_NOTES, else the version's section of CHANGELOG.md
   ```

4. Release: bump `version` in `app.toml`, then

   ```bash
   export PYWUI_SIGNING_PRIVATE_KEY=~/.pywui/my-app.key
   export PYWUI_SIGNING_PRIVATE_KEY_PASSWORD=...
   uv run pywui build
   ```

   Upload the payloads (`.app.tar.gz`, `.AppImage`, `-setup.exe` with their `.sig`) and
   `target/bundle/latest.json`. `pywui ci` does all this on GitHub or GitLab (below).

## CI and releases

Do not write a workflow by hand. `pywui-cli` >= 0.11:

```bash
uv run pywui ci --github        # .github/workflows/release.yml (--gitlab: .gitlab-ci.yml; --no-android)
uv run pywui ci secrets -y      # sends ~/.pywui/<project>.key and .keystore with `gh`/`glab`; asks the key's password
uv run pywui release patch -y   # or minor, major, 1.2.0: writes the version, commits, tags, pushes
```

- `release` publishes for the user: run it, and `ci secrets`, only when they ask. `--no-push` only commits and tags. The first
  release takes the current version: `release 0.1.0`.
- A tag `vX.Y.Z` builds macOS (arm64, x86_64), Linux, Windows and Android, then makes a **draft** GitHub release with the
  installers and one merged `latest.json`. The user publishes the draft; only then do installed apps see the update.
- It works without secrets: apps are then unsigned, without updates, and Android is a test APK. Apple and Windows certificates are
  set by hand (`gh secret set APPLE_CERTIFICATE`...). All names: <https://pywui.vercel.app/guide/ci>.
- The version is `app.toml`'s; a tag made by hand that differs stops the build (`ci check-tag`).
- Not built: iPhone (`pywui ios build` on a Mac). GitLab: no draft, macOS only with the variable `PYWUI_MACOS=1`.
- App in a subfolder of a repository: `ci` refuses; write the workflow at the top with `working-directory`.

## Publishing the wheel

`target/wheels/*.whl` is a normal package (depends on `pywui`, which brings
the platform binary): `uv publish`, then users run `uvx my-app` or `pipx install my-app`.

## Sidecars

Ship a binary your app runs (a compiled Node.js script, `ffmpeg`...) the way Tauri does,
with `bundle.externalBin` in `app.toml`:

```toml
[bundle]
externalBin = ["binaries/node", "binaries/ffmpeg"]
```

Each entry needs one file per platform, named with the Rust target triple (`rustc -Vv`,
`host:`), next to `app.toml`:

```text
binaries/node-aarch64-apple-darwin
binaries/node-x86_64-pc-windows-msvc.exe
binaries/node-x86_64-unknown-linux-gnu
```

`bundle` copies it next to the app's executable without the triple (`node`, `node.exe`)
and signs it (macOS, Windows). It is not stripped or modified. A missing file stops the
build and names the file to add. `pywui dev` links the same files, so the code is
the same in dev and in a bundle. On macOS a sidecar must be a Mach-O binary (not a
script): turn a Node script into one with `bun build --compile` or `@yao-pkg/pkg`.

From Python:

```python
import subprocess

from pywui import sidecar_path

subprocess.run([sidecar_path("binaries/ffmpeg"), "-i", src, dst], check=True)
```

From the frontend, enable the shell plugin (`[plugins.shell]` in `app.toml`) and allow the
sidecar in a capability, like in Tauri: nothing is allowed by default, and `args` lists
what it may receive (`true` for anything, or fixed values and `{ validator = "regex" }`).
Keep scoped permissions in a `.json` capability (`pywui capability grant/revoke`
keep them intact):

```json title="capabilities/sidecar.json"
{
  "identifier": "sidecar",
  "windows": ["main"],
  "permissions": [
    {
      "identifier": "shell:allow-execute",
      "allow": [{ "name": "binaries/node", "sidecar": true, "args": ["script.js", { "validator": "\\S+" }] }]
    }
  ]
}
```

```ts
import { Command } from "pywui/shell";

const out = await Command.sidecar("binaries/node", ["script.js", "x"]).execute();
```

Use `shell:allow-spawn` the same way for `spawn()` (long-running sidecars, streamed output).

Under `dev`, the sidecar sits next to the dev executable (the dev `.app` on macOS, the
venv's `python` elsewhere): `sidecar_path()` always finds it, and `Command.sidecar` does
where the process reports that folder as its executable's.

## Protect some modules

`[tool.pywui] protect = ["my_app.licence", "my_app.services.*"]` compiles these modules with Cython in built apps (not in `dev`). Needs a
C compiler. Not for an `__init__.py`. It slows down a reader, it hides no secret: keys of an API stay on a server.
