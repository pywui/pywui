# AI Agents

Pywui ships an **agent skill**: instructions that teach AI coding agents (Claude
Code, Claude.ai, and any agent that reads `SKILL.md` files) how to create, extend and
ship a Pywui app, on computers and on phones: which module does what the user asks, the project layout, commands, events, concurrency (long
commands, background tasks, `lifespan`, a FastAPI server), windows, tray and menus,
plugins, `app.toml`, tests, the CLI, packaging, releases from GitHub or GitLab, and the mistakes to avoid. With it, an agent writes code that matches
the current API instead of guessing from older PyTauri or Tauri examples.

<Clip src="/assets/ai.mp4" label="An AI makes an app from one sentence, then the app runs on a Mac, on Android and on an iPhone" />

One sentence to Claude Code, with this skill: *"Make a habit tracker with streaks, for my computer and my phone."* The first version came in
1 minute 34 seconds, and nobody changed a line: its code is in [`examples/habits`](https://github.com/pywui/pywui/tree/main/examples/habits). The
clock of the video is the real one; the phones are an emulator and a simulator.

## Install

::: code-group

```bash [Claude Code (this project)]
mkdir -p .claude/skills
curl -sL https://pywui.vercel.app/skills/pywui.tar.gz | tar -xz -C .claude/skills
```

```bash [Claude Code (all projects)]
mkdir -p ~/.claude/skills
curl -sL https://pywui.vercel.app/skills/pywui.tar.gz | tar -xz -C ~/.claude/skills
```

:::

**Claude.ai / Claude desktop**: download
[pywui.skill](https://pywui.vercel.app/skills/pywui.skill) and upload
it in *Settings → Capabilities → Skills*.

The agent then uses it on its own whenever you ask for something like *"make me a desktop
app in Python to rename photos"*, *"release version 1.2 for all the systems"*, *"put my app on Android and remind me every hour"*, *"add a settings page saved with the store plugin"* or
*"run a FastAPI server inside the app"*.

**Other agents** (Cursor, Copilot, Codex, Windsurf...): point them to the docs in your
project's `AGENTS.md` (or `.cursor/rules`, `.github/copilot-instructions.md`):

```md
This is a Pywui app (Python backend, web frontend).
Before changing it, read https://pywui.vercel.app/skills/pywui/SKILL.md
and follow it; the full docs are at https://pywui.vercel.app/llms-full.txt.
```

## Ask for an app

Install the skill, open an empty folder, and describe what you want. The skill knows which part of Pywui does it, and what a phone cannot do.

| Say | It uses |
|---|---|
| *"Make an app for my expenses, on my computer and my phone, with a chart per month"* | SQLite, the look of each system |
| *"Make an app that reads QR codes with the camera and keeps a list"* | the [camera in the page](live-ai.md), or the scanner |
| *"Here is my YOLO model: make an app that counts the boxes on the shelf"* | ONNX Runtime, a live camera |
| *"Make a podcast player that goes on with the screen off"* | `audio` |
| *"Remind me to drink every two hours, even when the app is closed"* | `background`, `notifications` |
| *"Put my FastAPI project in a window, with an installer"* | a server in the app, `build` |

To see it on your Android phone without Android Studio, ask for `pywui go`, and scan the code with [Pywui Go](android-go.md).

## Let it use your app { #mcp }

With `pywui mcp`, the agent starts your app, reads its page, clicks, types, takes pictures and reads the errors. It checks its own work before it
says that it is done. It works with every agent that speaks [MCP](https://modelcontextprotocol.io), on macOS, Windows and Linux.

In the folder of your project:

::: code-group

```bash [Claude Code]
claude mcp add pywui -- uv run pywui mcp
```

```json [Cursor (.cursor/mcp.json)]
{ "mcpServers": { "pywui": { "command": "uv", "args": ["run", "pywui", "mcp"] } } }
```

```json [VS Code (.vscode/mcp.json)]
{ "servers": { "pywui": { "command": "uv", "args": ["run", "pywui", "mcp"] } } }
```

:::

Then ask: *"Add a button that deletes a task, and try it in the app."*

| Tool | |
|---|---|
| `start`, `restart`, `stop` | the app, with `pywui dev` and its hot reload |
| `page` | what is on the page, as text; each button and field has a reference: `[e5] button "Save"` |
| `click`, `fill`, `press` | what a person does; they answer with the page that follows |
| `screenshot` | the look of the page, even behind other windows |
| `log` | `print`, `logging`, tracebacks, and the console of the page |
| `call_command` | a command of Python, like the page calls it |
| `run_script` | JavaScript in the page |

The window opens on your screen, and you see what the agent does. It uses the real app, with its real data: if your app sends e-mails or deletes
files, say what it may try. Nothing leaves your computer but what the agent reads. A built app has none of this.

## What's inside

| File | Content |
|---|---|
| [`SKILL.md`](https://pywui.vercel.app/skills/pywui/SKILL.md) | the workflow: create, write commands, call them, plugins, dev, build, verify |
| `references/recipes.md` | from an idea to an app: which module for what, a live camera, AI models, videos and files, what cannot work, the examples |
| `references/architecture.md` | default layout of the Python package (layers, naming), used when you do not ask for another |
| `references/python-api.md` | commands, channels, events, concurrency (long commands, background tasks, `lifespan`, FastAPI), state, windows, tray and menus, exit and errors, testing |
| `references/plugins.md` | native plugins, store / sql / log / keyring, writing plugins |
| `references/config.md` | `app.toml`, capabilities, `[tool.pywui]` |
| `references/distribute.md` | bundles per OS, icons, signing, updates, releases from GitHub and GitLab |
| `references/android.md` | everything about phones: each feature with its code, the background process, packages, Kotlin plugins, release, errors |
| `references/ios.md` | iPhone and iPad |
| `references/dev.md` | how an agent runs `dev`: in the background, with its keys, its log, screenshots; what a hot reload does |
| `references/cli.md` | every `pywui` command and flag |

The source lives in the repository, in
[`skills/pywui/`](https://github.com/pywui/pywui/tree/main/skills/pywui).

## llms.txt

For agents and tools that read [`llms.txt`](https://llmstxt.org):

- <https://pywui.vercel.app/llms.txt>: an index of this documentation, with the
  facts an agent most often gets wrong;
- <https://pywui.vercel.app/llms-full.txt>: the whole guide, distribution and
  CLI/config reference in one file, to paste into a chat or a context window.

## Tips

- Ask the agent to verify its work: `uv run pywui test` (tests of the commands),
  `uv run pywui gen-ts` + `npx tsc --noEmit` (frontend types), `uv run
  pywui inspect` (config and capabilities). The skill tells it to.
- On a computer, give it [`pywui mcp`](#mcp): without it, it cannot see the window. On Android, it can take screenshots of an emulator by itself.
- Update the skill when you update Pywui: run the install command again.
