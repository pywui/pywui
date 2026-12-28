"""`pywui audit`: what to look at in a project before publishing it.

It reads the files of the project and changes nothing. The names and the versions of the
packages, and nothing else, are sent to <https://osv.dev>, unless `offline`.
"""

from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
from collections.abc import Callable, Iterator
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.request import Request, urlopen

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib  # pyright: ignore[reportMissingImports]

if TYPE_CHECKING:
    from pywui_cli.cli import Project

__all__ = ["Finding", "audit", "report"]

_GUIDE = "https://pywui.vercel.app/guide/security"


@dataclass(frozen=True)
class Finding:
    """Something to look at."""

    level: str
    """`error`: do not publish with it. `warning`: be sure that you want it."""
    where: str
    """A file of the project, with its line when there is one."""
    what: str
    fix: str


def _error(where: str, what: str, fix: str) -> Finding:
    return Finding("error", where, what, fix)


def _warning(where: str, what: str, fix: str) -> Finding:
    return Finding("warning", where, what, fix)


# --- the app config -------------------------------------------------------------


def _csp(value: Any) -> dict[str, list[str]]:
    """The directives of a CSP, which is a text or a table."""
    if isinstance(value, str):
        parts = [d.split() for d in value.split(";")]
        return {p[0].lower(): p[1:] for p in parts if p}
    if isinstance(value, dict):
        return {
            str(k): v.split() if isinstance(v, str) else [str(x) for x in v]
            for k, v in value.items()  # pyright: ignore[reportUnknownVariableType]
        }
    return {}


def _page(where: str, security: dict[str, Any]) -> Iterator[Finding]:
    csp = _csp(security.get("csp"))
    if not csp:
        yield _error(
            where,
            "the page has no CSP: a script injected in it can do anything",
            f"write `[app.security] csp`: {_GUIDE}",
        )
        return
    scripts = csp.get("script-src", csp.get("default-src"))
    if scripts is None:
        yield _error(
            where,
            "the CSP does not limit the scripts",
            "add `default-src 'self'` to it",
        )
    for source in scripts or []:
        if source in ("*", "http:", "https:", "data:", "'unsafe-inline'"):
            yield _error(
                where,
                f"the CSP lets the page run any script (`{source}`)",
                f"remove `{source}` from its `script-src` or `default-src`",
            )
        elif source.startswith("http://") and "localhost" not in source:
            yield _error(where, f"scripts without encryption: `{source}`", "use https")
        elif source == "'unsafe-eval'" or source.startswith("https://"):
            yield _warning(
                where,
                f"the CSP allows the scripts of `{source}`",
                "ship them in the app if you can",
            )
    for name in ("connect-src", "img-src", "media-src"):
        for source in csp.get(name, csp.get("default-src", [])):
            if source in ("*", "https:", "http:"):
                yield _warning(
                    where,
                    f"`{name}` allows every site: an injected script can send data out",
                    "name the sites that the page needs",
                )


def _config(where: str, config: dict[str, Any]) -> Iterator[Finding]:  # noqa: C901
    app: dict[str, Any] = config.get("app", {})
    security: dict[str, Any] = app.get("security", {})
    yield from _page(where, security)
    if security.get("dangerousDisableAssetCspModification"):
        yield _warning(
            where,
            "`dangerousDisableAssetCspModification` weakens the CSP",
            "remove it",
        )
    asset = security.get("assetProtocol", {})
    if asset.get("enable"):
        yield from _paths(where, "`assetProtocol`", asset.get("scope", []))
    for window in app.get("windows", []):
        if window.get("devtools"):
            yield _warning(
                where,
                f"the window `{window.get('label', 'main')}` has the web inspector, in the "
                "built app too",
                "remove `devtools = true`: `pywui dev` has it anyway",
            )
        if str(window.get("url", "")).startswith("http://"):
            yield _error(where, f"a window opens {window['url']}", "use https")
    plugins: dict[str, Any] = config.get("plugins", {})
    if "keyring" in plugins and "page" not in (plugins["keyring"] or {}):
        yield _warning(
            where,
            "the page can read every secret of `[plugins.keyring]`",
            "write `page = false`, or `page = true` if it needs them",
        )
    if "upload" in plugins:
        yield _warning(
            where,
            "`upload` lets the page send any file that the user can read",
            "send the files from Python if you can",
        )
    if "updater" in plugins:
        updater: dict[str, Any] = plugins["updater"] or {}
        if not updater.get("pubkey"):
            yield _error(
                where, "the updates have no `pubkey`", "run `pywui signer generate`"
            )
        if updater.get("dangerousInsecureTransportProtocol") or any(
            str(e).startswith("http://") for e in updater.get("endpoints", [])
        ):
            yield _error(where, "the updates come without encryption", "use https")


