<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref } from "vue";
import { withBase } from "vitepress";
import Helio from "./Helio.vue";
import Icon from "./Icon.vue";
import type { IconName } from "./icons";
import { minute } from "./helio";
import type { Platform } from "./scene";

const CREATE = "uvx pywui-cli new my-app";

// ---------------------------------------------------------------- copy
const copied = ref("");
async function copy(text: string) {
  await navigator.clipboard.writeText(text);
  copied.value = text;
  setTimeout(() => (copied.value = ""), 1500);
}

// ---------------------------------------------------------------- walkthrough
// highlighted at build time by Shiki (see walkthrough.data.ts)
import { data as steps } from "./walkthrough.data";
const step = ref(0);

// ---------------------------------------------------------------- batteries
type Plugin = { icon: IconName; name: string; what: string; link: string };
const everywhere: Plugin[] = [
  { icon: "dialog", name: "Dialogs", what: "Open, save, ask", link: "/guide/plugins" },
  { icon: "bell", name: "Notifications", what: "With buttons, or later", link: "/guide/plugins" },
  { icon: "folder", name: "Files", what: "Read, write, watch", link: "/guide/files-assets" },
  { icon: "database", name: "SQLite", what: "With migrations", link: "/guide/sql" },
  { icon: "archive", name: "Store", what: "Settings that stay", link: "/guide/store" },
  { icon: "clipboard", name: "Clipboard", what: "Text and pictures", link: "/guide/plugins" },
  { icon: "globe", name: "HTTP", what: "Without CORS", link: "/guide/plugins" },
  { icon: "link", name: "Deep links", what: "my-app://...", link: "/guide/plugins" },
  { icon: "log", name: "Logs", what: "Files, and a live view", link: "/reference/python/pywui.log" },
];
const computers: Plugin[] = [
  { icon: "update", name: "Updates", what: "Signed, in the background", link: "/distribute/updates" },
  { icon: "window", name: "Windows", what: "Position remembered", link: "/guide/multi-window" },
  { icon: "keyboard", name: "Global shortcuts", what: "From any app", link: "/guide/plugins" },
  { icon: "power", name: "Autostart", what: "With the session", link: "/guide/plugins" },
  { icon: "single", name: "Single instance", what: "Opened once", link: "/guide/plugins" },
  { icon: "key", name: "Keyring", what: "Secrets of the system", link: "/reference/python/pywui.keyring" },
];
const phones: Plugin[] = [
  { icon: "camera", name: "Camera", what: "Photos and videos", link: "/guide/android-hardware#camera" },
  { icon: "pin", name: "Location", what: "GPS, once or live", link: "/guide/android-hardware#location" },
  { icon: "compass", name: "Sensors", what: "Gyroscope, light...", link: "/guide/android-hardware#sensors" },
  { icon: "fingerprint", name: "Fingerprint, Face ID", what: "Ask who it is", link: "/guide/android-hardware#fingerprint" },
  { icon: "timer", name: "Background", what: "When the app is closed", link: "/guide/android-background" },
  { icon: "vibrate", name: "Device", what: "Battery, vibration, share", link: "/guide/android-hardware#device" },
  { icon: "screen", name: "Screen", what: "Bars, fullscreen, rotation", link: "/guide/android-customize#while-the-app-runs" },
];
const groups = [
  { title: "On every screen", plugins: everywhere },
  { title: "On phones", plugins: phones },
  { title: "On computers", plugins: computers },
];
const frameworks: [IconName, string][] = [
  ["javascript", "Vanilla"], ["react", "React"], ["vue", "Vue"], ["svelte", "Svelte"], ["solid", "Solid"], ["preact", "Preact"],
];

