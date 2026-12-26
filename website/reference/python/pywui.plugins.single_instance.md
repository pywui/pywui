---
outline: [2, 3]
---

# pywui.plugins.single_instance

See [`pywui_plugins.single_instance`](/reference/python/pywui_plugins.single_instance).

## init <Badge type="info" text="function" /> {#pywui-plugins-single_instance-init}

```python
def init(callback: Optional[Callable[[AppHandle, list[str], str], None]], /) -> Plugin
```

[tauri_plugin_single_instance::init](https://docs.rs/tauri-plugin-single-instance/latest/tauri_plugin_single_instance/fn.init.html)

**Parameters**

| Name | Type | Description |
|---|---|---|
| `callback` | Optional[Callable[[AppHandle, list[str], str], None]] | `(app_handle, args, cwd)` |
