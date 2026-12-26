---
outline: [2, 3]
---

# pywui.plugins.autostart

See [`pywui_plugins.autostart`](/reference/python/pywui_plugins.autostart).

## MacosLauncher <Badge type="info" text="class" /> {#pywui-plugins-autostart-macoslauncher}

```python
class MacosLauncher
```

**Bases:** `Enum`

[tauri_plugin_autostart::MacosLauncher](https://docs.rs/tauri-plugin-autostart/latest/tauri_plugin_autostart/enum.MacosLauncher.html)

### LaunchAgent <Badge type="info" text="attribute" /> {#pywui-plugins-autostart-macoslauncher-launchagent}

```python
LaunchAgent = auto()
```

### AppleScript <Badge type="info" text="attribute" /> {#pywui-plugins-autostart-macoslauncher-applescript}

```python
AppleScript = auto()
```

## init <Badge type="info" text="function" /> {#pywui-plugins-autostart-init}

```python
def init(
    macos_launcher: MacosLauncher = MacosLauncher.LaunchAgent,
    args: Optional[Sequence[str]] = None,
) -> Plugin
```

[tauri_plugin_autostart::init](https://docs.rs/tauri-plugin-autostart/latest/tauri_plugin_autostart/fn.init.html)
