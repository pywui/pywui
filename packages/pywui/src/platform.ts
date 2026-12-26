/** What {@link getPlatform} returns. */
export type Platform = "android" | "ios" | "macos" | "windows" | "linux";

/**
 * The system the app runs on. No plugin, no permission, and the answer is immediate.
 *
 * ```ts
 * import { getPlatform, isMobile } from "pywui";
 *
 * if (getPlatform() === "ios") document.body.classList.add("ios");
 * ```
 */
export function getPlatform(): Platform {
  const agent = navigator.userAgent;
  if (/Android/.test(agent)) return "android";
  // an iPad says that it is a Mac, with a touch screen
  if (/iPhone|iPad|iPod/.test(agent)) return "ios";
  if (/Mac/.test(agent)) return navigator.maxTouchPoints > 1 ? "ios" : "macos";
  return /Windows/.test(agent) ? "windows" : "linux";
}

/** Whether the app runs on a phone or a tablet, whatever the size of its window. */
export function isMobile(): boolean {
  return ["android", "ios"].includes(getPlatform());
}

/** Whether the app runs on a computer. */
export function isDesktop(): boolean {
  return !isMobile();
}
