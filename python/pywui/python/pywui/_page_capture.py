"""`camera`, `microphone` and `scanner` on a computer: by the page. Not a public API."""

import asyncio
import json
import os
import sys
from collections.abc import Collection
from importlib.util import find_spec
from typing import Any, Optional

from anyio import to_thread

from pywui.mobile import MobilePluginError

_ENGINE = r"""
window.__pywuiCapture ??= (() => {
  // a JSON text, its length first, then the bytes of a file
  const post = (head, data) => {
    const text = new TextEncoder().encode(JSON.stringify(head));
    const body = new Uint8Array(4 + text.length + (data?.length ?? 0));
    new DataView(body.buffer).setUint32(0, text.length);
    body.set(text, 4);
    if (data) body.set(data, 4 + text.length);
    return window.__TAURI_INTERNALS__.invoke("plugin:pywui|pyfunc", body,
      { headers: { pyfunc: "capture:page" } });
  };
  const bytes = async (blob) => new Uint8Array(await blob.arrayBuffer());
  const media = (wanted) => {
    if (!navigator.mediaDevices) throw new DOMException("not in this page", "NotSupportedError");
    return navigator.mediaDevices.getUserMedia(wanted);
  };
  const release = (stream) => stream?.getTracks().forEach((track) => track.stop());
  const recorder = (stream, kind) => {
    if (!MediaRecorder.isTypeSupported(kind)) throw new DOMException(kind, "EncodingError");
    const record = new MediaRecorder(stream, { mimeType: kind });
    const parts = [];
    record.ondataavailable = (e) => parts.push(e.data);
    const done = new Promise((ok, no) => {
      const failed = (why) => no(new DOMException(`${kind} (${why})`, "EncodingError"));
      record.onstop = () => {
        const file = new Blob(parts, { type: kind });
        file.size ? ok(file) : failed("nothing was written");
      };
      record.onerror = (e) => failed(e.error?.message || e.error?.name || "unknown");
    });
    done.catch(() => {});  // heard when it is stopped
    record.start();
    return () => { if (record.state !== "inactive") record.stop(); return done; };
  };

  // --- the camera over the page ---
  let shut;
  async function camera({ hint, close, press, sound, quality }, use) {
    shut?.();
    const stream = await media({
      video: { facingMode: "environment", width: { ideal: quality } }, audio: !!sound });
    const host = document.createElement("div");
    const root = (host.id = "pywui-camera", host).attachShadow({ mode: "open" });
    const add = (parent, tag, css, text) => {
      const node = document.createElement(tag);
      node.style.cssText = css;
      if (text) node.textContent = text;
      parent.append(node);
      return node;
    };
    const box = add(root, "section", "position:fixed;inset:0;z-index:2147483647;background:#000;" +
      "color:#fff;font:16px/1.4 system-ui,sans-serif;user-select:none;-webkit-user-select:none");
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-label", hint || press || "Camera");
    // the camera above a screen shows its user: as a mirror
    const mirror = stream.getVideoTracks()[0].getSettings().facingMode !== "environment";
    const video = add(box, "video", "width:100%;height:100%;object-fit:contain;" +
      (mirror ? "transform:scaleX(-1)" : ""));
    video.muted = true;
    video.playsInline = true;
    video.srcObject = stream;
    const over = add(box, "div", "position:absolute;inset:0;z-index:1;display:flex;" +
      "flex-direction:column;align-items:center;justify-content:space-between;padding:16px;" +
      "box-sizing:border-box;background:linear-gradient(#0008,transparent 20%,transparent 75%,#0008)");
    const cross = add(over, "button", "align-self:flex-start;width:44px;height:44px;border:0;" +
      "border-radius:50%;background:#0006;color:#fff;font:20px system-ui", "✕");
    cross.setAttribute("aria-label", close);
    const low = add(over, "div", "display:flex;flex-direction:column;align-items:center;gap:16px;" +
      "text-align:center;text-shadow:0 1px 3px #000", hint);
    let round;
    if (press) {
      round = add(low, "button", "width:68px;height:68px;border:4px solid #fff;border-radius:50%;" +
        "background:" + (sound ? "#e5342b" : "#fff") + ";background-clip:content-box;padding:4px");
      round.setAttribute("aria-label", press);
    }
    let end;
    const over_ = new Promise((ok, no) => (end = { ok, no }));
    const keys = (e) => {
      e.stopPropagation();
      if (e.key === "Escape") { e.preventDefault(); end.ok(null); }
    };
    cross.onclick = () => end.ok(null);
    shut = () => end.ok(null);
    addEventListener("keydown", keys, true);
    const before = document.activeElement;
    document.documentElement.append(host);
    (round ?? cross).focus();
    try {
      stream.getVideoTracks()[0].onended = () =>
        end.no(new DOMException("the camera was unplugged", "NotReadableError"));
      await video.play();
      use({ video, stream, round, end });
      return await over_;
    } finally {
      shut = undefined;
      removeEventListener("keydown", keys, true);
      video.pause();
      video.srcObject = null;  // first: else an old WebKitGTK may hang, and the page with it
      release(stream);
      host.remove();
      before?.focus?.();
    }
  }
  const draw = (video, width) => {
    const canvas = document.createElement("canvas");
    const scale = Math.min(1, width / video.videoWidth);
    canvas.width = Math.round(video.videoWidth * scale);
    canvas.height = Math.round(video.videoHeight * scale);
    const context = canvas.getContext("2d", { willReadFrequently: true });
    context.drawImage(video, 0, 0, canvas.width, canvas.height);
    return [canvas, context];
  };

  // --- the microphone ---
  let sound;

  const commands = {
    picture: (args) => camera(args, ({ video, round, end }) => {
      round.onclick = () => draw(video, Infinity)[0].toBlob(
        (blob) => bytes(blob).then((data) => end.ok({ value: true, data }), end.no),
        "image/jpeg", 0.92);
    }),
    video: (args) => camera(args, ({ stream, round, end }) => {
      let stop;
      round.onclick = () => {
        try {
          if (stop) return void stop().then(bytes)
            .then((data) => end.ok({ value: true, data })).catch(end.no);
          stop = recorder(stream, "video/mp4");
          round.style.borderRadius = "16px";
          round.setAttribute("aria-label", args.pressed);
        } catch (e) { end.no(e); }
      };
    }),
    scan: (args, id) => camera(args, async ({ video, end }) => {
      try {
        while (video.isConnected) {
          const [canvas, context] = draw(video, 1280);
          const { width, height } = canvas;
          const pixels = context.getImageData(0, 0, width, height).data;
          const gray = new Uint8Array(width * height);
          for (let i = 0, p = 0; i < gray.length; i++, p += 4)
            gray[i] = (pixels[p] * 77 + pixels[p + 1] * 150 + pixels[p + 2] * 29) >> 8;
          const code = await post({ id, size: [width, height] }, gray);
          if (code) return end.ok({ value: code });
          await new Promise((ok) => setTimeout(ok, 60));
        }
      } catch (e) { end.no(e); }
    }),
    record: async () => {
      const stream = await media({ audio: true });
      try {
        const stop = recorder(stream, "audio/mp4;codecs=mp4a.40.2");
        const context = new AudioContext();
        const meter = context.createAnalyser();
        context.createMediaStreamSource(stream).connect(meter);
        sound = { stream, stop, context, meter, began: performance.now() };
      } catch (e) { release(stream); throw e; }
    },
    level: () => {
      if (!sound) return { value: 0 };
      const wave = new Float32Array(sound.meter.fftSize);
      sound.meter.getFloatTimeDomainData(wave);
      return { value: Math.min(1, wave.reduce((top, v) => Math.max(top, Math.abs(v)), 0)) };
    },
    stop: async () => {
      if (!sound) return { value: 0 };
      const { stream, stop, context, began } = sound;
      sound = undefined;
      const value = (performance.now() - began) / 1000;
      const data = await bytes(await stop());
      release(stream);
      void context.close();
      return { value, data };
    },
  };
  addEventListener("pagehide", () => { shut?.(); release(sound?.stream); post({ gone: true }); });
  const seen = new Set();
  return Object.assign((id, name, args) => {
    if (seen.has(id)) return;  // asked again, too early
    seen.add(id);
    void post({ id, got: true });
    Promise.resolve().then(() => commands[name](args, id)).then(
      (end) => post({ id, value: end?.value ?? null }, end?.data),
      (e) => post({ id, error: e.name, message: String(e.message ?? e) }));
  }, { shut: () => shut?.() });
})();
"""

