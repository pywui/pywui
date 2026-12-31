# Quick Start

`pywui new` scaffolds a complete app: a [Vite](https://vite.dev) frontend and a
Python package, already wired together.

::: tip Nothing to install
[Pywui Studio](https://pywui-hub.vercel.app/studio) writes and runs a Pywui app in your browser. Try it there first, then come back to make yours.
:::

## Scaffold

```bash
uvx pywui-cli new        # or: pipx run pywui-cli new
```

It asks, with arrow keys and Enter:

```text
? Project name pywui-app
? Identifier com.pywui-app.app
? Choose your package manager  (Use arrow keys)
 » npm
   pnpm
   yarn
   bun
? Choose your UI template
 » Vanilla
   React
   Vue
   Svelte
   Solid
   Preact
? Choose your UI flavor
 » TypeScript
   JavaScript
```

Or give everything as options (nothing is asked for what is given; `-y` takes the
defaults for the rest):

```bash
uvx pywui-cli new my-app --manager pnpm --template react-ts --identifier com.example.my-app
```

Or start from a finished app, and change it: `coins` (what you spend), `habits` (a tracker) or `player` (music and videos).

```bash
uvx pywui-cli new my-money --from coins
```

`--from` also takes the address of an app on GitHub: see those of [Pywui Hub](https://pywui-hub.vercel.app/apps).

Something does not work? `uvx pywui-cli doctor`, in the folder of the project, finds what is wrong and repairs what it can.

| Option | Values |
|---|---|
| `-m`, `--manager` | `npm`, `pnpm`, `yarn`, `bun` |
| `-t`, `--template` | `vanilla`, `react`, `vue`, `svelte`, `solid`, `preact` (JavaScript), each with a `-ts` variant (TypeScript) |
| `--identifier` | reverse domain name, e.g. `com.example.my-app` (default `com.<name>.app`) |
| `--fastapi` | add a FastAPI server inside the app (`server.py`: FastAPI on 127.0.0.1, with a token per run) |
| `--ci` | `github` or `gitlab`: the file that [builds and releases the app](ci.md) on every system |
| `-y`, `--yes` | do not ask, use the defaults |
| `-f`, `--force` | overwrite a non-empty directory |

The project name must be lowercase letters, digits and `-` (e.g. `my-app`) and must not
be a module of Python's standard library; the Python package is the same name with `_`
(`my_app`). A second argument creates it elsewhere than `./my-app`.

::: tip Already have a frontend?
Run `pywui init` in it: it adds the Python app to your existing project (see the
[CLI reference](../reference/cli.md#init)).
:::

## Install

```bash
cd my-app
npm install     # or pnpm install / yarn / bun install
uv sync         # .venv with pywui and pywui-cli
```

## Run

```bash
uv run pywui dev
```

This starts the Vite dev server, waits for it, then opens your app window. The same project runs on a
[phone](android.md): `uv run pywui go` with [Pywui Go](android-go.md), `android dev`, or [`ios dev`](ios.md) on a Mac.

![The new app: a sidebar on a computer, tabs at the bottom on an iPhone and on Android](/new-app.png)

Now edit and save:

| You change | What happens |
|---|---|
| a frontend file (`src/App.tsx`...) | Vite updates the page, the app keeps running |
| a `.py` file (e.g. the `greet` command) | the code is reloaded **inside the running app** |
| `app.toml` or `capabilities/` | the app restarts |

If a reload fails (a syntax error...), the previous code keeps running: fix it and save
again. `pywui dev --cold` restarts the app on every `.py` change instead, which is
needed when you change `main()` itself. All options: [CLI reference](../reference/cli.md#dev).

## One page, two shapes

The new app looks like an app of the system it runs on, with the same page and the same Python code:

| | Computer | iPhone | Android |
|---|---|---|---|
| Pages | a sidebar | tabs at the bottom, above the home bar | tabs with a pill, as in Material 3 |
| Lists | in a panel | grouped and inset, with round checks | cards |
| A new task | at the top | at the bottom, near the thumb | at the bottom, near the thumb |
| Changing page | Ctrl+1, Ctrl+2... (Cmd on a Mac) | the tabs | the tabs, and the Back button |

All follow the dark mode of the system. On phones, the page goes behind the bars of the system and leaves room for them, and the
tabs make place for the keyboard. Three files of `src/` do it:

- `shell.ts`: the list of the pages. Add yours there, then show it in `App`.
- `style.css` (or `index.css`, `app.css`: it depends on the template): the colors are at the top, and
  `@media (max-width: 600px)` is the shape of the phone. A narrow window has it too: try it without a phone.
- `App.tsx` (`App.vue`, `main.ts`...): what the pages show. A list is a `div class="list"`, and a form with the class `composer` stays
  above the tabs.

For a detail of one system, write `[data-platform="ios"]` in the CSS (or `android`, `macos`, `windows`, `linux`).

## What the demo shows

The tasks are kept by Python, in a [store](store.md). The template also demonstrates the three ways Python and the frontend talk to each other:

| Direction | Python | Frontend |
|---|---|---|
| frontend → Python | `@commands.command()` | `pyInvoke("greet", { name })` |
| Python → frontend, streaming | `channel.send_model(...)` in a command | `pyInvoke("count", new Channel(cb))` |
| Python → frontend, events | `Emitter.emit(app_handle, "tick", model)` | `listen("tick", cb)` |

Continue with the [project structure](project-structure.md), then
[commands](commands.md).

## Build and ship

```bash
uv run pywui build
```

It builds the frontend, the Python wheel (`target/wheels/`), then the installable app of
the OS you run it on (`target/bundle/`): `.app` and `.dmg` on macOS, `.deb` and AppImage
on Linux, an `.exe` and its installer on Windows. See [Distribute](../distribute/index.md).

For the other systems, let GitHub or GitLab build: `pywui ci --github`, then `pywui release patch`. See
[Release from GitHub or GitLab](ci.md).

