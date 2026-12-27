"""Files of the disk for `<video>` and `<audio>` in the page. Not a public API.

By HTTP, on the device only: WebKitGTK does not play the `asset:` addresses, Android is very
slow to move in their videos, and an app does not have to open its folders to the page. An
address cannot be guessed. An iPhone closes such a server when the app sleeps: there, it is
`asset:`, for the folders of the app.
"""

import mimetypes
import re
import secrets
import threading
from collections.abc import Mapping, Sequence
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import IO, Any, Optional, cast
from urllib.parse import quote

from pywui.mobile import IS_IOS

SOURCES = ("blob:", "asset:")
"""What the page may play and show, once a plugin needs this module, with the addresses of its
servers. Not `https:`: a script in the page could send data in the address of a picture."""


IPHONE_FOLDERS = (
    "$DOCUMENT/**",
    "$TEMP/**",
    "$CACHE/**",
    "$APPDATA/**",
    "$APPCACHE/**",
)


def configure(security: dict[str, Any], servers: Sequence["Files"] = ()) -> None:
    """Let the page use this module and its `servers`, in `[app.security]`."""
    sources = [*(f"http://127.0.0.1:{s.server_port}" for s in servers), *SOURCES]
    for key in ("csp", "devCsp"):
        if key in security:
            security[key] = allow(security[key], sources)
    if IS_IOS:
        own = dict(security.get("assetProtocol") or {})
        scope = own.get("scope", [])
        if isinstance(scope, list):  # else `allow` and `deny`: the app chose
            own["scope"] = [*cast("list[str]", scope), *IPHONE_FOLDERS]
        security["assetProtocol"] = {**own, "enable": True}


def allow(csp: Any, sources: Sequence[str]) -> Any:
    """`csp`, the one of `app.toml`, with `sources` for what the page plays and shows."""
    if not csp:
        return csp  # everything is allowed
    if isinstance(csp, str):
        parts = [p.split() for p in csp.split(";") if p.strip()]
        rules = {p[0]: p[1:] for p in parts}
    else:
        rules = {
            str(k): v.split() if isinstance(v, str) else [str(s) for s in v]
            for k, v in cast("Mapping[str, Any]", csp).items()
        }
    for name in ("media-src", "img-src"):
        old = rules.get(name, rules.get("default-src"))
        if old is not None:
            old = [s for s in old if s != "'none'"]
            rules[name] = [*old, *(s for s in sources if s not in old)]
    return "; ".join(" ".join([k, *v]) for k, v in rules.items())


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server: "Files"

    def do_HEAD(self) -> None:
        self._answer(body=False)

    def do_GET(self) -> None:
        self._answer(body=True)

    def _answer(self, *, body: bool) -> None:
        path = self.server.paths.get(self.path)
        try:
            file = path.open("rb") if path else None
        except OSError:
            file = None
        if path is None or file is None:
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        with file:
            size = file.seek(0, 2)
            asked = self.headers.get("Range")
            part = _range(asked, size) if asked else (0, size)
            if part is None:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            start, end = part
            self.send_response(206 if asked else 200)
            if asked:
                self.send_header("Content-Range", f"bytes {start}-{end - 1}/{size}")
            kind = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(end - start))
            self.send_header("Accept-Ranges", "bytes")
            self.end_headers()
            if body:
                file.seek(start)
                try:
                    _copy(file, self.wfile, end - start)
                except OSError:  # the player has enough, or another track
                    self.close_connection = True

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        pass


def _range(asked: str, size: int) -> Optional[tuple[int, int]]:
    """`bytes=0-99` -> `(0, 100)`; `None` if there is nothing there."""
    match = re.fullmatch(r"bytes=(\d*)-(\d*)", asked.strip())
    if match is None or match.group(0) == "bytes=-":
        return None
    first, last = match.groups()
    if not first:  # the last bytes
        start, end = max(0, size - int(last)), size
    else:
        start, end = int(first), min(int(last) + 1, size) if last else size
    return (start, end) if start < end else None


def _copy(source: IO[bytes], target: Any, left: int) -> None:
    while left > 0:
        data = source.read(min(left, 1 << 18))
        if not data:
            return
        target.write(data)
        left -= len(data)


class Files(ThreadingHTTPServer):
    """Serves the files given to `url`, and nothing else."""

    daemon_threads = True

    def __init__(self) -> None:
        """Start it, on a free port."""
        super().__init__(("127.0.0.1", 0), _Handler)
        self.paths: dict[str, Path] = {}
        threading.Thread(target=self.serve_forever, daemon=True).start()

    def url(self, path: Path) -> str:
        """Its address, until `clear`."""
        name = f"/{secrets.token_urlsafe(24)}{path.suffix if path.suffix.isascii() else ''}"
        self.paths[name] = path
        return f"http://127.0.0.1:{self.server_port}{name}"

    def clear(self) -> None:
        """Forget the files."""
        self.paths = {}


_files: Optional[Files] = None
_urls: dict[Path, str] = {}
_lock = threading.Lock()


def server() -> Files:
    """The one of `page_url`, started the first time."""
    global _files
    with _lock:
        if _files is None:
            _files = Files()
        return _files


def page_url(path: Path) -> str:
    """The same one for the same file, until the app ends."""
    if IS_IOS:
        return f"asset://localhost/{quote(str(path), safe='')}"
    files = server()
    with _lock:
        if path not in _urls:
            _urls[path] = files.url(path)
        return _urls[path]
