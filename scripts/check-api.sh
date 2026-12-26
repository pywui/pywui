#!/usr/bin/env bash
# Compares the public Python API with the last release of pywui, and fails if code that uses
# it would break: https://pywui.vercel.app/guide/stability
# A break that is wanted, with the old name kept: its line in .github/api-breaks.txt.
set -euo pipefail
cd "$(dirname "$0")/.."
tag=$(git tag --list 'py/pywui/v*' --sort=-v:refname | head -1)
[ -n "$tag" ] || { echo "no tag py/pywui/v*: git fetch --tags" >&2; exit 1; }
echo "since $tag, with griffe $(uvx griffe@2 --version 2>/dev/null)"
found=$(for package in pywui pywui_core pywui_utils pywui_plugins; do
  uvx griffe@2 check "$package" -s python/pywui/python -s python/pywui-core/src --against "$tag" 2>&1 || true
done | sed -E 's/:[0-9]+: /: /')
broken=$(grep -vxFf .github/api-breaks.txt <<<"$found" | grep -v '^$' || true)
if [ -n "$broken" ]; then echo "$broken"; exit 1; fi
echo "the API is compatible"
