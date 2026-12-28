/**
 * The frontend API of pywui apps: call Python, listen to its events.
 *
 * ```ts
 * import { pyInvoke, Channel, listen } from "pywui";
 * import { getCurrentWindow } from "pywui/window";
 * import { open } from "pywui/dialog";
 * ```
 *
 * @module
 */

export { pyInvoke, pyInvokeBinary } from "./ipc.js";
export * as splash from "./splash.js";
export { getPlatform, isDesktop, isMobile, type Platform } from "./platform.js";
export {
  Channel,
  invoke,
  convertFileSrc,
  isTauri as isApp,
  type InvokeArgs,
  type InvokeOptions,
} from "@tauri-apps/api/core";
export {
  listen,
  once,
  emit,
  emitTo,
  type Event,
  type EventCallback,
  type UnlistenFn,
} from "@tauri-apps/api/event";