_FORMATS = {
    "qr": "QRCode",
    "aztec": "Aztec",
    "datamatrix": "DataMatrix",
    "pdf417": "PDF417",
    "ean13": "EAN13",
    "ean8": "EAN8",
    "upce": "UPCE",
    "code39": "Code39",
    "code93": "Code93",
    "code128": "Code128",
    "itf": "ITF",
}


class _Ask:
    def __init__(self, kinds: Collection[str]) -> None:
        self.kinds = kinds  # of codes, for `scan`
        self.got = False
        self.end: asyncio.Future[tuple[Any, bytes]] = (
            asyncio.get_running_loop().create_future()
        )


class Page:
    """Asks the page of the app."""

    def __init__(self) -> None:
        """Nothing is allowed yet."""
        self.enabled: set[str] = set()
        """`camera`, `microphone`, `scanner`: the tables of `app.toml`."""
        self._last = 0
        self._asks: dict[int, _Ask] = {}

    def enable(self, tables: Collection[str]) -> None:
        """Before the windows are made, on the main thread."""
        self.enabled = {"camera", "microphone", "scanner"} & set(tables)
        if sys.platform == "darwin" and self.enabled:
            from pywui import _webkit_mac  # noqa: PLC0415

            _webkit_mac.explain(self._devices())

    def open(self) -> None:
        """Once they are made, on the main thread."""
        if not self.enabled:
            return
        if sys.platform.startswith("linux"):
            from pywui import _webkit_gtk  # noqa: PLC0415

            _webkit_gtk.allow(self._devices())
        elif sys.platform == "darwin" and os.environ.get("PYWUI_FAKE_CAPTURE") == "1":
            from pywui import _webkit_mac  # noqa: PLC0415

            _webkit_mac.fake()

    def _devices(self) -> set[str]:
        devices: set[str] = set()
        if self.enabled & {"camera", "scanner"}:
            devices.add("camera")
        if self.enabled & {"camera", "microphone"}:  # the sound of the videos
            devices.add("microphone")
        return devices

    async def ask(
        self, table: str, name: str, args: Any = None, kinds: Collection[str] = ()
    ) -> tuple[Any, bytes]:
        """What the page answers to `name`, and the file that it gives."""
        if table not in self.enabled:
            raise MobilePluginError(f"add [plugins.{table}] to app.toml")
        self._last = order = self._last + 1
        ask = self._asks[order] = _Ask(kinds)
        what = "microphone" if table == "microphone" else "camera"
        script = f"{_ENGINE}\n__pywuiCapture({order}, {json.dumps(name)}, {json.dumps(args or {})})"
        try:
            for tries in range(1200):  # 60 s: an app that starts has no page yet
                if tries % 20 == 0:
                    self._eval(script)
                await asyncio.wait([ask.end], timeout=0.05)
                if ask.got or ask.end.done():
                    return await ask.end
            raise MobilePluginError(f"`{table}` needs a window, that can call Python")
        except asyncio.CancelledError:
            self._eval("window.__pywuiCapture?.shut()")
            raise
        except _PageError as e:
            raise e.explain(what) from None
        finally:
            del self._asks[order]

    async def heard(self, body: bytes) -> Any:
        """What the page says."""
        size = int.from_bytes(body[:4], "big")
        head, data = json.loads(body[4 : 4 + size]), body[4 + size :]
        if head.get("gone"):
            for ask in self._asks.values():
                _fail(ask, _PageError("gone", ""))
            return None
        ask = self._asks.get(head["id"])
        if ask is None:
            return None
        if head.get("got"):
            ask.got = True
        elif "size" in head:
            return await to_thread.run_sync(_decode, data, head["size"], ask.kinds)
        elif "error" in head:
            _fail(ask, _PageError(head["error"], head["message"]))
        elif not ask.end.done():
            ask.end.set_result((head["value"], bytes(data)))
        return None

    @staticmethod
    def _eval(script: str) -> None:
        from pywui_core import Manager  # noqa: PLC0415

        from pywui.lib import current_app  # noqa: PLC0415

        windows = Manager.webview_windows(current_app())
        window = windows.get("main") or next(iter(windows.values()), None)
        if window is not None:
            window.eval(script)


