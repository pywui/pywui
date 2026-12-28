"""`pywui.notifications` on a Mac, in a built app. Not a public API.

`UNUserNotificationCenter` ends a process that is not a `.app`, like `pywui dev`.
"""

import json
import threading
import time
from collections.abc import Callable
from ctypes import c_bool, c_double, c_long, c_ulong, c_void_p
from typing import Any, Optional

from pywui import _objc

Event = dict[str, Any]

_ALERT_SOUND_BADGE = 1 << 2 | 1 << 1 | 1 << 0
_BANNER_LIST, _SOUND = 1 << 4 | 1 << 3, 1 << 1
_TOUCHED = "com.apple.UNNotificationDefaultActionIdentifier"
_DISMISSED = "com.apple.UNNotificationDismissActionIdentifier"
_NOT_ASKED, _DENIED = 0, 1
_FOREGROUND = 1 << 2


class Center:
    """The notifications of the app.

    Made before the app has started: it gets the touch that started it.
    """

    def __init__(self, on_event: Callable[[Event], None]) -> None:
        self._framework = _objc.framework("UserNotifications")
        self._objc = objc = _objc.ObjC()
        self._on_event = on_event
        self._categories: dict[str, Any] = {}
        self._lock = threading.Lock()
        self._settings = _objc.Answer(
            objc,
            c_void_p,
            read=lambda s: objc.send(s, "authorizationStatus", result=c_long),
        )
        self._asked = _objc.Answer(objc, c_bool, c_void_p)
        with objc.pool():
            center = objc.type("UNUserNotificationCenter")
            self._center = objc.send(center, "currentNotificationCenter")
            self._delegate = objc.delegate(
                "PywuiNotifications",
                {
                    "userNotificationCenter:willPresentNotification:withCompletionHandler:": (
                        self._present,
                        b"v@:@@@?",
                    ),
                    "userNotificationCenter:didReceiveNotificationResponse:withCompletionHandler:": (
                        self._touched,
                        b"v@:@@@?",
                    ),
                },
            )
            objc.send(self._center, "setDelegate:", self._delegate, result=None)

    def _present(self, _center: Any, notification: Any, done: Any) -> None:
        """While the app is open too, like on a phone."""
        request = self._objc.send(notification, "request")
        content = self._objc.send(request, "content")
        sound = _SOUND if self._objc.send(content, "sound") else 0
        self._objc.call_block(done, c_ulong(_BANNER_LIST | sound))

    def _touched(self, _center: Any, response: Any, done: Any) -> None:
        objc = self._objc
        try:
            action = objc.read(objc.send(response, "actionIdentifier"))
            request = objc.send(objc.send(response, "notification"), "request")
            info = objc.send(objc.send(request, "content"), "userInfo")
            data = objc.read(objc.send(info, "objectForKey:", objc.text("data")))
            if action != _DISMISSED:
                self._on_event(
                    {
                        "id": int(objc.read(objc.send(request, "identifier")) or 0),
                        "action": None if action == _TOUCHED else action,
                        "data": json.loads(data or "null"),
                    }
                )
        finally:
            objc.call_block(done)

    def _status(self) -> int:
        name = "getNotificationSettingsWithCompletionHandler:"
        return self._settings.of(
            lambda block: self._objc.send(self._center, name, block, result=None)
        )

    def request_permission(self) -> Optional[bool]:
        """`None`: macOS does not want to ask, for this app."""
        with self._lock, self._objc.pool():  # asked once, whoever else shows one
            status = self._status()
            if status == _NOT_ASKED:
                name = "requestAuthorizationWithOptions:completionHandler:"
                options = c_ulong(_ALERT_SOUND_BADGE)
                self._asked.of(
                    lambda block: self._objc.send(
                        self._center, name, options, block, result=None
                    )
                )
                status = self._status()
        return None if status == _NOT_ASKED else status != _DENIED

    def show(self, spec: Event) -> None:
        """Show it, or plan it."""
        objc = self._objc
        with objc.pool():
            content = objc.new("UNMutableNotificationContent")
            for key, value in {
                "setTitle:": objc.text(spec["title"]),
                "setBody:": objc.text(spec["body"]),
                "setThreadIdentifier:": objc.text(spec["channel"]),
                "setUserInfo:": objc.send(
                    objc.type("NSDictionary"),
                    "dictionaryWithObject:forKey:",
                    objc.text(json.dumps(spec["data"])),
                    objc.text("data"),
                ),
            }.items():
                objc.send(content, key, value, result=None)
            if spec["important"]:
                sound = objc.send(objc.type("UNNotificationSound"), "defaultSound")
                objc.send(content, "setSound:", sound, result=None)
            if spec["image"] and (image := self._image(spec["image"])):
                images = objc.array([image])
                objc.send(content, "setAttachments:", images, result=None)
            if spec["actions"]:
                category = objc.text(self._category(spec["actions"]))
                objc.send(content, "setCategoryIdentifier:", category, result=None)
            wait = spec["at"] / 1000 - time.time()
            trigger = None
            if wait > 0:
                trigger = objc.send(
                    objc.type("UNTimeIntervalNotificationTrigger"),
                    "triggerWithTimeInterval:repeats:",
                    c_double(wait),
                    c_bool(False),
                )
            request = objc.send(
                objc.type("UNNotificationRequest"),
                "requestWithIdentifier:content:trigger:",
                *(objc.text(str(spec["id"])), content, trigger),
            )
            add = "addNotificationRequest:withCompletionHandler:"
            objc.send(self._center, add, request, None, result=None)
            objc.send(content, "release", result=None)

    def _image(self, path: str) -> Any:
        """An attachment; macOS moves the file, so it gets a copy."""
        import shutil  # noqa: PLC0415
        import tempfile  # noqa: PLC0415
        from pathlib import Path  # noqa: PLC0415

        copy = Path(tempfile.mkdtemp(prefix="pywui-")) / Path(path).name
        shutil.copyfile(path, copy)
        return self._objc.send(
            self._objc.type("UNNotificationAttachment"),
            "attachmentWithIdentifier:URL:options:error:",
            *(self._objc.text(""), self._objc.url(str(copy)), None, None),
        )

    def _category(self, actions: dict[str, str]) -> str:
        """The buttons are declared apart, once for all that have the same."""
        objc = self._objc
        name = json.dumps(actions)
        with self._lock:
            if name not in self._categories:
                buttons = [
                    objc.send(
                        objc.type("UNNotificationAction"),
                        "actionWithIdentifier:title:options:",
                        *(objc.text(a), objc.text(label), c_ulong(_FOREGROUND)),
                    )
                    for a, label in actions.items()
                ]
                category = objc.send(
                    objc.type("UNNotificationCategory"),
                    "categoryWithIdentifier:actions:intentIdentifiers:options:",
                    objc.text(name),
                    *(objc.array(buttons), objc.array([]), c_ulong(0)),
                )
                self._categories[name] = objc.send(category, "retain")
                known = objc.array(list(self._categories.values()))
                kinds = objc.send(objc.type("NSSet"), "setWithArray:", known)
                set_all = "setNotificationCategories:"
                objc.send(self._center, set_all, kinds, result=None)
        return name

    def cancel(self, id: int) -> None:  # noqa: A002
        """Remove it, shown or planned."""
        objc = self._objc
        with objc.pool():
            ids = objc.array([objc.text(str(id))])
            for name in (
                "removePendingNotificationRequestsWithIdentifiers:",
                "removeDeliveredNotificationsWithIdentifiers:",
            ):
                objc.send(self._center, name, ids, result=None)
