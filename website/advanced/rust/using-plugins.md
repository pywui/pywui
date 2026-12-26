# Using Plugins

::: tip Python only?
With `pywui`, the plugins below are **built in**: enable one with a `[plugins.<name>]` table in `app.toml` (or `pywui add <name>`), nothing to compile.
See [Built-in Plugins](../../guide/plugins.md).
:::

In the Rust path, plugins are Rust crates (the `tauri-plugin-*` crates of the `tauri` ecosystem) that you add to `src-tauri/Cargo.toml` and register on the app builder. You can use them by:

1. Calling their JavaScript APIs (the `@tauri-apps/plugin-*` npm packages) directly from the frontend.
2. Writing your own Rust functions using pyo3 and exposing them to Python: <https://github.com/pytauri/pytauri/discussions/45#discussioncomment-11870767>

    **We encourage you to distribute plugins written in this way to benefit the entire community 💪.**

In addition, the `pywui` crate ships Python bindings (the `pywui.plugins` module) for the plugins listed below, behind cargo features. Below, we use [tauri-plugin-notification] as an example.

[tauri-plugin-notification]: https://github.com/tauri-apps/tauri-plugin-notification

## Plugins with Python bindings

| Plugin (cargo feature of `pywui`) | JS Docs | Rust Docs | Python Docs |
|:------:|:-------:|:---------:|:-----------:|
| `plugin-autostart` | [JS docs][autostart-js-docs] | [Rust docs][autostart-rs-docs] | [Python docs](/reference/python/pywui.plugins.autostart) |
| `plugin-clipboard-manager` | [JS docs][clipboard-js-docs] | [Rust docs][clipboard-rs-docs] | [Python docs](/reference/python/pywui.plugins.clipboard_manager) |
| `plugin-deep-link` | [JS docs][deep-link-js-docs] | [Rust docs][deep-link-rs-docs] | [Python docs](/reference/python/pywui.plugins.deep_link) |
| `plugin-dialog` | [JS docs][dialog-js-docs] | [Rust docs][dialog-rs-docs] | [Python docs](/reference/python/pywui.plugins.dialog) |
| `plugin-fs` | [JS docs][fs-js-docs] | [Rust docs][fs-rs-docs] | [Python docs](/reference/python/pywui.plugins.fs) |
| `plugin-global-shortcut` | [JS docs][global-shortcut-js-docs] | [Rust docs][global-shortcut-rs-docs] | [Python docs](/reference/python/pywui.plugins.global_shortcut) |
| `plugin-http` | [JS docs][http-js-docs] | [Rust docs][http-rs-docs] | [Python docs](/reference/python/pywui.plugins.http) |
| `plugin-notification` | [JS docs][notification-js-docs] | [Rust docs][notification-rs-docs] | [Python docs](/reference/python/pywui.plugins.notification) |
| `plugin-opener` | [JS docs][opener-js-docs] | [Rust docs][opener-rs-docs] | [Python docs](/reference/python/pywui.plugins.opener) |
| `plugin-os` | [JS docs][os-js-docs] | [Rust docs][os-rs-docs] | [Python docs](/reference/python/pywui.plugins.os) |
| `plugin-persisted-scope` | - | [Rust docs][persisted-scope-rs-docs] | [Python docs](/reference/python/pywui.plugins.persisted_scope) |
| `plugin-positioner` | [JS docs][positioner-js-docs] | [Rust docs][positioner-rs-docs] | [Python docs](/reference/python/pywui.plugins.positioner) |
| `plugin-process` | [JS docs][process-js-docs] | [Rust docs][process-rs-docs] | [Python docs](/reference/python/pywui.plugins.process) |
| `plugin-shell` | [JS docs][shell-js-docs] | [Rust docs][shell-rs-docs] | [Python docs](/reference/python/pywui.plugins.shell) |
| `plugin-single-instance` | - | [Rust docs][single-instance-rs-docs] | [Python docs](/reference/python/pywui.plugins.single_instance) |
| `plugin-updater` | [JS docs][updater-js-docs] | [Rust docs][updater-rs-docs] | [Python docs](/reference/python/pywui.plugins.updater) |
| `plugin-upload` | [JS docs][upload-js-docs] | [Rust docs][upload-rs-docs] | [Python docs](/reference/python/pywui.plugins.upload) |
| `plugin-websocket` | [JS docs][websocket-js-docs] | [Rust docs][websocket-rs-docs] | [Python docs](/reference/python/pywui.plugins.websocket) |
| `plugin-window-state` | [JS docs][window-state-js-docs] | [Rust docs][window-state-rs-docs] | [Python docs](/reference/python/pywui.plugins.window_state) |

[autostart-js-docs]: https://tauri.app/reference/javascript/autostart/
[autostart-rs-docs]: https://docs.rs/tauri-plugin-autostart/

[clipboard-js-docs]: https://tauri.app/reference/javascript/clipboard-manager/
[clipboard-rs-docs]: https://docs.rs/tauri-plugin-clipboard-manager/

[deep-link-js-docs]: https://tauri.app/reference/javascript/deep-link/
[deep-link-rs-docs]: https://docs.rs/tauri-plugin-deep-link/

[dialog-js-docs]: https://tauri.app/reference/javascript/dialog/
[dialog-rs-docs]: https://docs.rs/tauri-plugin-dialog/

[fs-js-docs]: https://tauri.app/reference/javascript/fs/
[fs-rs-docs]: https://docs.rs/tauri-plugin-fs/

