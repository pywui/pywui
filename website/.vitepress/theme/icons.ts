// The icons of the home page, inlined: Lucide (ISC) for the features, Simple Icons (CC0) for the brands.
import archive from "lucide-static/icons/archive.svg?raw";
import arrow from "lucide-static/icons/arrow-right.svg?raw";
import bell from "lucide-static/icons/bell.svg?raw";
import book from "lucide-static/icons/book-open.svg?raw";
import bot from "lucide-static/icons/bot.svg?raw";
import camera from "lucide-static/icons/camera.svg?raw";
import check from "lucide-static/icons/check.svg?raw";
import clipboard from "lucide-static/icons/clipboard.svg?raw";
import code from "lucide-static/icons/code-xml.svg?raw";
import compass from "lucide-static/icons/compass.svg?raw";
import copy from "lucide-static/icons/copy.svg?raw";
import cpu from "lucide-static/icons/cpu.svg?raw";
import database from "lucide-static/icons/database.svg?raw";
import dialog from "lucide-static/icons/message-square-more.svg?raw";
import download from "lucide-static/icons/download.svg?raw";
import fingerprint from "lucide-static/icons/fingerprint.svg?raw";
import folder from "lucide-static/icons/folder.svg?raw";
import globe from "lucide-static/icons/globe.svg?raw";
import heart from "lucide-static/icons/heart.svg?raw";
import key from "lucide-static/icons/key-round.svg?raw";
import keyboard from "lucide-static/icons/keyboard.svg?raw";
import link from "lucide-static/icons/link.svg?raw";
import log from "lucide-static/icons/scroll-text.svg?raw";
import page from "lucide-static/icons/layout-template.svg?raw";
import pin from "lucide-static/icons/map-pin.svg?raw";
import power from "lucide-static/icons/power.svg?raw";
import puzzle from "lucide-static/icons/puzzle.svg?raw";
import screen from "lucide-static/icons/smartphone.svg?raw";
import single from "lucide-static/icons/copy-check.svg?raw";
import terminal from "lucide-static/icons/terminal.svg?raw";
import timer from "lucide-static/icons/timer.svg?raw";
import update from "lucide-static/icons/refresh-cw.svg?raw";
import vibrate from "lucide-static/icons/vibrate.svg?raw";
import window from "lucide-static/icons/app-window.svg?raw";

import android from "simple-icons/icons/android.svg?raw";
import apple from "simple-icons/icons/apple.svg?raw";
import github from "simple-icons/icons/github.svg?raw";
import javascript from "simple-icons/icons/javascript.svg?raw";
import linux from "simple-icons/icons/linux.svg?raw";
import npm from "simple-icons/icons/npm.svg?raw";
import preact from "simple-icons/icons/preact.svg?raw";
import pypi from "simple-icons/icons/pypi.svg?raw";
import python from "simple-icons/icons/python.svg?raw";
import react from "simple-icons/icons/react.svg?raw";
import solid from "simple-icons/icons/solid.svg?raw";
import svelte from "simple-icons/icons/svelte.svg?raw";
import vue from "simple-icons/icons/vuedotjs.svg?raw";

const windows = '<svg viewBox="0 0 24 24"><path d="M2 2h9.5v9.5H2zM12.5 2H22v9.5h-9.5zM2 12.5h9.5V22H2zM12.5 12.5H22V22h-9.5z"/></svg>';

const line = {
  archive, arrow, bell, book, bot, camera, check, clipboard, code, compass, copy, cpu, database, dialog, download,
  fingerprint, folder, globe, heart, key, keyboard, link, log, page, pin, power, puzzle, screen, single, terminal, timer,
  update, vibrate, window,
};
const brand = { android, apple, github, javascript, linux, npm, preact, pypi, python, react, solid, svelte, vue, windows };

export type IconName = keyof typeof line | keyof typeof brand;

// the text next to an icon says what it is: nothing to read twice, and no size of its own
const clean = (svg: string) =>
  svg.replace(/<!--.*?-->/gs, "").replace(/<title>.*?<\/title>/s, "")
    .replace(/<svg[^>]*>/s, (tag) => tag.replace(/\s(width|height|class|role)="[^"]*"/g, "").replace("<svg", '<svg width="18" height="18"')).trim();

export const icons = Object.fromEntries([
  ...Object.entries(line).map(([name, svg]) => [name, clean(svg)]),
  ...Object.entries(brand).map(([name, svg]) => [name, clean(svg).replace("<svg", '<svg fill="currentColor"')]),
]) as Record<IconName, string>;
