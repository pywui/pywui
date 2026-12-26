"""Downloads on a phone, where yt-dlp cannot start ffmpeg.

PyAV merges the picture and the sound: it is ffmpeg as a library, that comes with the app.
Then the file goes where its user finds it:

- Android: in Downloads, by `android/MediaPlugin.kt`
- iPhone: in the app Files, at the name of this app (two keys of `src-ios/App/Info.plist`)
"""

import mimetypes
import sys
from pathlib import Path
from typing import Any

import av
from pywui import InvokeException, device
from pywui.mobile import MobilePlugin, MobilePluginError

IS_IOS = sys.platform == "ios"
_media = MobilePlugin("media")  # Android only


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


def finish(data: dict[str, Any], documents: Path) -> str:
    """Merge what yt-dlp downloaded and save it; returns what `show` opens."""
    files = [Path(d["filepath"]) for d in data["requested_downloads"]]
    # "title [id].134.mp4" -> "title [id].mp4"
    suffix = ".mp4" if len(files) == 2 else files[0].suffix
    output = files[0].with_suffix("").with_suffix(suffix)
    try:
        if len(files) == 2:
            merge(files[0], files[1], output)
        else:
            files[0].rename(output)
        if IS_IOS:
            # only the name: iOS changes the folder of an app when it updates it
            documents.mkdir(parents=True, exist_ok=True)
            output.replace(documents / output.name)
            return output.name
        mime = mimetypes.guess_type(output.name)[0] or "video/mp4"
        return str(_media.call_sync("publish", {"path": str(output), "mime": mime}))
    except (MobilePluginError, av.FFmpegError) as e:
        raise InvokeException(str(e)) from e
    finally:
        for file in {*files, output}:
            file.unlink(missing_ok=True)


async def show(saved: str, documents: Path) -> None:
    """Open a downloaded file: in the player of Android, in the share sheet of an iPhone."""
    try:
        if IS_IOS:
            path = documents / Path(saved).name
            if not path.is_file():
                raise InvokeException("this file was removed")
            await device.share(path=path)
        elif saved.startswith("content://media/"):
            await _media.call("open", {"uri": saved, "mime": "video/*"})
        else:
            raise InvokeException("only downloaded files can be opened")
    except MobilePluginError as e:
        raise InvokeException(str(e)) from e