// ---------------------------------------------------------------- hero, in 3D (scene.ts)
const canvas = ref<HTMLCanvasElement>();
const state = ref<"waiting" | "ready" | "no3d">("waiting");
const platforms: { id: Platform; icon: IconName; name: string; link: string }[] = [
  { id: "macos", icon: "apple", name: "macOS", link: "/distribute/macos" },
  { id: "windows", icon: "windows", name: "Windows", link: "/distribute/windows" },
  { id: "linux", icon: "linux", name: "Linux", link: "/distribute/linux" },
  { id: "android", icon: "android", name: "Android", link: "/guide/android" },
  { id: "ios", icon: "apple", name: "iPhone", link: "/guide/ios" },
];
const laptop = ref<HTMLElement>(), android = ref<HTMLElement>(), iphone = ref<HTMLElement>();
const os = ref("macos"); // the buttons of the window
const open = ref(false); // the apps have started
let hero: ReturnType<typeof import("./scene").mount> | undefined;
let gone = false, clock = 0;

function show(p: Platform | null) {
  if (p === "macos" || p === "windows" || p === "linux") os.value = p;
  hero?.show(p);
}

onMounted(async () => {
  try {
    const { mount } = await import("./scene"); // three.js: not in the way of the page
    await nextTick();
    if (gone) return;
    const screens = { computer: laptop.value!, android: android.value!, iphone: iphone.value! };
    hero = mount(canvas.value!, screens, () => (state.value = "ready"));
    setTimeout(() => (open.value = true), 1100);
    clock = window.setInterval(() => document.hidden || minute(), 1000);
  } catch {
    state.value = "no3d"; // no WebGL: a picture
  }
});
onBeforeUnmount(() => { gone = true; clearInterval(clock); hero?.stop(); });
</script>

