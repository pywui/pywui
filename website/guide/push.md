# Messages From Your Server

A push message comes from your server to the phone, even when the app is closed. New in `pywui` 0.16, on Android and iPhone.

For a reminder that the app plans itself, no server is needed: see [Notifications](android-notifications.md#later).

## In the app

```toml
# app.toml
[plugins.notification]
[plugins.push]
```

```python
from pywui import AppHandle, notifications, push


async def server_messages(app_handle: AppHandle) -> None:
    if token := await push.token():  # None on a computer, and if the user refuses
        await my_server.keep(token.service, token.value)
    async with notifications.opened() as opened:
        async for tap in opened:
            print(tap.data)  # {"chat": "12"}


def main() -> int:
    return run(commands, background=[server_messages])
```

Send the token to your server **at each start**: it changes sometimes. `token.service` is `"fcm"` on Android and `"apns"` on an iPhone: your
server does not talk to the same one. `token()` raises `TimeoutError` without a network.

The system shows the message, and the user touches it: `notifications.opened()` gives its `data`, also when the touch started the app. To know
that one came while the app is open:

```python
async with push.received() as messages:
    async for message in messages:
        print(message.title, message.body, message.data)
```

## Android: Firebase

1. In the [Firebase console](https://console.firebase.google.com), create a project, then add an Android app with the `identifier` of your `app.toml`
   (a `-` becomes a `_`).
2. Download `google-services.json`, and copy four values:

```toml
[plugins.push.android]
project_id = "my-app-1234"                # project_info.project_id
sender_id = "123456789012"                # project_info.project_number
app_id = "1:123456789012:android:0a1b2c"  # client[0].client_info.mobilesdk_app_id
api_key = "AIza..."                       # client[0].api_key[0].current_key
```

[Pywui Go](android-go.md) cannot receive them: Firebase knows one app, and it is not yours. `token()` raises `MobilePluginError` there.
Use [`pywui android dev`](android-dev.md).

They are not secrets: every app that uses Firebase has them in its APK. The key of the **service account**, for your server, is one: never in
the app.

Your server then calls the [HTTP v1 API](https://firebase.google.com/docs/cloud-messaging/send/v1-api):

```json
{
  "message": {
    "token": "...",
    "notification": { "title": "Ada", "body": "See you at 6?" },
    "data": { "chat": "12" }
  }
}
```

Give a `notification`: without it, Android shows nothing when the app is closed, and Python does not run. The values of `data` are texts.

## iPhone: Apple

It needs a paid Apple Developer account. Turn on **Push Notifications** for the identifier of the app, and create a key for APNs (a `.p8` file) for your
server. Pywui adds the entitlement `aps-environment`. Your server calls [APNs](https://developer.apple.com/documentation/usernotifications/sending-notification-requests-to-apns):

```json
{ "aps": { "alert": { "title": "Ada", "body": "See you at 6?" } }, "chat": 12 }
```

What is outside of `aps` is `data`. While you develop, the server is `api.sandbox.push.apple.com`.

To try the app without a server, in a simulator:

```bash
xcrun simctl push booted com.example.my-app message.apns
```

::: warning Not tried everywhere
The messages were tried in a simulator of iPhone, and the touches in an Android emulator. A real delivery by Firebase or by Apple was
not: [tell us](https://github.com/pywui/pywui/issues) how it goes.
:::

## On a computer

There is none: `push.available()` is `False`, `token()` is `None`, and `received()` stays empty. While the app is open, a WebSocket to your
server and [`notifications.show()`](android-notifications.md) do the same.