[global-shortcut-js-docs]: https://tauri.app/reference/javascript/global-shortcut/
[global-shortcut-rs-docs]: https://docs.rs/tauri-plugin-global-shortcut/

[http-js-docs]: https://tauri.app/reference/javascript/http/
[http-rs-docs]: https://docs.rs/tauri-plugin-http/

[notification-js-docs]: https://tauri.app/reference/javascript/notification/
[notification-rs-docs]: https://docs.rs/tauri-plugin-notification/

[opener-js-docs]: https://tauri.app/reference/javascript/opener/
[opener-rs-docs]: https://docs.rs/tauri-plugin-opener/

[os-js-docs]: https://tauri.app/reference/javascript/os/
[os-rs-docs]: https://docs.rs/tauri-plugin-os/

[persisted-scope-rs-docs]: https://docs.rs/tauri-plugin-persisted-scope/

[positioner-js-docs]: https://tauri.app/reference/javascript/positioner/
[positioner-rs-docs]: https://docs.rs/tauri-plugin-positioner/

[process-js-docs]: https://tauri.app/reference/javascript/process/
[process-rs-docs]: https://docs.rs/tauri-plugin-process/

[shell-js-docs]: https://tauri.app/reference/javascript/shell/
[shell-rs-docs]: https://docs.rs/tauri-plugin-shell/

[single-instance-rs-docs]: https://docs.rs/tauri-plugin-single-instance/

[updater-js-docs]: https://tauri.app/reference/javascript/updater/
[updater-rs-docs]: https://docs.rs/tauri-plugin-updater/

[upload-js-docs]: https://tauri.app/reference/javascript/upload/
[upload-rs-docs]: https://docs.rs/tauri-plugin-upload/

[websocket-js-docs]: https://tauri.app/reference/javascript/websocket/
[websocket-rs-docs]: https://docs.rs/tauri-plugin-websocket/

[window-state-js-docs]: https://tauri.app/reference/javascript/window-state/
[window-state-rs-docs]: https://docs.rs/tauri-plugin-window-state/

## Using the plugin

### Install the plugin

The `pywui.plugins` modules are only Python bindings, which means you need to [install the underlying Rust plugin as usual](https://github.com/tauri-apps/tauri-plugin-notification/blob/665d8f08bcf2e8af3c0f95af12ca1f06d71a0d6d/README.md#install):

```bash
pnpm tauri add notification
```

The above command will perform the following steps (which you can also do manually):

- Add `tauri-plugin-notification` as a Rust dependency in `Cargo.toml`.
- Add `@tauri-apps/plugin-notification` as a frontend dependency in `package.json`

    ??? tip "This step is optional"
        If you only use the global API (`window.__TAURI__.notification`) on the frontend, you can skip this step.

- Register the plugin on the app builder

    ```rust [src-tauri/src/lib.rs]
    // i.e., `builder_factory` function of python binding
    |_args, _kwargs| {
        let builder = tauri::Builder::default()
            .plugin(tauri_plugin_notification::init());  // 👈
        Ok(builder)
    },
    ```

    ???+ tip "Registering plugins from Python"
        Since pywui `v0.8`, you can also register plugins directly from your Python code:

        ```python [src-tauri/python/tauri_app/__init__.py]
        from pywui import (
            builder_factory,
            context_factory,
        )
        from pywui.plugins import notification

        app = builder_factory().build(
            context=context_factory(),
            invoke_handler=None,
            plugins=[notification.init()],  # 👈
        )
        ```

        This depends on your preference. With [pywui][] there is no Rust code: the plugins enabled in `app.toml` are registered with `plugins=pywui.lib.plugins(APP_DIR)` (see [Built-in Plugins](../../guide/plugins.md)), and the ones that need code (such as `single-instance`, which takes a callback) are registered this way.

- Add the [permissions](https://tauri.app/security/capabilities/) to your capabilities file

    ```json [src-tauri/capabilities/default.json]
    {
        // ...
        "permissions": [
            // ...
            "notification:default"
        ],
    }
    ```

### Expose the pyo3 bindings to Python

Enable the matching feature of the `pywui` crate:

```diff [src-tauri/Cargo.toml]
[dependencies]
# ...
-pywui = { package = "pywui", version = "0.9" }
+pywui = { package = "pywui", version = "0.9", features = ["plugin-notification"] }
```

### Use the plugin API from Python

The Python API maps very well to the original Rust API of the plugin. You can refer to the [JS docs][notification-js-docs], [Rust docs][notification-rs-docs] and [Python docs](/reference/python/pywui.plugins.notification) to understand how to use it:

::: tip
`pywui.plugins` is distributed as part of the [`pywui`](https://pypi.org/project/pywui/) package on PyPI.
Therefore, running `pip install pywui` will also install it.
:::

```python [src-tauri/python/tauri_app/__init__.py]
import sys

from pydantic import BaseModel
from pywui import AppHandle, Commands
from pywui.plugins.notification import NotificationExt

commands: Commands = Commands()


class Person(BaseModel):
    name: str


class Greeting(BaseModel):
    message: str


@commands.command()
async def greet(body: Person, app_handle: AppHandle) -> Greeting:
    notification_builder = NotificationExt.builder(app_handle)
    notification_builder.show(title="Greeting", body=f"Hello, {body.name}!")

    return Greeting(
        message=f"Hello, {body.name}! You've been greeted from Python {sys.version}!"
    )
```

