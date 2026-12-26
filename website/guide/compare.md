# Pywui and the Others

There are several good ways to make an app. This page says when Pywui is a good choice, **and when it is not**. Checked in
December 2026, with the documentation of each project. Something is wrong or old?
[Tell us](https://github.com/pywui/pywui/issues).

| | You write | The screen is made of | Computers | Android | iPhone |
|---|---|---|---|---|---|
| **Pywui** | Python + a web page | the web view of the system | yes | yes | new |
| [Flet](https://flet.dev) | Python only | Flutter controls | yes | yes | yes |
| [BeeWare](https://beeware.org) (Toga) | Python only | the native controls of the system | yes | yes | yes |
| [pywebview](https://pywebview.flowrl.com) | Python + a web page | the web view of the system | yes | yes | no |
| [Tauri](https://tauri.app) | Rust + a web page | the web view of the system | yes | yes | yes |
| [Electron](https://www.electronjs.org) | JavaScript + a web page | Chromium, inside the app | yes | no | no |

## Take Pywui when

- **your code is in Python**, and you want its packages in the app: numpy, pandas, your own;
- **you know HTML and CSS**, or your team already has a page in React, Vue or Svelte;
- **you want one project** for computers and phones, with notifications, camera, GPS and work in the background from Python;
- you do not want to learn Rust, Kotlin or Swift.

## Take something else when

- **You do not want to write HTML or CSS.** Flet and BeeWare are made for that: the whole app is in Python.
- **You want the real buttons and lists of each system.** BeeWare uses them. A Pywui app is a web page that looks like them.
- **Every pixel must be the same everywhere.** Electron and Flet bring their own engine. With Pywui, as with Tauri, the page is
  shown by WebView2 on Windows, WebKit on macOS and Linux, a Chromium on Android: test on each one.
- **You want a tool that many people have used for years.** Electron is that one. Pywui is young, and its community is small:
  you may be the first to meet a problem.
- **Your code is in Rust, or the size matters most.** Take Tauri: a very small app can be under 1 MB, because there is no Python in it.
- **Your main target is the iPhone.** Ours was tested in the simulator, not on a real one.

## Pywui and Tauri

Pywui is built on [Tauri](https://tauri.app), and is not made by its team. Tauri opens the windows and talks to the system; Pywui puts Python in the
place of Rust, in the same process. Tauri can also start a Python program next to the app (a
[sidecar](https://v2.tauri.app/develop/sidecar/)): you then make that program for each system, and write how they talk. An
iPhone does not let an app start such a program.

## How big is an app?

The app of [the tutorial](tutorial-app.md), with Python inside: **18 MB** for the `.dmg` of a Mac, **21 MB** for the APK of Android. Packages add their
own size. For comparison, the Electron documentation says that
[most of its apps are over 100 MB](https://www.electronjs.org/docs/latest/why-electron), and Tauri says
[less than 600 KB](https://v2.tauri.app/start/) for a minimal app.
