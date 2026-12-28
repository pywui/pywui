"""What macOS only offers in Objective-C, called with `ctypes`. Not a public API."""

import ctypes
import threading
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from ctypes import CFUNCTYPE, Structure, c_char_p, c_int, c_size_t, c_ulong, c_void_p
from pathlib import Path
from typing import Any, Optional

__all__ = ["Answer", "ObjC", "framework"]


class _Block(Structure):
    _fields_ = [  # noqa: RUF012
        ("isa", c_void_p),
        ("flags", c_int),
        ("reserved", c_int),
        ("invoke", c_void_p),
        ("descriptor", c_void_p),
    ]


class _Descriptor(Structure):
    _fields_ = [("reserved", c_ulong), ("size", c_ulong)]  # noqa: RUF012


_DESCRIPTOR = _Descriptor(0, ctypes.sizeof(_Block))
_GLOBAL = 1 << 28  # never copied, nor freed: it must stay in `_keep`
_keep: list[Any] = []  # what Objective-C calls must not be collected


def framework(name: str) -> ctypes.CDLL:
    """Load a framework of the system."""
    return ctypes.CDLL(f"/System/Library/Frameworks/{name}.framework/{name}")


class ObjC:
    """Classes, messages, blocks and delegates."""

    def __init__(self) -> None:
        self._lib = ctypes.CDLL("/usr/lib/libobjc.A.dylib")
        for function in (self._lib.objc_getClass, self._lib.sel_registerName):
            function.restype = c_void_p
            function.argtypes = [c_char_p]
        self._lib.objc_autoreleasePoolPush.restype = c_void_p
        self._lib.objc_autoreleasePoolPop.argtypes = [c_void_p]

    def type(self, name: str) -> Any:
        """The class `name`."""
        return self._lib.objc_getClass(name.encode())

    def send(self, to: Any, name: str, *args: Any, result: Any = c_void_p) -> Any:
        """`[to name]`; an argument that is not an object gives its type: `c_bool(True)`."""
        types = [
            type(a) if isinstance(a, (ctypes._SimpleCData, Structure)) else c_void_p
            for a in args
        ]  # pyright: ignore
        method = CFUNCTYPE(result, c_void_p, c_void_p, *types)
        call = method(("objc_msgSend", self._lib))
        return call(to, self._lib.sel_registerName(name.encode()), *args)

    def new(self, name: str) -> Any:
        """`[[name alloc] init]`: to `release`."""
        return self.send(self.send(self.type(name), "alloc"), "init")

    @contextmanager
    def pool(self) -> Iterator[None]:
        """The objects made inside are freed at the end: for a thread of Python."""
        pool = self._lib.objc_autoreleasePoolPush()
        try:
            yield
        finally:
            self._lib.objc_autoreleasePoolPop(pool)

    def text(self, value: str) -> Any:
        """An `NSString`."""
        string = self.type("NSString")
        return self.send(string, "stringWithUTF8String:", c_char_p(value.encode()))

    def read(self, string: Any) -> Optional[str]:
        """The text of an `NSString`; `None` for `nil`."""
        if not string:
            return None
        value = self.send(string, "UTF8String", result=c_char_p)
        return None if value is None else value.decode()

    def items(self, array: Any) -> list[Any]:
        """What is in an `NSArray`."""
        count = self.send(array, "count", result=c_ulong) if array else 0
        return [self.send(array, "objectAtIndex:", c_ulong(i)) for i in range(count)]

    def array(self, items: list[Any]) -> Any:
        """An `NSArray`."""
        found = self.send(self.type("NSMutableArray"), "array")
        for item in items:
            self.send(found, "addObject:", item, result=None)
        return found

    def url(self, path: str) -> Any:
        """The `NSURL` of a file."""
        path = str(Path(path).absolute())
        return self.send(self.type("NSURL"), "fileURLWithPath:", self.text(path))

    def block(self, function: Callable[..., Any], *types: Any) -> Any:
        """A block that calls `function(*args)`. Kept for good: make it once."""
        invoke = CFUNCTYPE(None, c_void_p, *types)(lambda _, *args: function(*args))
        isa = ctypes.addressof(c_void_p.in_dll(self._lib, "_NSConcreteGlobalBlock"))
        block = _Block(
            isa,
            _GLOBAL,
            0,
            ctypes.cast(invoke, c_void_p),
            ctypes.addressof(_DESCRIPTOR),
        )
        _keep.extend((invoke, block))
        return ctypes.addressof(block)

    @staticmethod
    def call_block(block: Any, *args: Any) -> None:
        """Call a block that Objective-C gave."""
        invoke = _Block.from_address(block).invoke
        CFUNCTYPE(None, c_void_p, *(type(a) for a in args))(invoke)(block, *args)

    def delegate(self, name: str, methods: Mapping[str, tuple[Any, bytes]]) -> Any:
        """An object of a new class `name`. `methods`: `{selector: (function, types)}`.

        A function gets the arguments after `self` and the selector, all pointers.
        """
        lib = self._lib
        lib.objc_allocateClassPair.restype = c_void_p
        lib.objc_allocateClassPair.argtypes = [c_void_p, c_char_p, c_size_t]
        lib.class_addMethod.argtypes = [c_void_p, c_void_p, c_void_p, c_char_p]
        lib.objc_registerClassPair.argtypes = [c_void_p]
        kind = lib.objc_allocateClassPair(self.type("NSObject"), name.encode(), 0)
        for selector, (function, types) in methods.items():
            count = selector.count(":")
            implementation = CFUNCTYPE(None, *[c_void_p] * (count + 2))(
                lambda _self, _cmd, *args, function=function: function(*args)
            )
            _keep.append(implementation)
            lib.class_addMethod(
                kind,
                lib.sel_registerName(selector.encode()),
                ctypes.cast(implementation, c_void_p),
                types,
            )
        lib.objc_registerClassPair(kind)
        return self.new(name)

    def in_an_app(self) -> bool:
        """Whether this process is a `.app`, and not the Python of `pywui dev`."""
        bundle = self.send(self.type("NSBundle"), "mainBundle")
        path = self.read(self.send(bundle, "bundlePath")) or ""
        return path.endswith(".app") and bool(self.send(bundle, "bundleIdentifier"))


class Answer:
    """What a block gets, waited for. One question at a time."""

    def __init__(
        self,
        objc: ObjC,
        *types: Any,
        read: Callable[..., Any] = lambda *args: args[0],
    ) -> None:
        self._done = threading.Event()
        self._found: Any = None

        def answered(*args: Any) -> None:
            try:
                self._found = read(*args)
            finally:
                self._done.set()

        self._block = objc.block(answered, *types)

    def of(self, ask: Callable[[Any], Any]) -> Any:
        """Call `ask(block)`, and wait. Never on the main thread."""
        self._done.clear()
        self._found = None
        ask(self._block)
        self._done.wait()
        return self._found
