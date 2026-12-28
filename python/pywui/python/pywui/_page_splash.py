"""`pywui.splash` on a computer: over the page, from before its first byte. Not a public API.

It is a script that the window runs first in each page: the screen is there again as soon as
the page is reloaded. It is drawn without a style sheet, that the CSP of the app may refuse.
"""

import base64
import json
from pathlib import Path
from typing import Any, Optional

# `seen`, the same rule in `Splash.kt` and `Splash.swift`: loaded, and something to see.
# A page that stays empty for 3 s is shown as it is.
_ENGINE = """
(() => {
  if (window.top !== window) return;
  const look = LOOK, first = STATE, KEY = "__pywuiSplash";
  const kept = () => { try { return JSON.parse(sessionStorage.getItem(KEY)); } catch { return null; } };
  const keep = (state) => { try { sessionStorage.setItem(KEY, JSON.stringify(state)); } catch {} };
  const call = (name) => window.__TAURI_INTERNALS__?.invoke("plugin:pywui|pyfunc",
    new TextEncoder().encode("null"), { headers: { pyfunc: name } })
    .then((now) => now && draw(now)).catch(() => {});
  const dark = matchMedia("(prefers-color-scheme: dark)");
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let state = { visible: false, version: -1 }, host = null, parts = null;

  const make = (tag, style, parent) => {
    const element = document.createElement(tag);
    Object.assign(element.style, style);
    parent?.append(element);
    return element;
  };

  const picture = async (canvas) => {
    const data = (dark.matches && look.image_dark) || look.image;
    if (!data) return canvas.remove();
    const bytes = Uint8Array.from(atob(data), (c) => c.charCodeAt(0));
    const size = Math.round(112 * Math.max(1, devicePixelRatio));
    const image = await createImageBitmap(new Blob([bytes], { type: "image/png" }));
    const scale = Math.min(size / image.width, size / image.height);
    canvas.width = canvas.height = size;
    const [w, h] = [image.width * scale, image.height * scale];
    const context = canvas.getContext("2d");
    context.imageSmoothingQuality = "high";
    context.drawImage(image, (size - w) / 2, (size - h) / 2, w, h);
  };

  const cover = () => {
    host = make("div", { all: "initial", position: "fixed", inset: "0", zIndex: "2147483647",
      cursor: "default" });
    const background = (dark.matches && look.background_dark) || look.background;
    const [r, g, b] = [1, 3, 5].map((i) => parseInt(background.slice(i, i + 2), 16));
    const ink = 0.299 * r + 0.587 * g + 0.114 * b < 128 ? "#ffffff" : "#17191c";
    const page = make("div", { position: "absolute", inset: "0", background, color: ink,
      userSelect: "none", webkitUserSelect: "none" });
    page.setAttribute("role", "status");
    const canvas = make("canvas", { position: "absolute", left: "calc(50% - 56px)",
      top: "calc(50% - 56px)", width: "112px", height: "112px" }, page);
    const below = make("div", { position: "absolute", left: "0", right: "0", top: "calc(50% + 88px)",
      display: "flex", flexDirection: "column", alignItems: "center", gap: "18px" }, page);
    const text = make("div", { font: "15px/1.4 system-ui, sans-serif", minHeight: "21px",
      maxWidth: "80%", textAlign: "center" }, below);
    const track = make("div", { position: "relative", width: "168px", height: "3px",
      borderRadius: "2px", overflow: "hidden", background: ink + "26" }, below);
    const bar = make("div", { position: "absolute", inset: "0", borderRadius: "2px",
      background: look.color || ink, transformOrigin: "left" }, track);
    host.attachShadow({ mode: "closed" }).append(page);
    parts = { page, text, track, bar, moves: null };
    picture(canvas).catch(() => canvas.remove());
    put();
  };

  // the page may not have its first element yet, and may replace all of them
  const put = () => {
    const root = document.documentElement;
    if (host && root && host.parentNode !== root) root.append(host);
  };
  new MutationObserver(put).observe(document, { childList: true, subtree: false });

  const draw = (next) => {
    if (next.version < state.version) return;  // said before what is already drawn
    state = next;
    keep(state);
    if (!state.visible) {
      if (!host) return;
      const old = host;
      host = parts = null;
      old.style.pointerEvents = "none";
      old.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 160, fill: "forwards" });
      setTimeout(() => old.remove(), 180);  // a hidden window does not end its animations
      return;
    }
    if (!host) cover();
    const { text, track, bar } = parts;
    text.textContent = state.text;
    const known = state.progress !== null;
    track.style.visibility = known || state.text ? "visible" : "hidden";
    if (known) {
      parts.moves?.cancel();
      parts.moves = null;
      bar.style.transition = "transform 0.2s";
      bar.style.transform = `scaleX(${state.progress})`;
    } else if (!parts.moves) {
      bar.style.transform = still ? "scaleX(1)" : "";
      if (!still) parts.moves = bar.animate(
        [{ transform: "translateX(-40%) scaleX(0.4)" }, { transform: "translateX(100%) scaleX(0.4)" }],
        { duration: 1200, iterations: Infinity, easing: "ease-in-out" });
      else bar.style.opacity = "0.5";
    }
  };
  window.__pywuiSplash = draw;

  const seen = () => {
    const { body } = document;
    if (!body) return false;
    if (body.innerText.trim()) return true;
    return [...body.querySelectorAll("img, svg, canvas, video, input, button, iframe")]
      .some((e) => e.getBoundingClientRect().height > 0);
  };
  let loaded = 0;
  const watch = () => {
    if (document.readyState === "complete") {
      loaded ||= Date.now();
      // after the frame in which the page is drawn
      if (seen() || Date.now() - loaded > 3000) return setTimeout(() => call("splash:ready"), 32);
    }
    setTimeout(watch, 30);
  };

  // what was there before a reload; the state of the start, in the first page
  draw(kept() ?? first);
  call("splash:state");  // what changed while there was no page
  if (state.visible) watch();
})();
"""


def script(look: dict[str, Any], state: dict[str, Any]) -> str:
    """What each page of the window runs first."""

    def image(path: Optional[str]) -> Optional[str]:
        return base64.b64encode(Path(path).read_bytes()).decode() if path else None

    page = {
        **{k: look[k] for k in ("background", "background_dark", "color")},
        "image": image(look["image"]),
        "image_dark": image(look["image_dark"])
        if look["image_dark"] != look["image"]
        else None,
    }
    return _ENGINE.replace("LOOK", json.dumps(page), 1).replace(
        "STATE", json.dumps(state), 1
    )
