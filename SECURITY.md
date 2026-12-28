# Security

## Report a vulnerability

Please do not open a public issue. Use
[a private report](https://github.com/pywui/pywui/security/advisories/new) instead: only the maintainers read it.

Say which version and which system, what an attacker can do, and how to see it: a small app or a few lines of code help most.

You get an answer in the report. Once the fix is published, the changelog tells it, with your name if you want.

## Versions

Only the last version of `pywui`, `pywui-core`, `pywui-cli` and of the npm package `pywui` gets security fixes. An app that is
already installed keeps the Pywui it was built with: build it again and send an update.

## What is a vulnerability

- The page does something that [the security guide](https://pywui.vercel.app/guide/security) says it cannot: read a file, call a
  command or a plugin that it was not given.
- Another app, a web site or a computer of the network reaches an app made with Pywui, or runs code in it.
- An update that is not signed with the key of the app is installed.
- `pywui` builds an app with a package that is not the one of `uv.lock`.

These are known, and are not:

- The code of an app can be read by who has the app, as in any language: keep secrets on a server.
- `pywui dev` and `pywui go` are for a network that you trust: nothing is encrypted there.

A vulnerability of [Tauri](https://github.com/tauri-apps/tauri/security), of Python or of a package is better reported to them.
Tell us too if Pywui has to change.
