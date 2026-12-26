"""Ridge Run: a mountain time trial in WebGPU (pywui example).

Layers: `services` (track generation, records; plain Python), `api` (pywui commands),
`registry` (the commands), `db` (SQLite), `app` (wiring). The entry point is `app.main`.
"""

from ridge_run.app import main

__all__ = ["main"]