<template>
  <div class="pt-home">
    <!-- hero -->
    <section class="hero">
      <h1 class="headline">Build apps for every screen,<br />in Python.</h1>
      <p class="sub">
        Write the logic in Python and the page with any web framework. The same project runs on
        desktop and mobile, each with its own look. No Rust to install.
      </p>
      <button class="cmd" @click="copy(CREATE)" :aria-label="`Copy: ${CREATE}`">
        <span class="dollar">$</span> {{ CREATE }}
        <span class="copy"><Icon :name="copied === CREATE ? 'check' : 'copy'" />{{ copied === CREATE ? "copied" : "copy" }}</span>
      </button>
      <div class="actions">
        <a class="btn metal" :href="withBase('/guide/quick-start')"><Icon name="book" />Documentation</a>
        <a class="btn dark" href="https://pywui-hub.vercel.app/studio"><Icon name="code" />Try it in your browser</a>
      </div>
      <div class="stage" :class="state">
        <canvas v-show="state !== 'no3d'" ref="canvas" role="img"
          aria-label="Helio, an example app for a solar house: on a laptop with a sidebar, on an Android phone and an iPhone with tabs" />
        <div v-show="state !== 'no3d'" class="screens" aria-hidden="true">
          <div ref="laptop"><Helio device="desktop" :os="os" :open="open" /></div>
          <div ref="android"><Helio device="android" :open="open" /></div>
          <div ref="iphone"><Helio device="ios" :open="open" /></div>
        </div>
        <img v-if="state === 'no3d'" :src="withBase('/hero.jpg')" alt="Helio, an example app for a solar house, on a laptop, an Android phone and an iPhone" />
      </div>
      <nav class="platforms" aria-label="Guides by platform" @pointerleave="show(null)">
        <a v-for="p in platforms" :key="p.id" :href="withBase(p.link)"
          @pointerenter="show(p.id)" @focus="show(p.id)" @blur="show(null)"><Icon :name="p.icon" />{{ p.name }}</a>
      </nav>
    </section>

    <!-- how it works -->
    <section class="block">
      <h2 class="title">One process. No overhead.</h2>
      <div class="flow">
        <div class="node"><b><Icon name="page" />Your page</b><span>React · Vue · Svelte · ...<br />in the system webview</span></div>
        <div class="arrow"><span>pyInvoke() <i>→</i></span><span><i>←</i> events</span></div>
        <div class="node"><b><Icon name="cpu" />Pywui</b><span>windows, menus, tray, phone<br />features, already compiled</span></div>
        <div class="arrow"><span>commands <i>→</i></span><span><i>←</i> answers</span></div>
        <div class="node py"><b><Icon name="python" />Your Python</b><span>async commands,<br />Pydantic models</span></div>
      </div>
      <p class="note">No Chromium to ship, no local HTTP server, no subprocess: calls go straight to your Python functions.</p>
    </section>

    <!-- demo -->
    <section class="block oss">
      <h2 class="title">One app, 46 seconds.</h2>
      <Clip src="/demo.mp4" label="The code of a small app, then the app on a Mac, on Android and on an iPhone" />
      <div class="actions">
        <a class="btn metal" :href="withBase('/guide/tutorial-app')"><Icon name="book" />Make this app</a>
        <a class="btn dark" :href="withBase('/guide/compare')">Pywui and the others</a>
      </div>
    </section>

    <!-- walkthrough -->
    <section class="block">
      <h2 class="title">Your first app.</h2>
      <div class="term">
        <div class="tabs" role="tablist">
          <button v-for="(s, i) in steps" :key="s.tab" role="tab" :aria-selected="i === step"
            :class="{ on: i === step }" @click="step = i">{{ s.tab }}</button>
        </div>
        <div class="bar"><i /><i /><i /><span>{{ steps[step].file }}</span></div>
        <div class="code" v-html="steps[step].html" />
      </div>
    </section>

    <!-- batteries -->
    <section class="block">
      <div class="row-head">
        <h2 class="title">Batteries included.</h2>
        <a :href="withBase('/guide/plugins')">Browse plugins →</a>
      </div>
      <div v-for="g in groups" :key="g.title" class="group">
        <h3>{{ g.title }}</h3>
        <div class="grid">
          <a v-for="p in g.plugins" :key="p.name" :href="withBase(p.link)" class="chip">
            <Icon :name="p.icon" /><span><b>{{ p.name }}</b><small>{{ p.what }}</small></span>
          </a>
        </div>
      </div>
      <a :href="withBase('/guide/write-a-plugin')" class="own"><Icon name="puzzle" />Write your own, in Python</a>
      <p class="note">Plugins, apps and templates made by others are on <a href="https://pywui-hub.vercel.app">Pywui Hub</a>.</p>
      <div class="fw">
        <span>Any frontend:</span>
        <b v-for="[icon, f] in frameworks" :key="f"><Icon :name="icon" />{{ f }}</b>
      </div>
    </section>

    <!-- showcase -->
    <section class="block oss">
      <h2 class="title">Built with it.</h2>
      <p>
        <b>Video Downloader</b>: search, watch and save videos, in Python with yt-dlp and a
        React UI. An installer of about 35 MB for macOS, Linux and Windows, that updates itself in the
        background, and an APK for Android. Its source is an example of the repository.
      </p>
      <div class="actions">
        <a class="btn metal" href="https://github.com/pywui/pywui/releases/tag/demo/video-downloader/v0.5.0"><Icon name="download" />Download the app</a>
        <a class="btn dark" href="https://github.com/pywui/pywui/tree/main/examples/video-downloader"><Icon name="code" />Read the code</a>
      </div>
      <p style="margin-top: 48px">
        <b>Vision</b>: plates, QR codes, objects and faces, live from the camera, with OpenCV and ONNX
        Runtime. On a computer and on a phone, without the internet.
      </p>
      <div class="actions">
        <a class="btn metal" href="https://github.com/pywui/pywui/releases/tag/demo/vision/v0.1.0"><Icon name="download" />Download the app</a>
        <a class="btn dark" :href="withBase('/guide/live-ai')"><Icon name="code" />See how it is made</a>
      </div>
    </section>

    <!-- open source -->
    <section class="block oss">
      <h2 class="title">Independent, open source.</h2>
      <p>
        Pywui is Apache-2.0 licensed, a community fork of
        <a href="https://github.com/pytauri/pytauri">pytauri</a> by Sean Wang, built on
        <a href="https://tauri.app">Tauri</a> and <a href="https://pyo3.rs">PyO3</a>.
        A star or a pull request keeps it moving.
      </p>
      <div class="actions">
        <a class="btn metal" href="https://github.com/pywui/pywui"><Icon name="github" />Star on GitHub</a>
        <a class="btn dark" :href="withBase('/advanced/contributing')"><Icon name="heart" />Contribute</a>
      </div>
    </section>

    <!-- get started -->
    <section class="block end">
      <h2 class="title">Get started.</h2>
      <button class="cmd" @click="copy(CREATE)">
        <span class="dollar">$</span> {{ CREATE }}
        <span class="copy"><Icon :name="copied === CREATE ? 'check' : 'copy'" />{{ copied === CREATE ? "copied" : "copy" }}</span>
      </button>
    </section>

    <footer class="foot">
      <div>
        <h3>Guide</h3>
        <a :href="withBase('/guide/quick-start')">Quick Start</a>
        <a :href="withBase('/guide/commands')">Commands</a>
        <a :href="withBase('/guide/plugins')">Plugins</a>
        <a :href="withBase('/guide/android')">Android</a>
        <a :href="withBase('/guide/ios')">iPhone and iPad</a>
        <a :href="withBase('/distribute/')">Distribute</a>
      </div>
      <div>
        <h3>Reference</h3>
        <a :href="withBase('/reference/cli')">CLI</a>
        <a :href="withBase('/reference/config')">Configuration</a>
        <a :href="withBase('/reference/python/pywui')">Python API</a>
        <a :href="withBase('/reference/rust')">Rust API</a>
      </div>
      <div>
        <h3>For agents</h3>
        <a :href="withBase('/guide/ai-agents')">Agent skill</a>
        <a href="/skills/pywui/SKILL.md" target="_self">SKILL.md</a>
        <a href="/llms.txt" target="_self">llms.txt</a>
      </div>
      <div>
        <h3>Community</h3>
        <a href="https://pywui-hub.vercel.app/studio">Studio</a>
        <a href="https://pywui-hub.vercel.app">Hub</a>
        <a href="https://github.com/pywui/pywui"><Icon name="github" />GitHub</a>
        <a href="https://github.com/pywui/pywui/issues">Issues</a>
        <a href="https://pypi.org/project/pywui/"><Icon name="pypi" />PyPI</a>
        <a href="https://www.npmjs.com/package/pywui"><Icon name="npm" />npm</a>
      </div>
      <p class="copyright">© 2026 Pywui · Apache-2.0 · Not affiliated with the Tauri project.</p>
    </footer>
  </div>
