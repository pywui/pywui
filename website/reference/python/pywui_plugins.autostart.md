---
outline: [2, 3]
---

# pywui_plugins.autostart

[tauri_plugin_autostart::self](https://docs.rs/tauri-plugin-autostart/latest/tauri_plugin_autostart/index.html)

**Submodules**

- [pywui_plugins.autostart.ffi](/reference/python/pywui_plugins.autostart.ffi)

## MacosLauncher <Badge type="info" text="class" /> {#pywui_plugins-autostart-macoslauncher}

```python
class MacosLauncher
```

**Bases:** `Enum`

[tauri_plugin_autostart::MacosLauncher](https://docs.rs/tauri-plugin-autostart/latest/tauri_plugin_autostart/enum.MacosLauncher.html)

### LaunchAgent <Badge type="info" text="attribute" /> {#pywui_plugins-autostart-macoslauncher-launchagent}

```python
LaunchAgent = auto()
```

### AppleScript <Badge type="info" text="attribute" /> {#pywui_plugins-autostart-macoslauncher-applescript}

```python
AppleScript = auto()
```

## init <Badge type="info" text="function" /> {#pywui_plugins-autostart-init}

```python
def init(
    macos_launcher: MacosLauncher = MacosLauncher.LaunchAgent,
    args: Optional[Sequence[str]] = None,
) -> Plugin
```

[tauri_plugin_autostart::init](https://docs.rs/tauri-plugin-autostart/latest/tauri_plugin_autostart/fn.init.html)
