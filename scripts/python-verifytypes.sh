#!/usr/bin/env bash
pnpm pyright --verifytypes codelldb --ignoreexternal && \
pnpm pyright --verifytypes pyfuture --ignoreexternal && \
pnpm pyright --verifytypes pyo3_utils --ignoreexternal && \
pnpm pyright --verifytypes pywui --ignoreexternal && \
pnpm pyright --verifytypes pywui_plugins --ignoreexternal && \
pnpm pyright --verifytypes pywui_utils --ignoreexternal && \
pnpm pyright --verifytypes pywui --ignoreexternal