</template>

<style scoped>
.pt-home {
  --bg: #07080b; --fg: #f4f6fa; --muted: #9aa3b2; --line: #1f2430;
  --blue: #5a9fd4; --yellow: #ffd43b;
  background: radial-gradient(ellipse 80% 50% at 50% 0%, #0d1320 0%, var(--bg) 70%);
  color: var(--fg); min-height: 100vh; overflow: hidden;
}
section { max-width: 1080px; margin: 0 auto; padding: 0 24px; }

/* hero */
.hero { text-align: center; padding-top: 32px; padding-bottom: 72px; }
.headline { margin: 0; border: 0; padding: 0; font-size: clamp(34px, 5vw, 62px); line-height: 1.04; font-weight: 650; letter-spacing: -0.04em; color: var(--fg); text-wrap: balance; }
.stage { position: relative; height: clamp(250px, min(44vw, 100svh - 490px), 560px); margin-top: 4px; }
.stage canvas { position: absolute; inset: 0 auto auto 50%; width: min(100vw, 1440px); height: 100%; transform: translateX(-50%); opacity: 0; transition: opacity .4s; }
.stage .screens { position: absolute; top: 0; left: 50%; margin-left: calc(min(100vw, 1440px) / -2); width: min(100vw, 1440px); height: 100%; overflow: hidden; opacity: 0; transition: opacity .4s; }
.stage .screens > div { position: absolute; top: 0; left: 0; transform-origin: 0 0; will-change: transform; }
.stage.ready canvas, .stage.ready .screens { opacity: 1; }
.stage img { height: 100%; max-width: 100%; margin: 0 auto; object-fit: contain; }
.platforms { display: flex; flex-wrap: wrap; justify-content: center; gap: 4px; }
@media (max-width: 640px) { .platforms { gap: 0; margin: 0 -16px; } }
.platforms a { display: inline-flex; align-items: center; gap: 8px; padding: 10px 18px; border-radius: 999px; color: var(--muted); font-size: 16px; font-weight: 500; text-decoration: none; transition: color .15s, background .15s; }
.platforms a:hover, .platforms a:focus-visible { color: var(--fg); background: #171c27; }
@media (max-width: 640px) { .pt-home .cmd { min-width: 0; max-width: 100%; font-size: 13px; } .pt-home .copy { padding-left: 8px; } .platforms a { gap: 6px; padding: 12px 9px; font-size: 14.5px; } }
.cmd { white-space: nowrap; }
.sub { max-width: 600px; margin: 18px auto 24px; color: var(--muted); font-size: 16px; line-height: 1.6; }

.cmd {
  display: inline-flex; align-items: center; gap: 10px; min-width: 320px;
  padding: 12px 16px; background: #000; border: 1px solid var(--line); color: var(--fg);
  font: 14px var(--vp-font-family-mono); cursor: pointer; text-align: left;
}
.cmd:hover { border-color: #3a4254; }
.dollar { color: var(--muted); }
.copy { display: inline-flex; align-items: center; gap: 6px; margin-left: auto; padding-left: 24px; font-size: 12px; color: var(--muted); }
.actions { display: flex; gap: 12px; justify-content: center; margin-top: 16px; flex-wrap: wrap; }
.btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 9px;
  min-width: 156px; padding: 11px 20px; font: 600 13px var(--vp-font-family-mono);
  text-decoration: none; border: 1px solid #000; letter-spacing: 0.02em; transition: filter .15s;
}
.btn:hover { filter: brightness(1.12); }
.metal { color: #0b0d12; background: linear-gradient(100deg, #9da5b1 0%, #f5f7fa 30%, #b8c0cb 55%, #eef1f5 80%, #a3abb7 100%); box-shadow: inset 0 1px 0 #fff; }
.dark { color: #f4f6fa; background: linear-gradient(100deg, #161a22 0%, #3a404c 35%, #1a1e27 60%, #2c313c 100%); border-color: #2a2f3a; }

/* blocks */
.block { padding-top: 64px; padding-bottom: 64px; text-align: center; }
.title { margin: 0 0 28px; border: 0; padding: 0; font-size: clamp(26px, 3.4vw, 38px); font-weight: 600; letter-spacing: -0.03em; color: var(--fg); }
.row-head { display: flex; flex-direction: column; align-items: center; gap: 0; margin-bottom: 28px; }
.row-head .title { margin-bottom: 8px; }
.row-head a { font-size: 14px; }
.row-head a, .oss p a { color: var(--blue); text-decoration: none; }

.flow { display: grid; grid-template-columns: 1fr auto 1fr auto 1fr; gap: 12px; align-items: center; }
.node { border: 1px solid var(--line); background: #0c0f15; padding: 22px; display: grid; gap: 6px; }
.node b { display: flex; align-items: center; gap: 9px; font-size: 16px; }
.node b .icon { color: var(--blue); }
.node.py b .icon { color: var(--yellow); }
.node span { color: var(--muted); font-size: 13px; line-height: 1.5; }
.node.py { border-color: rgba(255, 212, 59, 0.35); box-shadow: 0 0 40px rgba(255, 212, 59, 0.06); }
.arrow { color: var(--muted); font: 12px var(--vp-font-family-mono); text-align: center; line-height: 1.8; }
.note { color: var(--muted); margin-top: 20px; font-size: 15px; }
.note a { color: var(--blue); text-decoration: none; }
.flow, .term { text-align: left; }
.arrow span { display: block; }
.arrow i { display: inline-block; font-style: normal; }
@media (max-width: 760px) {
  .flow { grid-template-columns: 1fr; gap: 10px; }
  .arrow { display: flex; justify-content: center; gap: 28px; }
  .arrow i { transform: rotate(90deg); }
}

.term { border: 1px solid var(--line); background: #05060a; }
.tabs { display: flex; overflow-x: auto; border-bottom: 1px solid var(--line); }
.tabs button { padding: 12px 18px; color: var(--muted); font: 13px var(--vp-font-family-mono); border-bottom: 2px solid transparent; }
.tabs button.on { color: var(--fg); border-bottom-color: var(--yellow); }
.tabs button:hover { color: var(--fg); }
.bar { display: flex; align-items: center; gap: 6px; padding: 10px 16px; color: var(--muted); font: 12px var(--vp-font-family-mono); }
.bar i { width: 10px; height: 10px; border-radius: 50%; background: #2a2f3a; }
.bar span { margin-left: 10px; }
.code { min-height: 330px; }
.code :deep(pre) { margin: 0; padding: 8px 20px 24px; overflow-x: auto; background: transparent !important; font: 14px/1.75 var(--vp-font-family-mono); }
.code :deep(code) { font-family: inherit; }
.code :deep(.line.out), .code :deep(.line.out span) { color: #7d8797 !important; }
/* nudge the GitHub theme towards our palette: keywords blue, strings yellow */
.code :deep(span[style*="#FF7B72"]) { color: #79b8ff !important; }
.code :deep(span[style*="#A5D6FF"]) { color: #ffd43b !important; }

.group { max-width: 980px; margin: 0 auto 28px; text-align: left; }
.group h3 { margin: 0 0 10px; font-size: 14px; font-weight: 500; color: var(--muted); }
.grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }
.chip { display: flex; align-items: center; gap: 14px; min-width: 0; background: #0a0c11; border: 1px solid var(--line); border-radius: 8px; padding: 14px 16px; color: var(--fg); text-decoration: none; transition: background .15s, border-color .15s; }
.chip:hover, .chip:focus-visible { background: #121621; border-color: #3a4254; color: var(--fg); }
.chip .icon { font-size: 19px; color: var(--yellow); }
.chip span:last-child { min-width: 0; }
.chip b { display: block; font-size: 14.5px; font-weight: 550; line-height: 1.35; }
.chip small { display: block; color: var(--muted); font-size: 13px; line-height: 1.4; }
.own { display: inline-flex; align-items: center; gap: 8px; padding: 12px; color: var(--blue); font-size: 14.5px; text-decoration: none; }
.own:hover { color: var(--fg); }
@media (max-width: 860px) { .grid { grid-template-columns: 1fr 1fr; } }
@media (max-width: 640px) {
  .block { padding-top: 48px; padding-bottom: 48px; }
  .grid { gap: 0; grid-template-columns: 1fr; border: 1px solid var(--line); border-radius: 10px; background: #0a0c11; overflow: hidden; }
  .chip { min-height: 48px; border: 0; border-radius: 0; background: none; padding: 11px 14px; }
  .chip + .chip { border-top: 1px solid var(--line); }
  .chip span:last-child { display: flex; flex: 1; align-items: baseline; justify-content: space-between; gap: 12px; }
  .chip small { text-align: right; }
}
.fw { display: flex; flex-wrap: wrap; justify-content: center; gap: 10px 22px; margin-top: 28px; color: var(--muted); font-size: 14px; }
.fw b { display: inline-flex; align-items: center; gap: 7px; color: var(--fg); font-weight: 500; }

.oss p { color: var(--muted); max-width: 620px; margin: 0 auto; line-height: 1.7; }
.oss .actions { margin-top: 24px; }
.end { text-align: center; padding-bottom: 96px; }

.foot {
  max-width: 1080px; margin: 0 auto; padding: 48px 24px 40px; border-top: 1px solid var(--line);
  display: grid; grid-template-columns: repeat(4, 1fr); gap: 24px;
}
.foot h3 { margin: 0 0 12px; font-size: 13px; color: var(--fg); }
.foot a { display: flex; align-items: center; gap: 7px; color: var(--muted); font-size: 14px; line-height: 2; text-decoration: none; }
.foot a:hover { color: var(--fg); }
.copyright { grid-column: 1 / -1; color: #5d6676; font-size: 12px; margin-top: 24px; }
@media (max-width: 640px) { .foot { grid-template-columns: 1fr 1fr; } }
</style>
