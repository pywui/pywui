# PyTauri Next Is Now Pywui

Since the version 0.10, **PyTauri Next** has a new name: **Pywui** ("pie-wee"). It is the same project, by the same people,
with the same features. Your app does not change for its users.

**Why?** The project went its own way: phones, no Rust, its own command line. Its name was too close to the one of the project
it comes from, [pytauri](https://github.com/pytauri/pytauri), and to the one of Tauri, which is a trademark.

## In one command

In the folder of your project, with your work committed:

```sh
uvx pywui-cli migrate      # shows the changes, then asks
uv lock --upgrade && uv sync
npm install                # or pnpm, yarn, bun
```

Then start your app: `uv run pywui dev`.

::: tip No hurry
The old packages still work: their last version, 0.10, brings Pywui and gives its modules under their old names, with a warning.
They will stop at Pywui 1.0.
:::

## What changes

| Before | Now |
| --- | --- |
| `pytauri-next-wheel`, `pytauri-next` | `pywui` |
| `pytauri-next-cli` | `pywui-cli` |
| npm `pytauri-next` | `pywui` |
| `uv run pytauri-next dev` | `uv run pywui dev` |
| `from pytauri_wheel import Commands, run` | `from pywui import Commands, run` |
| `from pytauri_plugins import dialog` | `from pywui.plugins import dialog` |
| `from pytauri_utils.store import Store` | `from pywui.store import Store` |
| `from pytauri.menu import Menu` | `from pywui.menu import Menu` |
| `[tool.pytauri-next]` | `[tool.pywui]` |
| the permission `pytauri-next:default` | `pywui:default` |
| `PYTAURI_NEXT_SRC`, `PYTAURI_ANDROID_KEYSTORE`... | `PYWUI_SRC`, `PYWUI_ANDROID_KEYSTORE`... |
| Kotlin `pytauri.Plugin` | `pywui.Plugin` |

## What does not change

- **The `identifier` of your app.** `migrate` never touches it: with another one, it would be another app, without the data of
  your users.
- **Your signing keys.** They stay in `~/.pytauri-next`, and Pywui finds them there.
- **An app already installed on a phone.** After its update, its icon stays on the home screen, and its periodic tasks and
  planned notifications go on.

## Check these yourself

- The workflows of your CI: secrets keep their names, `migrate` only changes the files of the project.
- A plugin written by someone else: it works as it is, until its author migrates it.
