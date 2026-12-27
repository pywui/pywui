---
outline: [2, 3]
---

# pywui.scanner

Read a QR code or a bar code with the camera of the phone, or of the computer.

```toml
# app.toml
[plugins.scanner]
reason = "To scan the code of a product."  # iOS shows it when it asks for the camera
```

```python
from pywui import scanner

code = await scanner.scan("The code is on the back of the box")
if code:
    print(code.kind, code.text)  # "ean13", "3017620422003"
```

On a computer, the app needs `pywui[scanner]`: it adds what reads the codes, 1 MB.

A code comes from a stranger: check its text before you open an address or run anything.

## Code <Badge type="info" text="class" /> {#pywui-scanner-code}

```python
Code(text: str, kind: Kind)
```

What was read.

### text <Badge type="info" text="attribute" /> {#pywui-scanner-code-text}

```python
text: str
```

### kind <Badge type="info" text="attribute" /> {#pywui-scanner-code-kind}

```python
kind: Kind
```

## Kind <Badge type="info" text="attribute" /> {#pywui-scanner-kind}

```python
Kind
```

A UPC-A code of America is an `ean13` that starts with 0.

## scan <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-scanner-scan}

```python
async def scan(hint: str = '', *, kinds: Collection[Kind] = get_args(Kind)) -> Optional[Code]
```

Open the camera until a code is read; `None` if the user closed it.

`hint` is written under the picture. With fewer `kinds`, another code on the same box is
not read by mistake. `PermissionError` if the user does not allow the camera.
