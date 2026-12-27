"""`pywui.audio` on a computer: an `<audio>` that the page does not see. Not a public API."""

import asyncio
import json
import threading
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlsplit
from urllib.request import url2pathname

from pywui._page_media import Files
from pywui.mobile import MobilePluginError

_IDLE: dict[str, Any] = {
    "index": -1,
    "playing": False,
    "position": 0.0,
    "duration": None,
    "ended": False,
    "error": None,
}

# The page plays the next track by itself: Python may be busy.
_ENGINE = """
window.__pywuiAudio ??= (() => {
  const audio = new Audio();
  audio.preload = "auto";
  let tracks = [], index = -1, speed = 1, ended = false, error = null, start = 0, done = 0;
  const session = navigator.mediaSession;
  const send = () => {
    const state = {
      index, ended, error, speed, done,
      playing: index >= 0 && !audio.paused && !audio.ended && !error,
      position: start || audio.currentTime || 0,
      duration: Number.isFinite(audio.duration) ? audio.duration : null,
    };
    if (session) session.playbackState = index < 0 ? "none" : state.playing ? "playing" : "paused";
    window.__TAURI_INTERNALS__.invoke("plugin:pywui|pyfunc",
      new TextEncoder().encode(JSON.stringify(state)), { headers: { pyfunc: "audio:changed" } });
  };
  const failed = (reason) => { error = String(reason); send(); };
  const go = () => audio.play().catch((e) => {
    if (e.name !== "AbortError" && !audio.error) failed(e.message);  // else: `onerror`
  });
  const load = (wanted, position) => {
    index = wanted; ended = false; error = null; start = position;
    const track = tracks[index];
    audio.src = track.source;
    audio.defaultPlaybackRate = audio.playbackRate = speed;
    if (session && window.MediaMetadata) session.metadata = new MediaMetadata({
      title: track.title, artist: track.artist, album: track.album,
      artwork: track.artwork ? [{ src: track.artwork }] : [],
    });
    go();
  };
  const commands = {
    play: (a) => { tracks = a.tracks; load(a.index, a.position); },
    pause: () => audio.pause(),
    resume: () => { if (index >= 0) error ? load(index, audio.currentTime) : go(); },
    stop: () => {
      tracks = []; index = -1; ended = false; error = null; start = 0;
      audio.pause(); audio.removeAttribute("src"); audio.load();
      if (session) session.metadata = null;
      send();
    },
    next: () => { if (index + 1 < tracks.length) load(index + 1, 0); },
    previous: () => {
      if (index > 0 && audio.currentTime < 3) load(index - 1, 0);
      else commands.seek({ position: 0 });
    },
    seek: (a) => {
      if (index < 0) return;
      if (audio.readyState) audio.currentTime = a.position; else start = a.position;
      if (ended) { ended = false; go(); }
    },
    speed: (a) => { speed = audio.defaultPlaybackRate = audio.playbackRate = a.speed; },
  };
  audio.onloadedmetadata = () => {
    if (start) audio.currentTime = start;
    start = 0;
    send();
  };
  audio.onended = () => {
    if (index + 1 < tracks.length) return load(index + 1, 0);
    ended = true; send();
  };
  audio.onerror = () => {
    if (index < 0) return;
    const { protocol, hostname, origin } = new URL(audio.src);
    const far = protocol.startsWith("http") && hostname !== "127.0.0.1";
    failed((audio.error?.message || `cannot play it (${audio.error?.code})`) +
      (far ? ` (is ${origin} in the media-src of csp, in app.toml?)` : ""));
  };
  for (const name of ["playing", "pause", "seeked", "ratechange", "durationchange"])
    audio.addEventListener(name, () => { if (index >= 0 && !audio.ended) send(); });
  addEventListener("pagehide", () => { index = -1; error = null; send(); });
  const button = (name, action) => { try { session?.setActionHandler(name, action); } catch {} };
  button("play", commands.resume);
  button("pause", commands.pause);
  button("nexttrack", commands.next);
  button("previoustrack", commands.previous);
  button("seekto", (a) => commands.seek({ position: a.seekTime }));
  return (id, name, args) => {
    if (id > done) { done = id; commands[name](args); }  // else: asked again, too early
    send();
  };
})();
"""


