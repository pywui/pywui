import { pyInvoke } from "pywui";
import "./style.css";

// written by hand: `gen-ts` imports `pywui_go`, which must not import its commands
type App = { name: string; address: string };
type Home = {
  recent: App[];
  link: string | null;
  shortcut: App | null;
  can_pin: boolean;
  versions: string;
};
const api = {
  home: () => pyInvoke<Home>("home"),
  scan: () => pyInvoke<string | null>("scan"),
  openApp: (address: string) => pyInvoke<null>("open_app", address),
  pin: (app: App) => pyInvoke<null>("pin", app),
  clearRecent: () => pyInvoke<null>("clear_recent"),
};

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const address = $<HTMLInputElement>("address");

function say(text: string, kind: "info" | "busy" | "error" = "info") {
  $("status").textContent = text;
  $("status").className = kind;
  $("status").hidden = !text;
}

/** One thing at a time: the page waits for the end of `action`. */
async function busy(action: () => Promise<void>) {
  document.body.inert = true;
  try {
    await action();
  } catch (e) {
    say(e instanceof Error ? e.message : String(e), "error");
    scrollTo({ top: 0 });
  } finally {
    document.body.inert = false;
  }
}

async function open(target: string, name = "the app") {
  say(`Opening ${name}… The first time may take a minute.`, "busy");
  scrollTo({ top: 0 });
  await api.openApp(target); // then the app starts again, with the other one
}

$("scan").onclick = () =>
  busy(async () => {
    say("");
    const found = await api.scan();
    if (found) await open(found);
  });

$("form").onsubmit = (e) => {
  e.preventDefault();
  address.blur(); // the keyboard hides the message
  busy(() => open(address.value));
};

$("clear").onclick = () =>
  busy(async () => {
    await api.clearRecent();
    $("recent").hidden = true;
  });

function row(app: App, canPin: boolean) {
  const text = document.createElement("span");
  const where = document.createElement("small");
  where.textContent = app.address.split("/")[0];
  text.append(app.name, where);
  const button = document.createElement("button");
  button.className = "row";
  button.append(text, document.querySelector(".chevron")!.cloneNode(true));
  button.onclick = () => busy(() => open(app.address, app.name));
  const item = document.createElement("li");
  item.append(button);
  if (canPin) {
    const pin = document.createElement("button");
    pin.className = "pin";
    pin.ariaLabel = `Add ${app.name} to the home screen`;
    pin.append($<HTMLTemplateElement>("pin-icon").content.cloneNode(true));
    pin.onclick = () => busy(async () => void (await api.pin(app)));
    item.append(pin);
  }
  return item;
}

api.home().then(({ recent, link, shortcut, can_pin, versions }) => {
  $("versions").textContent = versions;
  $("recent").hidden = recent.length === 0;
  $("apps").append(...recent.map((app) => row(app, can_pin)));
  if (shortcut) {
    busy(() => open(shortcut.address, shortcut.name));
  } else if (link) {
    address.value = link;
    $<HTMLDetailsElement>("manual").open = true;
    const [host, port] = link.split("/")[0].split(":");
    say(
      host === "127.0.0.1" // `go --usb`
        ? "Press Connect to open the app of the computer at the end of the cable."
        : port === "443" // the studio
          ? `Press Connect to open the app from ${host}. Only if it is yours: it gets the permissions of Pywui Go.`
          : `Press Connect to open the app of ${host}, if it is your computer.`,
    );
  }
}, (e) => say(String(e), "error"));
