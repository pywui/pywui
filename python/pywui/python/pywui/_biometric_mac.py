"""`pywui.biometric` on a Mac: Touch ID, the watch, or the password. Not a public API."""

import threading
from collections.abc import Mapping
from ctypes import c_bool, c_long, c_void_p
from typing import Any, Optional

from pywui import _objc
from pywui.mobile import MobilePlugin

_OWNER = c_long(2)  # LAPolicyDeviceOwnerAuthentication: with the password, if needed


class Computer(MobilePlugin):
    """What `MobilePlugin("pywui-biometric")` is on a phone."""

    def __init__(self) -> None:
        super().__init__("pywui-biometric")
        self._lock = threading.Lock()  # one question at a time
        self._answer: Any = None

    def _call(
        self,
        command: str,
        args: Optional[Mapping[str, Any]],
        events: int,  # noqa: ARG002
    ) -> Any:
        with self._lock:
            if self._answer is None:
                self._framework = _objc.framework("LocalAuthentication")
                self._objc = _objc.ObjC()
                self._answer = _objc.Answer(self._objc, c_bool, c_void_p)
            objc = self._objc
            with objc.pool():
                # a new one each time: it remembers a success
                context = objc.new("LAContext")
                try:
                    can = "canEvaluatePolicy:error:"
                    able = objc.send(context, can, _OWNER, None, result=c_bool)
                    if command == "available" or not able:
                        return able
                    ask = "evaluatePolicy:localizedReason:reply:"
                    reason = objc.text((args or {})["reason"])
                    return self._answer.of(
                        lambda block: objc.send(
                            context, ask, _OWNER, reason, block, result=None
                        )
                    )
                finally:
                    objc.send(context, "release", result=None)