def _paths(where: str, name: str, scope: Any) -> Iterator[Finding]:
    """Scopes that give the whole disk, or the whole home."""
    allowed: Any = scope.get("allow", []) if isinstance(scope, dict) else scope
    for item in allowed:
        path = str(item.get("path", "") if isinstance(item, dict) else item)
        if re.fullmatch(r"(\$HOME|~|/|[A-Za-z]:[\\/])?[\\/]*\*\*?([\\/]\*)?", path):
            yield _error(
                where,
                f"{name} reaches `{path}`: every file of the user",
                "name the folder that the app needs, like `$APPDATA/**`",
            )


def _capabilities(root: Path, tauri_dir: Path) -> Iterator[Finding]:
    from pywui_cli.capabilities import list_capabilities  # noqa: PLC0415

    for cap in list_capabilities(tauri_dir):
        where = cap.path.relative_to(root).as_posix()
        text = cap.path.read_text("utf-8")
        data: dict[str, Any] = (
            json.loads(text) if cap.path.suffix == ".json" else tomllib.loads(text)
        )
        for url in data.get("remote", {}).get("urls", []):
            yield _warning(
                where,
                f"the site {url} can call the app",
                "give this only to a site that you control, with few permissions",
            )
        for permission in data.get("permissions", []):
            scoped = permission if isinstance(permission, dict) else {}
            name = str(scoped.get("identifier", permission))
            scope: Any = scoped.get("allow", [])
            if name in ("shell:allow-execute", "shell:allow-spawn") and not scope:
                yield _error(
                    where,
                    f"`{name}` without a scope",
                    "list the programs, and the `args` that they accept",
                )
            elif name.startswith("fs:"):
                yield from _paths(where, f"`{name}`", scope)
            elif name.startswith("http:") and any(
                re.match(r"https?://\*+(:\*)?(/|$)", str(u.get("url", u)))
                if isinstance(u, dict)
                else re.match(r"https?://\*+(:\*)?(/|$)", str(u))
                for u in scope
            ):
                yield _warning(where, f"`{name}` reaches every site", "name the sites")


# --- the files ------------------------------------------------------------------

_SECRETS = {
    "a private key": r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----",
    "a key of AWS": r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b",
    "a token of GitHub": r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{50,})",
    "a key of Anthropic": r"\bsk-ant-[A-Za-z0-9_-]{24,}",
    "a key of OpenAI": r"\bsk-(?:proj-)?[A-Za-z0-9_-]{32,}",
    "a key of Stripe": r"\b[sr]k_live_[A-Za-z0-9]{20,}",
    "a token of Slack": r"\bxox[abprs]-[A-Za-z0-9-]{20,}",
    "a token of PyPI": r"\bpypi-[A-Za-z0-9_-]{50,}",
}
_SECRET = re.compile(
    "|".join(f"(?P<k{i}>{pattern})" for i, pattern in enumerate(_SECRETS.values()))
)
_KEY_FILES = {".key", ".p12", ".pfx", ".keystore", ".jks", ".p8", ".mobileprovision"}
_SKIPPED = {
    *(".git", ".venv", "venv", "node_modules", "target", "dist", "__pycache__"),
    *(".gradle", "build", "graphify-out"),
}
_LARGE = 1_000_000


def _files(root: Path) -> list[Path]:
    """Those that Git has or would take; without Git, all but the usual folders."""
    listed = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=root,
        capture_output=True,
        check=False,
    )
    if listed.returncode == 0:
        names = listed.stdout.decode("utf-8", "surrogateescape").split("\0")
        return [p for n in names if n and (p := root / n).is_file()]
    found: list[Path] = []
    for folder, folders, files in os.walk(root):
        folders[:] = [f for f in folders if f not in _SKIPPED]
        found += [Path(folder, f) for f in files]
    return found


