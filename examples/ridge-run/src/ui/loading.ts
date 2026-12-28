// The screen that hides everything until it is ready. For the first road, it is the one of the
// system (`[plugins.splash]` in app.toml); then, and for an error, the one of index.html.
import { splash } from "pywui";
import { byId } from "./dom";

export const loading = {
  /** `share`: 0 to 1 of the whole. */
  show(text: string, share: number) {
    byId("loading").classList.remove("done");
    byId("loading-text").textContent = text;
    byId("loading-road").style.setProperty("--done", String(share));
    void splash.step(text, share);
  },

  /** Wait for it to be on the screen: what follows may keep the page busy. */
  async painted() {
    const frame = new Promise((ok) => requestAnimationFrame(() => setTimeout(ok)));
    await Promise.race([frame, new Promise((ok) => setTimeout(ok, 100))]); // hidden: no frames
  },

  hide() {
    byId("loading-road").style.setProperty("--done", "1");
    byId("loading").classList.add("done");
    void splash.hide();
  },

  fail(reason: string) {
    byId("loading").classList.add("failed");
    byId("loading-text").textContent = reason;
    void splash.hide();
  },
};
