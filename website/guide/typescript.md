# TypeScript Client

`pywui` generates a **typed TypeScript client** from your Python commands: one
function per command, with the types of its body and result, and its docstring. Your
editor completes the commands and the TypeScript compiler checks every call.

```python [src-python/my_app/__init__.py]
class Person(BaseModel):
    name: str


@commands.command()
async def greet(body: Person) -> str:
    """Greet someone from Python."""
    return f"Hello, {body.name}!"
```

```ts [src/App.tsx]
import * as py from "./client/py";

const message = await py.greet({ name: "Ada" }); // message: string
await py.greet({ nom: "Ada" });                  // error: 'nom' does not exist in type 'Person'
```

New projects use it from the start.

## When it is generated

- `pywui dev`: when it starts, then **after every hot reload**: add or change a
  command, save, and the client follows;
- `pywui build`: before `beforeBuildCommand`, so the frontend is compiled against
  the current commands;
- `pywui gen-ts`: on demand.

It writes two files in `ts-client` (`src/client/` in new projects), to commit with your
code:

| File | Content |
|---|---|
| `py.ts` | one `async` function per command, named in camelCase (`greet_to_person` → `greetToPerson`, `store:get` → `storeGet`) |
| `_pyTypes.d.ts` | the types of the bodies and results, from their Pydantic models |

::: details It was `apiClient.ts` before `pywui-cli` 0.12.5
`import * as api from "./client/apiClient"` goes on: when this file is there, `gen-ts` makes it give what is in `py.ts`. To change, replace
`api` by `py` in your page, then delete `apiClient.ts` and `_apiTypes.d.ts`.
:::

## Setup

```toml [pyproject.toml]
[tool.pywui]
ts-client = "src/client"
json2ts = "npx json2ts"    # optional: found in node_modules/.bin by default
```

and `json-schema-to-typescript` in the frontend's `devDependencies`, which converts the
JSON schemas of your models to TypeScript (new projects have both).

## Channels and plugins

- A command whose body is a `JavaScriptChannelId` takes a `Channel`:
  `await py.count(new Channel<number>((n) => setProgress(n)))`.
- The commands of [Python plugins](write-a-plugin.md) installed into your `commands`
  are included: `py.storeGet({ path, key })`, `py.sqlSelect({ db, query })`...

## Names

- A command whose name is a word of JavaScript gets a `_`: `delete` → `api.delete_()`.
- Two commands that would have the same name (`get_it` and `getIt`) are an error: rename one.

An app that does not use `pywui-cli` can call [`Commands.gen_ts`](/reference/python/pywui.ipc#pywui-ipc-commands-gen_ts) itself (see the
[advanced guide](../advanced/rust/gen-ts.md)).

::: info It is stable
Until 0.10.1 it was named `experimental_gen_ts`. The old name still works, with a `DeprecationWarning`. With `Commands()` of `pywui`,
there is nothing to write.
:::

