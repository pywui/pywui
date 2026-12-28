---
outline: [2, 3]
---

# pywui.push

Messages that your server sends to the phone, even when the app is closed.

```toml
# app.toml
[plugins.notification]  # shows them
[plugins.push]

[plugins.push.android]  # from the `google-services.json` of your project in Firebase
project_id = "my-app-1234"        # project_info.project_id
sender_id = "123456789012"        # project_info.project_number
app_id = "1:123456789012:android:0a1b2c"  # client.client_info.mobilesdk_app_id
api_key = "AIza..."               # client.api_key.current_key: not a secret
```

```python
from pywui import push

if token := await push.token():  # at each start: it changes sometimes
    await my_server.keep(token.service, token.value)

async with push.received() as messages:  # while the app is open
    async for message in messages:
        print(message.title, message.data)
```

The system shows the message. What the user touches comes to
[notifications.opened](/reference/python/pywui.notifications#pywui-notifications-opened), with the `data` of the message.

Your server sends them with FCM for Android, and APNs for an iPhone: see the guide. On a
computer, there are none: `available()` is `False`, and `token()` is `None`.

## Message <Badge type="info" text="class" /> {#pywui-push-message}

```python
Message(title: Optional[str], body: Optional[str], data: Mapping[str, Any] = dict())
```

What the server sent.

### title <Badge type="info" text="attribute" /> {#pywui-push-message-title}

```python
title: Optional[str]
```

### body <Badge type="info" text="attribute" /> {#pywui-push-message-body}

```python
body: Optional[str]
```

### data <Badge type="info" text="attribute" /> {#pywui-push-message-data}

```python
data: Mapping[str, Any] = field(default_factory=dict)
```

On Android, FCM only takes texts as values.

## Token <Badge type="info" text="class" /> {#pywui-push-token-class}

```python
Token(service: Literal['fcm', 'apns'], value: str)
```

The address of the app on this phone, for your server.

### service <Badge type="info" text="attribute" /> {#pywui-push-token-class-service}

```python
service: Literal['fcm', 'apns']
```

Who delivers: Firebase Cloud Messaging on Android, Apple on an iPhone.

### value <Badge type="info" text="attribute" /> {#pywui-push-token-class-value}

```python
value: str
```

## available <Badge type="info" text="function" /> {#pywui-push-available}

```python
def available() -> bool
```

Whether there are such messages here: on phones.

## received <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-push-received}

```python
async def received() -> AsyncIterator[AsyncIterator[Message]]
```

The messages that come while the app is open, from now on.

## token <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-push-token}

```python
async def token(*, within: float = 30) -> Optional[Token]
```

Where to send to this phone; `None` on a computer, and if the user refuses.

It asks for the permission of the notifications, the first time. `TimeoutError` if Apple
or Google does not answer `within` seconds: without a network, for example.