def _fail(ask: _Ask, error: Exception) -> None:
    ask.got = True
    if not ask.end.done():
        ask.end.set_exception(error)


class _PageError(Exception):
    """A `DOMException`: its name, its message."""

    def explain(self, what: str) -> Exception:
        """The one for the code of the app."""
        name, message = self.args
        if name in {"NotAllowedError", "SecurityError"}:
            return PermissionError(f"the {what} is not allowed")
        reason = {
            "NotFoundError": f"this computer has no {what}",
            "OverconstrainedError": f"this computer has no {what}",
            "NotReadableError": f"the {what} is used by another app",
            "EncodingError": f"this system cannot write {message}"
            + (": install gstreamer1.0-libav" * sys.platform.startswith("linux")),
            "gone": "the page was closed",
        }.get(name, f"{name}: {message}")
        return MobilePluginError(reason)


def check_reader() -> None:
    """What reads the codes is not in every app."""
    if find_spec("zxingcpp") is None:
        raise MobilePluginError(
            '`scanner` on a computer needs `zxing-cpp`: uv add "pywui[scanner]"'
        )


def check_recorder() -> None:
    """Whether this system records videos."""
    if not sys.platform.startswith("linux"):
        return
    from pywui import _webkit_gtk  # noqa: PLC0415

    if not _webkit_gtk.records_videos():
        raise MobilePluginError(
            "this system cannot record a video: it needs GStreamer 1.22, with "
            "gstreamer1.0-plugins-bad and gstreamer1.0-libav"
        )


def _decode(
    gray: bytes, size: tuple[int, int], kinds: Collection[str]
) -> Optional[dict[str, str]]:
    """The first code of a picture, one byte for each point."""
    import zxingcpp  # noqa: PLC0415  # pyright: ignore

    width, height = size
    names = {getattr(zxingcpp.BarcodeFormat, _FORMATS[kind]): kind for kind in kinds}
    if "ean13" in kinds:
        names[zxingcpp.BarcodeFormat.UPCA] = "upca"
    image = memoryview(gray).cast("B", (height, width))
    for code in zxingcpp.read_barcodes(image, formats=list(names)):
        kind = names.get(code.format)
        if kind == "upca":  # as on the phones
            return {"text": code.text.zfill(13), "kind": "ean13"}
        if kind == "upce":  # `text` is the long number that it stands for
            return {"text": code.extra["UPCE"], "kind": kind}
        if kind is not None:
            return {"text": code.text, "kind": kind}
    return None


page = Page()
