/**
 * Error reports: what went wrong on the computer or the phone of a user. Needs
 * `[plugins.reports]` in `app.toml`. Nothing is sent: the app decides, with the user.
 *
 * ```ts
 * import { savedReports, watchErrors } from "pywui/reports";
 *
 * watchErrors(); // once, when the page starts
 * const reports = await savedReports();
 * ```
 *
 * @module
 */

import { pyInvoke } from "./ipc.js";

/** One error; the same again adds to `count`. */
export interface Report {
  id: string;
  /** `crash`: the native code stopped the last run. */
  kind: "python" | "page" | "crash";
  error: string;
  trace: string;
  log: string[];
  count: number;
  first: string;
  last: string;
  app: string;
  app_version: string;
  pywui: string;
  python: string;
  system: string;
}

let watched = false;

/** Report the errors of the page that nothing catches, from now on. */
export function watchErrors(): void {
  if (watched) return;
  watched = true;
  const report = (reason: unknown) => {
    const error = reason instanceof Error ? reason : undefined;
    const message = error ? `${error.name}: ${error.message}` : String(reason);
    if (message.includes("ResizeObserver loop")) return; // harmless, from the browser
    const stack = error?.stack ?? "";
    // WebKit gives the stack without the message
    const body = { message, stack: stack.includes(message) ? stack : `${stack}\n${message}`.trim() };
    // caught: a report that fails must not be reported
    pyInvoke("reports:page", body).catch(() => {});
  };
  addEventListener("error", (e) => (e.error ?? e.message) && report(e.error ?? e.message));
  addEventListener("unhandledrejection", (e) => report(e.reason));
}

/** The reports kept on this device, the last one first. */
export function savedReports(): Promise<Report[]> {
  return pyInvoke("reports:list");
}

/** Remove them, once they are sent for example. */
export function clearReports(): Promise<void> {
  return pyInvoke("reports:clear");
}
