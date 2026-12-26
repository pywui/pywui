# Using Unreleased Commits

All Pywui packages support installation from the [Git repository](https://github.com/pywui/pywui) via branch, commit `SHA`, or PR (pull request).

## Install Rust crate from source

> ref: <https://doc.rust-lang.org/cargo/reference/overriding-dependencies.html#the-patch-section>

Append this to your `Cargo.toml` file:

```toml
[patch.crates-io]
pywui = { git = "https://github.com/pywui/pywui.git", branch = "main" }
pywui-core = { git = "https://github.com/pywui/pywui.git", branch = "main" }
pywui-ipc = { git = "https://github.com/pywui/pywui.git", branch = "main" }
# other Pywui crates which you need, e.g. `pywui-pyo3-utils` ...
```

The keys are the crates.io package names (`pywui`, ...), not the renamed dependency names (`pywui`, ...) of your `[dependencies]`.
This will force all your dependencies to use these crates from Git instead of `crates.io`.

## Install Python package from source

> ref: <https://docs.astral.sh/uv/concepts/projects/dependencies/#dependency-sources>

Append this to your `pyproject.toml` file:

```toml
[tool.uv.sources]
pywui = { git = "https://github.com/pywui/pywui.git", branch = "main", subdirectory = "python/pywui" }
pywui = { git = "https://github.com/pywui/pywui.git", branch = "main", subdirectory = "python/pywui" }
pywui-cli = { git = "https://github.com/pywui/pywui.git", branch = "main", subdirectory = "python/pywui-cli" }
# only the packages which you need ...
```

::: warning
`pywui` built from source compiles its Rust extension module, so it needs the [Rust prerequisites](index.md).
:::

::: tip
You can check the `[tool.uv.workspace]` section in [pyproject.toml] to find the `subdirectory` for each package.

[pyproject.toml]: https://github.com/pywui/pywui/blob/main/pyproject.toml
:::

## Install JS package from source

> Inspired by: <https://vite.dev/guide/#using-unreleased-commits>

Thanks to <https://pkg.pr.new/>, you can install JS package from specific branch, commit `SHA`, or PR with:

```bash
# or pnpm, yarn, bun, whatever
npm i https://pkg.pr.new/pywui@main
```

::: tip
To replace the `pywui` version used by dependencies transitively, you should use [npm overrides] or [pnpm overrides].

[npm overrides]: https://docs.npmjs.com/cli/v11/configuring-npm/package-json#overrides
[pnpm overrides]: https://pnpm.io/settings#overrides
:::

