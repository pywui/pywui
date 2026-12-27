# Release from GitHub or GitLab

Your project has to be [on GitHub](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github) or on GitLab. One command writes the file that builds your app on every system. Then one command releases a version.

```bash
uv run pywui ci --github       # once: .github/workflows/release.yml
uv run pywui release patch     # for each version
```

The second one writes the next version in the project, commits, tags and pushes. GitHub does the rest:

| Built on | Files in the release |
|---|---|
| macOS (Apple silicon, Intel) | a `.dmg` for each |
| Linux (x86_64) | `.AppImage` and `.deb` |
| Windows (x86_64) | the `-setup.exe` installer |
| Android | an `.apk`, and the `.aab` of Google Play when you have [your key](android-publish.md#your-key) |

When all of them have worked, a **draft** release with the files is in the *Releases* page of the project. Read it, and publish it.
A build that fails makes no release.

::: tip In a new project
`uvx pywui-cli new my-app --ci github` (or `gitlab`) writes the file at once.
:::

The file is yours: change it as you want. `pywui ci` never replaces it, unless you add `--force`. `--no-android` leaves Android out.
Two lines are ready to uncomment for Linux and Windows on ARM.

## Release a version

```bash
uv run pywui release patch     # 0.1.0 → 0.1.1
uv run pywui release minor     # 0.1.1 → 0.2.0
uv run pywui release major     # 0.2.0 → 1.0.0
uv run pywui release 1.4.0     # this one
uv run pywui release 0.1.0     # the first: the version the project already has
```

It writes the version in `app.toml`, `pyproject.toml` and `package.json`, commits, makes the tag `v0.1.1`, and pushes the branch and the
tag together. It asks before it does so (`-y`: it does not ask), and stops when you have changes that are not committed. With
`--no-push`, it only commits and tags.

To try the builds without a release: *Actions → Release → Run workflow*.

## The secrets

Nothing is needed to start: the first release works without any secret. The apps are then not signed, so macOS and Windows show
a warning when they are opened, the Android file is only a test, and the app cannot update itself.

```bash
uv run pywui ci secrets
```

sends the keys that are on your computer to the repository, with [`gh`](https://cli.github.com). It shows the names first, asks you, and
never prints a key.

| Secret | For | Made by |
|---|---|---|
| `PYWUI_SIGNING_PRIVATE_KEY`, `PYWUI_SIGNING_PRIVATE_KEY_PASSWORD` | [updates](../distribute/updates.md) | `pywui signer generate` |
| `ANDROID_KEYSTORE`, `ANDROID_KEYSTORE_PASSWORD` | [Android](android-publish.md#your-key) | `pywui android keystore` |

Those of Apple and Microsoft are paid certificates. Add them yourself, with `gh secret set NAME`:

| Secret | For |
|---|---|
| `APPLE_CERTIFICATE`, `APPLE_CERTIFICATE_PASSWORD`, `APPLE_ID`, `APPLE_PASSWORD`, `APPLE_TEAM_ID` | [macOS](../distribute/macos.md) |
| `WINDOWS_CERTIFICATE`, `WINDOWS_CERTIFICATE_PASSWORD` | [Windows](../distribute/windows.md) |

::: warning Android: always the same key
Without `ANDROID_KEYSTORE`, each release has another key, and a phone refuses to install a version over the previous one.
Send your key before you share the app.
:::

## The updates

With [updates](../distribute/updates.md) turned on, the release also has the signed files and one `latest.json` for all the systems. The
address to put in the app is:

::: code-group

```toml [GitHub]
[plugins.updater]
endpoints = ["https://github.com/me/my-app/releases/latest/download/latest.json"]
```

```toml [GitLab]
[plugins.updater]
endpoints = ["https://gitlab.com/me/my-app/-/releases/permalink/latest/downloads/latest.json"]
```

:::

On GitHub, the apps see the new version when you **publish** the draft, not before. The repository must be public: an installed app has
no account to read a private one.

## GitLab

```bash
uv run pywui ci --gitlab             # .gitlab-ci.yml
uv run pywui ci secrets --gitlab     # with `glab`
```

It builds for Linux, Windows and Android, and publishes the release at once: GitLab has no draft. The Macs of GitLab.com need a paid
plan: set the variable `PYWUI_MACOS` to `1` to use them.

::: warning New
The GitHub file has made real releases. The GitLab one has not run on GitLab.com yet:
[tell us](https://github.com/pywui/pywui/issues) if something is wrong.
:::

## iPhone

The file does not build the iPhone app: Apple wants an account, a certificate and a profile for it. Make it on your Mac with
`pywui ios build`: see [Real iPhone, App Store](ios-publish.md).

## When it fails

| You see | Do |
|---|---|
| `the tag is v0.2.0, and the version of app.toml 0.1.0` | the tag was made by hand: use `pywui release` |
| `commit your changes first` | `git commit`, then again |
| `the tag v0.2.0 exists` | a version is published once: take the next one |
| `the repository starts at ...` | the app is in a folder of a bigger repository: put the file at its top, with `working-directory` |
| `The job was not acquired by Runner` | GitHub has no free Mac at that moment: *Re-run failed jobs* |
| the Android build is a test APK | the secret `ANDROID_KEYSTORE` is missing: `pywui ci secrets` |
