"""Downloads on a phone, where yt-dlp cannot start ffmpeg.

PyAV merges the picture and the sound: it is ffmpeg as a library, that comes with the app.
Then `pywui.files` puts the file where its user finds it.
"""

import shutil
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import mkdtemp
from typing import Any

import av
from anyio import from_thread
from pywui import InvokeException, files
from pywui.mobile import IS_IOS, MobilePluginError


def formats(limit: str, *, audio: bool, tall: bool) -> str:
    """yt-dlp's `format`: the picture and the sound in two files (`,`), for `merge`."""
    sound = "ba[ext=m4a]"
    if audio:
        return sound
    h264 = f"bv*{limit}[ext=mp4][vcodec^=avc1]"
    # iPhones do not play VP9 in a file; Android does
    if IS_IOS:
        return f"{h264},{sound}"
    return f"{'' if tall else h264 + '/'}bv*{limit},{sound}/ba"


_working: set[Path] = set()


@contextmanager
def workspace(data_dir: Path) -> Iterator[Path]:
    """A folder for one download, removed at its end.

    Not in the cache: a phone that is almost full empties it, even during a download.
    """
    parent = data_dir / "downloading"
    if not _working:  # what an app that was killed left
        shutil.rmtree(parent, ignore_errors=True)
    parent.mkdir(parents=True, exist_ok=True)
    folder = Path(mkdtemp(dir=parent))
    _working.add(folder)
    try:
        yield folder
    finally:
        _working.discard(folder)
        shutil.rmtree(folder, ignore_errors=True)


def merge(video: Path, audio: Path, output: Path) -> None:
    """One MP4 from the picture of `video` and the sound of `audio`, without re-encoding."""
    with av.open(video) as v, av.open(audio) as a, av.open(output, "w") as out:
        picture, sound = v.streams.video[0], a.streams.audio[0]
        streams = {
            # `opaque`: a copy, that needs no encoder (there is none for H.264)
            "video": out.add_stream_from_template(picture, opaque=True),
            "audio": out.add_stream_from_template(sound, opaque=True),
        }
        packets = {"video": v.demux(picture), "audio": a.demux(sound)}
        waiting = {kind: next(p, None) for kind, p in packets.items()}
        # the earliest of both: a player reads them together
        while ready := {k: p for k, p in waiting.items() if p is not None}:
            kind = min(ready, key=lambda k: _seconds(ready[k]))
            packet = ready[kind]
            if packet.dts is not None:  # else, the end of the file
                packet.stream = streams[kind]
                out.mux(packet)
            waiting[kind] = next(packets[kind], None)


def _seconds(packet: Any) -> float:
    return 0.0 if packet.dts is None else float(packet.dts * packet.time_base)


def finish(data: dict[str, Any]) -> str:
    """Merge what yt-dlp downloaded and save it; returns what `files.show` opens."""
    parts = [Path(d["filepath"]) for d in data["requested_downloads"]]
    # "title [id].134.mp4" -> "title [id].mp4"
    suffix = ".mp4" if len(parts) == 2 else parts[0].suffix
    output = parts[0].with_suffix("").with_suffix(suffix)
    try:
        if len(parts) == 2:
            merge(parts[0], parts[1], output)
        else:
            parts[0].rename(output)
        return from_thread.run(files.save, output)
    except (MobilePluginError, av.FFmpegError) as e:
        raise InvokeException(str(e)) from e
    finally:
        for file in {*parts, output}:
            file.unlink(missing_ok=True)


async def show(saved: str) -> None:
    """Open a downloaded file: in the player of Android, in a preview on an iPhone."""
    try:
        await files.show(saved)
    except FileNotFoundError as e:
        raise InvokeException("this file was removed") from e
    except ValueError as e:
        raise InvokeException("only downloaded files can be opened") from e
    except MobilePluginError as e:
        raise InvokeException(str(e)) from e