class Player:
    """What the plugin of a phone does: `call` and `stream`."""

    def __init__(self) -> None:
        """Nothing is played yet."""
        self.enabled = False
        """`[plugins.audio]` is in `app.toml`."""
        self._files: Optional[Files] = None
        self._lock = threading.Lock()
        self._state = {**_IDLE, "speed": 1.0}
        self._time = 0.0
        self._asked = self._done = (
            0  # the last order, and the last one that the page has
        )
        self._readers: list[
            tuple[asyncio.AbstractEventLoop, asyncio.Queue[dict[str, Any]]]
        ] = []

    def server(self) -> Files:
        """The one of the tracks, started the first time."""
        with self._lock:
            if self._files is None:
                self._files = Files()
            return self._files

    async def call(self, name: str, args: Optional[dict[str, Any]] = None) -> Any:
        """The commands of `Audio.kt`."""
        self._check()
        if name == "state":
            return self._now()
        args = dict(args or {})
        if name == "play":
            self.server().clear()
            args["tracks"] = [self._served(t) for t in args["tracks"]]
            state = {**_IDLE, "index": args["index"], "position": args["position"]}
            self.changed({**state, "speed": self._state["speed"]})
        elif name not in {"stop", "speed"} and self._state["index"] < 0:
            return None
        await self._ask(name, args)
        if name == "speed":
            self._state["speed"] = args["speed"]
        return None

    @asynccontextmanager
    async def stream(self, _name: str) -> AsyncIterator[AsyncIterator[dict[str, Any]]]:
        """The state now, then the next ones."""
        self._check()
        reader = (asyncio.get_running_loop(), asyncio.Queue[dict[str, Any]]())
        reader[1].put_nowait(self._now())
        with self._lock:
            self._readers.append(reader)

        async def events() -> AsyncIterator[dict[str, Any]]:
            while True:
                yield await reader[1].get()

        try:
            yield events()
        finally:
            with self._lock:
                self._readers.remove(reader)

    def changed(self, state: dict[str, Any]) -> None:
        """What the page says."""
        state = dict(state)
        with self._lock:
            self._done = max(self._done, state.pop("done", 0))
            same = {**self._state, "position": 0} == {**state, "position": 0}
            moved = abs(self._position() - state["position"]) > 0.5
            self._state, self._time = state, time.monotonic()
            if same and not moved:
                return
            for loop, queue in self._readers:
                loop.call_soon_threadsafe(queue.put_nowait, self._now())

    def _position(self) -> float:
        state = self._state
        if not state["playing"]:
            return state["position"]
        position = state["position"] + (time.monotonic() - self._time) * state["speed"]
        return min(position, state["duration"] or position)

    def _now(self) -> dict[str, Any]:
        state = {k: v for k, v in self._state.items() if k != "speed"}
        return {**state, "position": self._position()}

    def _check(self) -> None:
        if not self.enabled:
            raise MobilePluginError("add [plugins.audio] to app.toml")

    def _served(self, track: dict[str, Any]) -> dict[str, Any]:
        def url(source: Optional[str]) -> Optional[str]:
            if source is None or not source.startswith("file:"):
                return source
            parts = urlsplit(source)
            host = f"//{parts.netloc}" if parts.netloc else ""  # a share of Windows
            assert self._files is not None
            return self._files.url(Path(url2pathname(host + parts.path)))

        source, artwork = url(track["source"]), url(track["artwork"])
        return {**track, "source": source, "artwork": artwork}

    async def _ask(self, name: str, args: dict[str, Any]) -> None:
        """Until the page has it: when the app starts, there is no page yet."""
        self._asked = order = self._asked + 1
        script = (
            f"{_ENGINE}\n__pywuiAudio({order}, {json.dumps(name)}, {json.dumps(args)})"
        )
        for tries in range(1200):  # 60 s: the first start on a slow computer
            if tries % 20 == 0:
                self._eval(script)
            await asyncio.sleep(0.005 if tries == 0 else 0.05)
            if self._done >= order:
                return
        raise MobilePluginError(
            "`audio` needs a window of the app, that can call Python"
        )

    @staticmethod
    def _eval(script: str) -> None:
        from pywui_core import Manager  # noqa: PLC0415

        from pywui.lib import current_app  # noqa: PLC0415

        windows = Manager.webview_windows(current_app())
        window = windows.get("main") or next(iter(windows.values()), None)
        if window is not None:
            window.eval(script)


player = Player()
