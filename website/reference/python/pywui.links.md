---
outline: [2, 3]
---

# pywui.links

The links that open the app: `my-app://...`, from a web page, a mail or another app.

```toml
# app.toml
[plugins.deep-link]
schemes = ["my-app"]
```

```python
from pywui import links


async def open_links(app_handle: AppHandle) -> None:
    async with links.opened() as urls:
        async for url in urls:  # also the one that started the app
            print(url)  # "my-app://order/42"


def main() -> int:
    return run(commands, background=[open_links])
```

The system knows the links of an **installed** app: not those of `pywui dev` on a computer.

Anyone can make a link: check what is in it, and ask the user before anything that costs or
removes something.

## opened <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-links-opened}

```python
async def opened() -> AsyncIterator[AsyncIterator[str]]
```

The links opened from now on, and those that came before, like the one of the start.
