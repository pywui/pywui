import * as pywui from "pywui/ipc";

if ("__TAURI__" in window) {
    Object.defineProperty(window.__TAURI__, "pywui", { value: pywui });
}
