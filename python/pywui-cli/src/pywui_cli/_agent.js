// What `pywui mcp` puts in the page of the app, in `pywui dev` only: see `_agent.py`.
(() => {
  if (window.top !== window || window.__pywuiAgent) return;
  const emit = (event, payload) =>
    window.__TAURI_INTERNALS__.invoke("plugin:event|emit", { event, payload }).catch(() => {});
  const show = (value) => {
    if (value instanceof Error) return value.stack?.includes(value.message) ? value.stack : `${value}\n${value.stack ?? ""}`;
    if (typeof value === "string") return value;
    try { return JSON.stringify(value) ?? String(value); } catch { return String(value); }
  };

  // --- the console, in the log ---
  const say = (kind, ...args) => emit("pywui-agent-log", { kind, text: args.map(show).join(" ").slice(0, 4000) });
  for (const kind of ["log", "info", "warn", "error"]) {
    const old = console[kind];
    console[kind] = (...args) => { old.apply(console, args); say(kind, ...args); };
  }
  addEventListener("error", (e) => say("error", e.error ?? e.message));
  addEventListener("unhandledrejection", (e) => say("error", "not caught:", e.reason));

  // --- an outline of the page ---
  const ACTIVE = "a[href],button,input:not([type=hidden]),select,textarea,summary,[onclick],[contenteditable=''],"
    + "[contenteditable=true],[tabindex]:not([tabindex='-1']),[role=button],[role=link],[role=tab],[role=menuitem],"
    + "[role=checkbox],[role=switch],[role=radio],[role=option]";
  const BLOCKS = "h1,h2,h3,h4,h5,h6,p,li,div,section,article,table,tr,td,th,ul,ol,dl,dt,dd,form,label,pre,img,video,canvas";
  const refs = new Map();
  let count = 0;
  const short = (text, max = 100) => {
    const line = String(text ?? "").replace(/\s+/g, " ").trim();
    return line.length > max ? line.slice(0, max) + "…" : line;
  };
  const visible = (e) => e.getClientRects().length > 0 && getComputedStyle(e).visibility !== "hidden";
  const roleOf = (e) => {
    const tag = e.localName;
    if (e.getAttribute("role")) return e.getAttribute("role");
    if (tag === "a") return "link";
    if (tag === "input") return ["button", "submit", "reset"].includes(e.type) ? "button" : `input ${e.type}`;
    return { summary: "button", textarea: "input text", select: "select" }[tag] ?? (tag === "button" ? tag : `<${tag}>`);
  };
  const nameOf = (e) => {
    const by = e.getAttribute("aria-labelledby");
    const field = /^(input|select|textarea)$/.test(e.localName);
    return short(e.getAttribute("aria-label") || (by && by.split(/\s+/).map((i) => document.getElementById(i)?.textContent).join(" "))
      || (field ? [...(e.labels ?? [])].map((l) => l.textContent).join(" ") || e.placeholder || e.name
        : e.innerText || e.querySelector("img[alt]")?.alt) || e.title || (e.type === "submit" ? e.value : ""));
  };
  const describe = (e) => {
    let ref = [...refs].find(([, r]) => r.deref() === e)?.[0];
    if (!ref) refs.set(ref = `e${++count}`, new WeakRef(e));
    let line = `[${ref}] ${roleOf(e)} "${nameOf(e)}"`;
    if (e.localName === "select") line += ` = "${short(e.selectedOptions[0]?.text)}" of ${show([...e.options].slice(0, 20).map((o) => short(o.text, 40)))}`;
    else if (e.type === "checkbox" || e.type === "radio") line += e.checked ? " (checked)" : " (not checked)";
    else if (e.type === "password") line += e.value ? " (filled)" : " (empty)";
    else if (/^(input|textarea)$/.test(e.localName) && !/^(button|submit|reset)$/.test(e.type)) line += ` = "${short(e.value)}"`;
    if (e.disabled || e.getAttribute("aria-disabled") === "true") line += " (disabled)";
    for (const state of ["selected", "expanded", "pressed", "checked", "current"]) {
      const value = e.getAttribute(`aria-${state}`);
      if (value && value !== "false") line += ` (${state})`;
    }
    if (e === document.activeElement) line += " (focused)";
    return line;
  };
  const outline = () => {
    for (const [ref, e] of refs) if (!e.deref()?.isConnected) refs.delete(ref);
    const lines = [];
    const walk = (node, depth) => {
      if (lines.length >= 500) return;
      const add = (text) => text && lines.push("  ".repeat(Math.min(depth, 12)) + text);
      if (node.nodeType === Node.TEXT_NODE) return add(short(node.data, 400));
      if (node.nodeType !== Node.ELEMENT_NODE || /^(script|style|noscript|template)$/.test(node.localName)) return;
      if (getComputedStyle(node).display !== "contents" && !visible(node)) return;
      const root = node.shadowRoot;
      if (node.matches(ACTIVE)) {
        add(describe(node));
        if (root || node.querySelector(ACTIVE)) for (const child of (root ?? node).childNodes) walk(child, depth + 1);
        return;
      }
      if (/^h[1-6]$/.test(node.localName) && !node.querySelector(ACTIVE)) return node.innerText.trim() && add("#".repeat(+node.localName[1]) + " " + short(node.innerText, 200));
      if (node.localName === "img") return add(`image "${short(node.alt)}"`);
      if (/^(canvas|video|iframe|svg)$/.test(node.localName)) return node.localName === "svg" ? undefined : add(`<${node.localName}>: see a screenshot`);
      if (!root && !node.querySelector(`${ACTIVE},${BLOCKS}`)) return add(short(node.innerText, 400));
      const box = /^(dialog|nav|main|header|footer|aside|form|table|ul|ol)$/.test(node.localName) || node.getAttribute("role");
      if (box) add(`${node.getAttribute("role") || node.localName}:`);
      for (const child of (root ?? node).childNodes) walk(child, depth + (box ? 1 : 0));
    };
    // beside the body: the red screen of an error, over the page
    for (const part of [...document.documentElement.children].reverse()) if (part !== document.head) walk(part, 0);
    if (lines.length >= 500) lines.push("… the rest is not shown");
    return `${document.title} — ${location.pathname}${location.search}${location.hash}, ${innerWidth}x${innerHeight}\n${lines.join("\n")}`;
  };

  // --- what a user does ---
  const find = (target) => {
    if (/^e\d+$/.test(target)) {
      const e = refs.get(target)?.deref();
      if (!e?.isConnected) throw new Error(`${target} is not in the page any more: read the page again`);
      return e;
    }
    const all = document.querySelectorAll(target);
    if (all.length !== 1) throw new Error(`${all.length} elements for the selector ${target}: it takes one`);
    return all[0];
  };
  const ready = (target) => {
    const e = find(target);
    if (e.disabled) throw new Error(`${target} is disabled`);
    e.scrollIntoView({ block: "center", inline: "center", behavior: "instant" });
    if (!visible(e)) throw new Error(`${target} is not visible`);
    return e;
  };
  const click = (target) => {
    const e = ready(target);
    const box = e.getBoundingClientRect();
    const at = { clientX: box.x + box.width / 2, clientY: box.y + box.height / 2 };
    let top = document.elementFromPoint(at.clientX, at.clientY);
    while (top?.shadowRoot && top !== e) {
      const inside = top.shadowRoot.elementFromPoint(at.clientX, at.clientY);
      if (!inside || inside === top) break;
      top = inside;
    }
    if (top && !e.contains(top) && !top.contains(e) && ![...(e.labels ?? [])].some((l) => l.contains(top)))
      throw new Error(`a user cannot click on ${target}: <${top.localName}> "${short(top.innerText, 60)}" is over it`);
    const options = { bubbles: true, cancelable: true, composed: true, view: window, detail: 1, button: 0, ...at };
    const mouse = { ...options, pointerId: 1, pointerType: "mouse", isPrimary: true };
    e.dispatchEvent(new PointerEvent("pointerdown", { ...mouse, buttons: 1 }));
    if (e.dispatchEvent(new MouseEvent("mousedown", { ...options, buttons: 1 }))) e.focus?.({ preventScroll: true });
    e.dispatchEvent(new PointerEvent("pointerup", mouse));
    e.dispatchEvent(new MouseEvent("mouseup", options));
    e.click ? e.click() : e.dispatchEvent(new MouseEvent("click", options));
  };
  const changed = (e) => {
    e.dispatchEvent(new InputEvent("input", { bubbles: true, composed: true }));
    e.dispatchEvent(new Event("change", { bubbles: true }));
  };
  const fill = (target, text) => {
    const e = ready(target);
    e.focus();
    if (e.localName === "select") {
      const option = [...e.options].find((o) => o.value === text || short(o.text) === text);
      if (!option) throw new Error(`no option ${show(text)}: ${show([...e.options].map((o) => short(o.text)))}`);
      e.value = option.value;
    } else if (/^(checkbox|radio|file|button|submit)$/.test(e.type)) {
      throw new Error(`nothing can be typed in ${roleOf(e)}` + (e.type === "file" ? "" : ": click on it"));
    } else if (/^(input|textarea)$/.test(e.localName)) {
      if (e.readOnly) throw new Error(`${target} is read-only`);
      // the setter of the browser: React watches the one of the element
      const proto = e.localName === "input" ? HTMLInputElement.prototype : HTMLTextAreaElement.prototype;
      Object.getOwnPropertyDescriptor(proto, "value").set.call(e, text);
      if (e.value !== text) { changed(e); throw new Error(`${roleOf(e)} does not take ${show(text)}: its value is ${show(e.value)}`); }
    } else if (e.isContentEditable) e.textContent = text;
    else throw new Error(`nothing can be typed in ${roleOf(e)}`);
    changed(e);
  };
  const press = (keys, target) => {
    if (target) ready(target).focus();
    const e = document.activeElement ?? document.body;
    const parts = keys === "+" ? ["+"] : keys.split("+");
    const key = parts.pop();
    const has = (...names) => parts.some((p) => names.includes(p.toLowerCase()));
    const options = { key, code: /^[a-z]$/i.test(key) ? `Key${key.toUpperCase()}` : key, bubbles: true, cancelable: true, composed: true,
      ctrlKey: has("ctrl", "control"), shiftKey: has("shift"), altKey: has("alt", "option"), metaKey: has("meta", "cmd", "command") };
    const goes = e.dispatchEvent(new KeyboardEvent("keydown", options));
    // what the browser does only for the keys of a real keyboard
    if (goes && key === "Enter" && !parts.length) {
      if (e.localName === "input" && e.form) e.form.requestSubmit();
      else if (e.matches("button,a[href],summary")) e.click();
    }
    if (goes && key === "Escape") document.querySelector("dialog[open]")?.requestClose?.();
    e.dispatchEvent(new KeyboardEvent("keyup", options));
  };
  const call = async (name, body) => {
    const data = new TextEncoder().encode(JSON.stringify(body ?? null));
    const answer = await window.__TAURI_INTERNALS__.invoke("plugin:pywui|pyfunc", data, { headers: { pyfunc: name } });
    if (!(answer instanceof ArrayBuffer)) return answer;
    try { return JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(answer)); } catch { return `${answer.byteLength} bytes`; }
  };

  // --- questions of Python ---
  const started = new Set();
  const answer = (id, value) => emit("pywui-agent", { id, ...value });
  window.__pywuiAgent = {
    outline, click, fill, press, call,
    async run(id, script) {
      started.add(id);
      try { answer(id, { text: show(await script()) }); } catch (e) { answer(id, { error: e instanceof Error ? `${e.name}: ${e.message}` : show(e) }); }
    },
    // a script with an error of syntax never runs, and says nothing
    check: (id) => started.delete(id) || answer(id, { error: "SyntaxError: the script cannot be read" }),
  };
})();
