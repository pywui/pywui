---
outline: [2, 3]
---

# pywui.notifications

Notifications, on phones and on computers.

```toml
# app.toml
[plugins.notification]
```

```python
from pywui import notifications

await notifications.show("Backup", "42 files saved")

await notifications.show(
    "New message",
    "Ada: see you at 6?",
    actions={"reply": "Reply", "mute": "Mute"},
    data={"chat": 12},
)

async with notifications.opened() as taps:
    async for tap in taps:  # also the one that started the app
        print(tap.action, tap.data)  # "reply", {"chat": 12}
```

On a computer, the same: with the notifications of macOS, and those of the desktop on Linux.
On Windows, and in `pywui dev` on a Mac, only the title and the text are used, and `opened()`
is always empty.

## Tap <Badge type="info" text="class" /> {#pywui-notifications-tap}

```python
Tap(id: int, action: Optional[str], data: Any)
```

The user touched a notification.

### id <Badge type="info" text="attribute" /> {#pywui-notifications-tap-id}

```python
id: int
```

0 for a message of [`pywui.push`](/reference/python/pywui.push).

### action <Badge type="info" text="attribute" /> {#pywui-notifications-tap-action}

```python
action: Optional[str]
```

The name of the button; `None` for the notification itself.

### data <Badge type="info" text="attribute" /> {#pywui-notifications-tap-data}

```python
data: Any
```

## cancel <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-notifications-cancel}

```python
async def cancel(id: Optional[int]) -> None
```

Remove a notification, shown or planned; nothing for the `None` of a refused one.

## opened <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-notifications-opened}

```python
async def opened() -> AsyncIterator[AsyncIterator[Tap]]
```

The notifications touched, from now on, and the one that started the app.

## request_permission <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-notifications-request_permission}

```python
async def request_permission() -> bool
```

Ask the user, the first time; `show()` does it too.

## show <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-notifications-show}

```python
async def show(
    title: str,
    body: str = '',
    *,
    id: Optional[int] = None,
    channel: str = 'General',
    important: bool = False,
    actions: Optional[Mapping[str, str]] = None,
    data: Any = None,
    image: Optional[Union[str, PathLike[str]]] = None,
    progress: Optional[float] = None,
    ongoing: bool = False,
    at: Optional[datetime] = None,
) -> Optional[int]
```

Show a notification. Returns its identifier, `None` if the user refuses them.

**Parameters**

| Name | Type | Description |
|---|---|---|
| `title` | `str` | the first line. |
| `body` | `str` | the text. |
| `id` | Optional[int] | replace this notification, instead of adding one. |
| `channel` | `str` | a category, that the user can turn off in the settings; a group on iOS. |
| `important` | `bool` | with a sound, over the screen. Fixed at the first use of a channel. |
| `actions` | Optional[Mapping[str, str]] | up to 3 buttons: name -> label. They open the app. |
| `data` | `Any` | a JSON value, for [opened](/reference/python/pywui.notifications#pywui-notifications-opened). |
| `image` | Optional[Union[str, PathLike[str]]] | a picture file. |
| `progress` | Optional[float] | a bar, from 0 to 1 (Android, some desktops of Linux). |
| `ongoing` | `bool` | the user cannot swipe it away (Android); it stays until then (Linux). |
| `at` | Optional[datetime] | later, even if the app is closed; on Android, to the nearest minutes and not after a reboot. On Windows and Linux, only while the app is open. |
