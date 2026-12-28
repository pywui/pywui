/**
 * The splash screen: over the whole app, when there is nothing useful to see yet.
 *
 * ```ts
 * import { splash } from "pywui";
 *
 * await splash.show("Opening the project");
 * await splash.step("Loading the pictures", 0.6);
 * await splash.hide();
 *
 * await splash.during("Synchronizing", () => synchronize());
 * ```
 *
 * It needs `[plugins.splash]` in `app.toml`, where `hide = "manual"` leaves the end of the
 * start to the page. Python has the same functions: `from pywui import splash`.
 * Needs `pywui` 0.14.
 *
 * @module
 */

import { pyInvoke } from "./ipc.js";

/** This page: what it asked ends with it. */
const page = Math.random().toString(36).slice(2);

/** Cover the app, until {@link hide}. Resolves once it is covered. */
export async function show(text = ""): Promise<void> {
  await pyInvoke("splash:show", text);
}

/**
 * Change what the screen says, if it is there: it is not shown by this.
 *
 * @param text - `null` keeps the one before.
 * @param progress - From 0 to 1; without it, the bar only moves.
 */
export async function step(text: string | null, progress?: number): Promise<void> {
  await pyInvoke("splash:step", [text, progress ?? null]);
}

/** Uncover the app now, whoever covered it: Python or the page. */
export async function hide(): Promise<void> {
  await pyInvoke("splash:hide");
}

/**
 * Cover the app until the end of `job`, even after an error. Several jobs can do it together,
 * in Python and in the page: the screen leaves with the last one.
 *
 * @returns What `job` returns.
 */
export async function during<T>(text: string, job: () => T | Promise<T>): Promise<T> {
  const reason = await pyInvoke<string>("splash:begin", [text, page]);
  try {
    return await job();
  } finally {
    await pyInvoke("splash:end", reason);
  }
}

/**
 * Load the page again behind the screen, which leaves once the new page is drawn: after a
 * change of language or of account, for example.
 */
export async function reload(text = ""): Promise<void> {
  await pyInvoke("splash:reload", text);
}
