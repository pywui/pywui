# pywui

The frontend API of [pywui](https://pywui.vercel.app) apps: desktop apps
with Python and a web frontend.

```ts
import { pyInvoke, Channel, listen } from "pywui";
import { getCurrentWindow } from "pywui/window";
import { open } from "pywui/dialog";

const greeting = await pyInvoke<string>("greet", { name: "Ada" });
await listen<{ time: string }>("tick", (e) => console.log(e.payload.time));
```

| Import | Contains |
|---|---|
| `pywui` | `pyInvoke`, `pyInvokeBinary` (a `bytes` answer as a `Uint8Array`), `Channel`, `invoke`, `listen`, `once`, `emit`, `emitTo` |
| `pywui/<module>` | `core`, `event`, `app`, `window`, `webview`, `webviewWindow`, `path`, `menu`, `tray`, `image`, `dpi` |
| `pywui/screen` | on a phone: `setBars` (the color of the system bars), `setFullscreen`, `setOrientation` |
| `pywui/<plugin>` | the built-in plugins: `dialog`, `notification`, `fs`, `opener`, `clipboard-manager`, `http`, `shell`, `os`, `process`, `updater`, `autostart`, `deep-link`, `global-shortcut`, `window-state`, `positioner`, `upload`, `websocket` |

The versions of the plugin APIs match the plugins built into `pywui`.
