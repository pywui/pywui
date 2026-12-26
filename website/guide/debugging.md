# Debugging

## Breakpoints

```bash
uv run pywui dev --debug        # port 5678; `--debug 5679` for another one
```

The app waits for a debugger on `127.0.0.1:5678` ([debugpy](https://github.com/microsoft/debugpy),
in the `dev` dependencies of new projects). In **VS Code**, press F5 and pick
*Attach to pywui dev* (in `.vscode/launch.json` of new projects): breakpoints in
your commands, background tasks and plugins stop the app, and they keep working after
hot reloads. PyCharm: *Python Debug Server*/attach to `127.0.0.1:5678`.

```json [.vscode/launch.json]
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Attach to pywui dev",
      "type": "debugpy",
      "request": "attach",
      "connect": { "host": "127.0.0.1", "port": 5678 },
      "justMyCode": true
    }
  ]
}
```

## Errors of commands

In `pywui dev`, a command raising an exception rejects with its traceback,
shown in the frontend's console (right click → *Inspect*), and printed in the terminal:

```text
Traceback (most recent call last):
  File ".../src-python/my_app/__init__.py", line 89, in average
    return total / count
ZeroDivisionError: division by zero
```

Built apps only send `repr(exception)`, so that users don't see your code. Raise
[InvokeException](/reference/python/pywui.ipc#pywui-ipc-invokeexception) for errors meant for the frontend.

## Errors of your users

The installed app keeps them on the device: see [Error Reports](reports.md).

## Logs

Enable the `log` plugin (`uv run pywui add log`) to keep a log file of the
installed app: Python's `logging` and the frontend's `log:write`, in the OS's log
directory.

For the Rust side and other tools, see the [advanced guide](../advanced/rust/debugging.md).

