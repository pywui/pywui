# Concepts

These pages explain how Pywui works under the hood. They apply to both ways of
using it: the Python-only path (`pywui` and the `pywui` CLI) and the
[Advanced (Rust)](../rust/index.md) path.

- [IPC](ipc.md): commands, channels and events between Python and the frontend.
- [Async and Callbacks](async.md): the threading model, and how to run async code from
  synchronous callbacks.
- [Multiprocessing](multiprocessing.md): using [multiprocessing][] in a bundled app.

For a task-oriented introduction, start with
[Calling Python from the Frontend](../../guide/commands.md) and
[Calling the Frontend from Python](../../guide/events-channels.md).

