---
outline: [2, 3]
---

# pywui.mobile

What a phone does, written in Kotlin (Android) or Swift (iOS), called from Python.

A Python package with a directory `android/` and a directory `ios/`, or one of them, each with
a `plugin.toml` and its sources, is a plugin (`pywui plugin new NAME --mobile` creates
one): `pywui android build` and `pywui ios build` compile it into the app.

```python
from pywui.mobile import MobilePlugin

sensors = MobilePlugin("sensors")


@commands.command()
async def battery() -> int:
    return await sensors.call("battery")


async with sensors.stream("gyroscope") as events:
    async for event in events:
        print(event["x"])
```

The usual ones are ready: [`pywui.notifications`](/reference/python/pywui.notifications), [`pywui.background`](/reference/python/pywui.background),
[`pywui.vercel.appice`](/reference/python/pywui.vercel.appice).

## IS_ANDROID <Badge type="info" text="attribute" /> {#pywui-mobile-is_android}

```python
IS_ANDROID = hasattr(sys, 'getandroidapilevel')
```

Whether the app runs on Android.

## IS_IOS <Badge type="info" text="attribute" /> {#pywui-mobile-is_ios}

```python
IS_IOS = sys.platform == 'ios'
```

Whether the app runs on an iPhone or an iPad.

## IS_MOBILE <Badge type="info" text="attribute" /> {#pywui-mobile-is_mobile}

```python
IS_MOBILE = IS_ANDROID or IS_IOS
```

Whether the app runs on a phone or a tablet: the plugins only exist there.

## MobilePlugin <Badge type="info" text="class" /> {#pywui-mobile-mobileplugin}

```python
MobilePlugin(name: str)
```

The plugin `name`, as declared in its `plugin.toml`.

### name <Badge type="info" text="attribute" /> {#pywui-mobile-mobileplugin-name}

```python
name = name
```

### call_sync <Badge type="info" text="method" /> {#pywui-mobile-mobileplugin-call_sync}

```python
def call_sync(command: str, args: Optional[Mapping[str, Any]] = None) -> Any
```

Run `command` and wait for its answer.

A method with `@Command` in Kotlin, or `command("name") { call in ... }` in Swift.
`args` are read with `call.string("name")`, `call.int("name")`... In a coroutine,
use [call](/reference/python/pywui.mobile#pywui-mobile-mobileplugin-call).

### call <Badge type="info" text="method" /> <Badge type="info" text="async" /> {#pywui-mobile-mobileplugin-call}

```python
async def call(command: str, args: Optional[Mapping[str, Any]] = None) -> Any
```

Like [call_sync](/reference/python/pywui.mobile#pywui-mobile-mobileplugin-call_sync), in a coroutine.

### listen <Badge type="info" text="method" /> {#pywui-mobile-mobileplugin-listen}

```python
def listen(
    command: str,
    on_event: Callable[[Any], None],
    args: Optional[Mapping[str, Any]] = None,
) -> Callable[[], None]
```

Run `command`, then call `on_event`, from another thread, with what it sends.

Returns the function that stops it (`call.onClose { }`).

### stream <Badge type="info" text="method" /> <Badge type="info" text="async" /> {#pywui-mobile-mobileplugin-stream}

```python
async def stream(command: str, args: Optional[Mapping[str, Any]] = None, *, size: int = 256) -> AsyncIterator[AsyncIterator[Any]]
```

The events of `command`, for `async for`, until the end of the `async with`.

When they come faster than they are read, only the last `size` are kept.

## MobilePluginError <Badge type="info" text="class" /> {#pywui-mobile-mobilepluginerror}

```python
class MobilePluginError
```

**Bases:** `RuntimeError`

The Kotlin or Swift side raised an error, or there is no such plugin.
