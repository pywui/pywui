---
outline: [2, 3]
---

# pywui.plugin

See [`pywui_utils.plugin`](/reference/python/pywui_utils.plugin).

## Plugin <Badge type="info" text="class" /> {#pywui-plugin-plugin}

```python
Plugin(name: str)
```

A reusable group of commands, invoked from JS as `pyInvoke("<name>:<command>")`.

### name <Badge type="info" text="attribute" /> {#pywui-plugin-plugin-name}

```python
name: str = name
```

The command prefix.

### commands <Badge type="info" text="attribute" /> {#pywui-plugin-plugin-commands}

```python
commands: Commands = Commands(experimental_gen_ts=True)
```

The plugin's commands, named `<name>:<command>`.

### command <Badge type="info" text="method" /> {#pywui-plugin-plugin-command}

```python
def command(command: Optional[str] = None, /) -> Callable[[_F], _F]
```

Register a command as `<name>:<command or function name>`.

### install <Badge type="info" text="method" /> {#pywui-plugin-plugin-install}

```python
def install(commands: Commands, /) -> None
```

Add the plugin's commands to the app's `commands`.
