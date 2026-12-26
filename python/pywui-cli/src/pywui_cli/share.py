"""`[plugins.share-target] accept = ["image"]`: the app is in the share sheet of the phone."""

from __future__ import annotations

from typing import Any

# what Android and iOS call them
_KINDS = {
    "any": ("*/*", "public.data"),
    "image": ("image/*", "public.image"),
    "video": ("video/*", "public.movie"),
    "audio": ("audio/*", "public.audio"),
    "pdf": ("application/pdf", "com.adobe.pdf"),
    "text": ("text/plain", "public.plain-text"),
}


def accepted(config: dict[str, Any]) -> list[str]:
    """The kinds of `app.toml` (`config`), checked."""
    tables: dict[str, Any] = config.get("plugins", {})
    if "share-target" not in tables:
        return []
    found = (tables["share-target"] or {}).get("accept")
    if not isinstance(found, list) or not found or set(found) - set(_KINDS):
        raise ValueError(
            'app.toml: [plugins.share-target] needs accept = ["image", "text"]: some of '
            + ", ".join(_KINDS)
        )
    return [str(kind) for kind in found]


def mime_types(config: dict[str, Any]) -> list[str]:
    """For the Android manifest."""
    return [_KINDS[kind][0] for kind in accepted(config)]


def document_types(config: dict[str, Any]) -> dict[str, Any]:
    """What `Info.plist` of an iPhone says of them."""
    kinds = accepted(config)
    if not kinds:
        return {}
    types = [_KINDS[kind][1] for kind in kinds]
    names = {"CFBundleTypeName": "Shared", "CFBundleTypeRole": "Viewer"}
    return {
        "CFBundleDocumentTypes": [
            # not the app that opens them when the user did not choose
            {**names, "LSHandlerRank": "Alternate", "LSItemContentTypes": types}
        ],
        "LSSupportsOpeningDocumentsInPlace": False,
    }