def _secrets(root: Path, files: list[Path]) -> Iterator[Finding]:
    names = list(_SECRETS)
    fix = (
        "remove it, and make a new one: Git keeps the old one, and an app can be opened"
    )
    for path in files:
        where = path.relative_to(root).as_posix()
        if path.suffix in _KEY_FILES or path.name == ".env":
            yield _error(where, "a file of secrets goes with the project", f"{fix}")
            continue
        try:
            if path.stat().st_size > _LARGE:
                continue
            text = path.read_text("utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for match in _SECRET.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            kind = names[int((match.lastgroup or "k0")[1:])]
            yield _error(f"{where}:{line}", f"{kind} is in the code", fix)


def _constant(value: ast.expr) -> bool:
    """A name in capitals, like `COLUMNS`: the app wrote it, nobody else."""
    return isinstance(value, ast.Name) and value.id.isupper()


class _Calls(ast.NodeVisitor):
    """Calls that become dangerous with what somebody else wrote."""

    def __init__(self, where: str) -> None:
        self.where = where
        self.found: list[Finding] = []

    def _add(self, node: ast.AST, what: str, fix: str) -> None:
        line = getattr(node, "lineno", 1)
        self.found.append(_warning(f"{self.where}:{line}", what, fix))

    def visit_Call(self, node: ast.Call) -> None:
        name = ast.unparse(node.func)
        first = node.args[0] if node.args else None
        options = {k.arg: k.value for k in node.keywords}

        def on(option: str, value: bool) -> bool:
            given = options.get(option)
            return isinstance(given, ast.Constant) and given.value is value

        built = isinstance(first, (ast.JoinedStr, ast.BinOp, ast.Name, ast.Call))
        if name in ("eval", "exec") and built:
            self._add(
                node, f"`{name}` runs a text", "never with what comes from outside"
            )
        elif (on("shell", True) or name == "os.system") and built:
            self._add(node, f"`{name}` runs a command of the shell", "give a list")
        elif on("verify", False):
            self._add(
                node, f"`{name}` accepts any certificate", "remove `verify=False`"
            )
        elif name in ("pickle.load", "pickle.loads"):
            self._add(
                node, f"`{name}` can run code", "use JSON for a file from outside"
            )
        elif (
            name.endswith((".execute", ".executemany"))
            and isinstance(first, ast.JoinedStr)
            and any(
                isinstance(v, ast.FormattedValue) and not _constant(v.value)
                for v in first.values
            )
        ):
            self._add(node, "values are written in the SQL", "use `?` parameters")
        self.generic_visit(node)


def _python(root: Path, files: list[Path]) -> Iterator[Finding]:
    for path in files:
        where = path.relative_to(root)
        if path.suffix != ".py" or {"tests", "scripts"} & set(where.parts):
            continue
        calls = _Calls(where.as_posix())
        try:
            calls.visit(ast.parse(path.read_text("utf-8")))
        except (SyntaxError, ValueError, OSError):
            continue
        yield from calls.found


# --- the packages ---------------------------------------------------------------


def _python_packages(root: Path) -> set[tuple[str, str]]:
    """`(name, version)` of what the app takes with it, from `uv.lock`."""
    lock = root / "uv.lock"
    packages: list[dict[str, Any]] = tomllib.loads(lock.read_text("utf-8")).get(
        "package", []
    )
    by_name: dict[str, list[dict[str, Any]]] = {}
    for package in packages:
        by_name.setdefault(package["name"], []).append(package)
    waiting = [
        p for p in packages if {"editable", "virtual"} & set(p.get("source", {}))
    ]
    seen: set[int] = set()
    found: set[tuple[str, str]] = set()
    while waiting:
        package = waiting.pop()
        if id(package) in seen:
            continue
        seen.add(id(package))
        if "registry" in package.get("source", {}):
            found.add((package["name"], package["version"]))
        # not `dev-dependencies`: they stay on this computer
        extras = package.get("optional-dependencies", {}).values()
        for needed in [
            *package.get("dependencies", []),
            *(d for e in extras for d in e),
        ]:
            waiting += by_name.get(needed["name"], [])
    return found


def _javascript_packages(lock: Path) -> set[tuple[str, str]]:
    """`(name, version)` of what the page takes with it, from `package-lock.json`."""
    packages: dict[str, Any] = json.loads(lock.read_text("utf-8")).get("packages", {})
    return {
        (path.rpartition("node_modules/")[2], str(package["version"]))
        for path, package in packages.items()
        if path and "version" in package and not package.get("dev")
    }


def _ask(url: str, body: Any = None) -> Any:
    data = None if body is None else json.dumps(body).encode()
    headers = {"Content-Type": "application/json", "User-Agent": "pywui-cli"}
    with urlopen(Request(url, data, headers), timeout=20) as answer:
        return json.load(answer)


def _known(
    where: str,
    ecosystem: str,
    packages: set[tuple[str, str]],
    ask: Callable[..., Any],
) -> Iterator[Finding]:
    """The published vulnerabilities of these versions."""
    listed = sorted(packages)
    for start in range(0, len(listed), 500):
        part = listed[start : start + 500]
        queries = [
            {"package": {"name": n, "ecosystem": ecosystem}, "version": v}
            for n, v in part
        ]
        results = ask("https://api.osv.dev/v1/querybatch", {"queries": queries})
        for (name, version), result in zip(part, results["results"]):
            ids = [v["id"] for v in result.get("vulns", [])]
            if ids:
                yield _known_one(where, name, version, ids, ask)


def _known_one(
    where: str, name: str, version: str, ids: list[str], ask: Callable[..., Any]
) -> Finding:
    fixed: set[str] = set()
    for vulnerability in ids[:20]:
        details = ask(f"https://api.osv.dev/v1/vulns/{vulnerability}")
        fixed |= {
            event["fixed"]
            for affected in details.get("affected", [])
            if affected.get("package", {}).get("name") == name
            for span in affected.get("ranges", [])
            if span.get("type") != "GIT"
            for event in span.get("events", [])
            if "fixed" in event
        }
    command = (
        f"uv lock --upgrade-package {name}"
        if where.endswith("uv.lock")
        else f"npm update {name}"
    )
    shown = ", ".join(ids[:3]) + (f" and {len(ids) - 3} more" if len(ids) > 3 else "")
    # nothing to do but wait: that must not stop a release
    level = _error if fixed else _warning
    return level(
        where,
        f"{name} {version} has known vulnerabilities: {shown}",
        f"{command} (fixed in {', '.join(sorted(fixed))})"
        if fixed
        else "no fixed version yet: read them on https://osv.dev",
    )


def _packages(project: Project, ask: Callable[..., Any] | None) -> Iterator[Finding]:
    root = project.root
    locks: list[tuple[Path, str, set[tuple[str, str]]]] = []
    if (root / "uv.lock").is_file():
        locks.append((root / "uv.lock", "PyPI", _python_packages(root)))
    else:
        yield _warning(
            "pyproject.toml",
            "no `uv.lock`: each build can take other versions of the packages",
            "run `uv lock`, and keep the file in Git",
        )
    javascript = project.frontend_dir / "package-lock.json"
    if javascript.is_file():
        locks.append((javascript, "npm", _javascript_packages(javascript)))
    elif (project.frontend_dir / "package.json").is_file():
        yield _warning(
            "package.json",
            "the packages of the page are not checked: only `package-lock.json` is read",
            "run the `audit` command of your package manager",
        )
    for lock, ecosystem, packages in locks:
        if ask is None:
            continue
        where = os.path.relpath(lock, root).replace(os.sep, "/")
        try:
            yield from _known(where, ecosystem, packages, ask)
        except (OSError, ValueError, KeyError) as e:
            yield _warning(
                where,
                f"the known vulnerabilities could not be read: {e}",
                "check your connection and try again, or use `--offline`",
            )


# --- all of it ------------------------------------------------------------------


def audit(
    project: Project, config: dict[str, Any], *, offline: bool = False
) -> list[Finding]:
    """What to look at in the project, the errors first."""
    root = project.root
    path = next(p for p in _config_files(project.tauri_dir) if p.is_file())
    where = os.path.relpath(path, root).replace(os.sep, "/")
    files = _files(root)
    found = [
        *_config(where, config),
        *_capabilities(root, project.tauri_dir),
        *_secrets(root, files),
        *_python(root, files),
        *_packages(project, None if offline else _ask),
    ]
    return sorted(dict.fromkeys(found), key=lambda f: f.level != "error")


def _config_files(tauri_dir: Path) -> list[Path]:
    names = ("app.toml", "Tauri.toml", "tauri.conf.json")
    return [tauri_dir / name for name in names]


def report(found: list[Finding], *, as_json: bool) -> str:
    """The findings, for a person or for a program."""
    if as_json:
        return json.dumps([asdict(f) for f in found], indent=2)
    lines = [f"{f.level}: {f.where}\n  {f.what}\n  -> {f.fix}" for f in found]
    errors = sum(f.level == "error" for f in found)
    summary = f"{errors} errors, {len(found) - errors} warnings"
    end = summary if found else "nothing found"
    return "\n".join(
        [*lines, f"{end}. It does not replace a review of your code: {_GUIDE}"]
    )
