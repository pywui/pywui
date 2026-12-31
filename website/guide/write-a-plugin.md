# Write a Plugin

A **Python plugin** is a reusable group of commands under a common prefix:
`pyInvoke("<plugin>:<command>")`. Use them to share features between apps, or
to organize a large app.

::: info Python plugins vs built-in plugins
[Built-in plugins](plugins.md) (dialog, fs, notification...) are native and shipped
in `pywui`: enable them in `app.toml`. Python plugins are pure Python,
and only add commands. Both can be used together.
:::

## Write a plugin

```python [counter.py]
from pywui.plugin import Plugin

counter = Plugin("counter")


@counter.command()
async def increment(body: int) -> int:
    return body + 1


@counter.command("reset")  # custom command name
async def reset_counter() -> int:
    return 0
```

Plugin names are lowercase letters, digits and `-`. Commands accept the same
arguments as [regular commands](commands.md): `body`, `app_handle`,
`webview_window`, state...

## Install it

```python [__init__.py]
from pywui import Commands
from .counter import counter

commands = Commands()
counter.install(commands)  # at module level, next to `commands`
```

`install` refuses duplicated command names, so two plugins can't silently override each
other. Install plugins where `commands` is created (not in `main()`): hot reload and the
[TypeScript client](typescript.md) then see their commands.

## Call it

```ts
const n = await pyInvoke<number>("counter:increment", 41); // 42
await pyInvoke("counter:reset");
```

## Configurable plugins

Subclass `Plugin` to take options and keep internal state:

```python
from pywui.plugin import Plugin


class Kv(Plugin):
    def __init__(self, name: str = "kv") -> None:
        super().__init__(name)
        self._data: dict[str, str] = {}
        self.command("get")(self.get)
        self.command("set")(self.set)

    async def get(self, body: str) -> str | None:
        return self._data.get(body)

    async def set(self, body: dict[str, str]) -> None:
        self._data.update(body)
```

The [Store](store.md) and the [SQL plugin](sql.md) are built exactly this way.

## Publish it on PyPI

Start from a ready project:

```bash
uv run pywui plugin new my-tools   # creates pywui-my-tools/
```

It has the plugin class, its `pywui.plugins` entry point, a test and a README;
`uv add ./pywui-my-tools` installs it in an app, `[plugins.my-tools]` enables it. With
`--android`, it also has a Kotlin side: see [Write Kotlin](android-kotlin.md).

Any Python package can provide a plugin: declare a factory in the
`pywui.plugins` entry point group. It is called with the keys of the plugin's
table in `app.toml` and returns the `Plugin`.

```toml [pyproject.toml of your plugin]
[project]
name = "pywui-plugin-greeter"
dependencies = ["pywui >= 0.10"]

[project.entry-points."pywui.plugins"]
greeter = "pywui_plugin_greeter:Greeter"
```

```python [src/pywui_plugin_greeter/__init__.py]
from pydantic import BaseModel
from pywui.plugin import Plugin


class Hello(BaseModel):
    name: str


class Greeter(Plugin):
    def __init__(self, name: str = "greeter", *, greeting: str = "Hello") -> None:
        super().__init__(name)
        self.greeting = greeting
        self.command("hello")(self.hello)

    async def hello(self, body: Hello) -> str:
        return f"{self.greeting}, {body.name}!"
```

Apps then install and enable it like a built-in plugin. Once it is on [Pywui Hub](https://pywui-hub.vercel.app), `pywui add greeter` does both:

```bash
uv add pywui-plugin-greeter
uv run pywui add greeter
```

```toml [app.toml]
[plugins.greeter]
greeting = "Salama"
```

```ts
await api.greeterHello({ name: "Ada" }); // "Salama, Ada!"
```

Name it `pywui-plugin-<name>` so that it is easy to find on PyPI, then add it to [Pywui Hub](https://pywui-hub.vercel.app/add).

API: [`pywui.plugin`](/reference/python/pywui.plugin).

