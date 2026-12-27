import * as api from "./client/apiClient";
import { onPage, pages } from "./shell";
import "./style.css";

document.querySelector<HTMLDivElement>("#app")!.innerHTML = `
  <div class="app">
    <nav>
      ${pages.map((p) => `<a href="#/${p.id}"><i class="icon ${p.id}"></i>${p.title}</a>`).join("")}
    </nav>

    <main id="home">
      <h1>Today</h1>
      <p id="summary" class="quiet"></p>
      <p id="empty-today" class="empty">No habits yet. Add one in the Habits tab.</p>
      <ul id="today-list" class="list"></ul>
    </main>

    <main id="tasks">
      <h1>Habits</h1>
      <p id="empty" class="empty">Nothing here. Add your first habit.</p>
      <ul id="habit-list" class="list"></ul>
      <p id="error" class="quiet" role="alert"></p>
      <form id="habit-form" class="composer">
        <input id="habit-input" placeholder="New habit" aria-label="New habit" maxlength="80" />
        <button>Add</button>
      </form>
    </main>
  </div>
`;

const $ = <T extends HTMLElement>(selector: string) => document.querySelector<T>(selector)!;
type Habit = Awaited<ReturnType<typeof api.listHabits>>[number];

onPage((id) => {
  for (const p of pages) {
    $(`#${p.id}`).hidden = p.id !== id;
    $(`nav a[href="#/${p.id}"]`).setAttribute("aria-current", p.id === id ? "page" : "false");
  }
});

/** The local date of the device (not UTC), as YYYY-MM-DD. */
const iso = (d: Date) =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const today = () => iso(new Date());
const dayAgo = (n: number) => {
  const d = new Date();
  d.setDate(d.getDate() - n);
  return iso(d);
};
const days = (n: number) => `${n} day${n === 1 ? "" : "s"}`;

let habits: Habit[] = [];
let shownOn = today();

const row = (html: string) => {
  const li = document.createElement("li");
  li.innerHTML = html;
  return li;
};

function show() {
  $("#empty-today").hidden = $("#empty").hidden = habits.length > 0;
  const done = habits.filter((h) => h.done_today).length;
  $("#summary").textContent = habits.length ? `${done} of ${habits.length} done` : "";

  $("#today-list").replaceChildren(
    ...habits.map((h) => {
      const li = row(`
        <label><input type="checkbox" /><span></span></label>
        <span class="quiet streak"></span>`);
      const box = li.querySelector("input")!;
      box.checked = h.done_today;
      box.onchange = () => toggle(h.id, today());
      li.querySelector("label span")!.textContent = h.name;
      li.querySelector(".streak")!.textContent = h.current ? `🔥 ${days(h.current)}` : "";
      return li;
    }),
  );

  $("#habit-list").replaceChildren(
    ...habits.map((h) => {
      const li = row(`
        <div class="habit">
          <strong></strong>
          <span class="quiet stats"></span>
          <span class="week"></span>
        </div>
        <button class="remove" aria-label="Remove"></button>`);
      li.querySelector("strong")!.textContent = h.name;
      li.querySelector(".stats")!.textContent = `Current ${days(h.current)} · Best ${days(h.best)}`;
      // last 7 days, oldest first; tap a day to fix a forgotten check-in
      li.querySelector(".week")!.replaceChildren(
        ...h.week.map((on, i) => {
          const offset = h.week.length - 1 - i;
          const b = document.createElement("button");
          b.className = on ? "day on" : "day";
          b.textContent = new Date(dayAgo(offset) + "T12:00").toLocaleDateString(undefined, { weekday: "narrow" });
          b.setAttribute("aria-pressed", String(on));
          b.setAttribute("aria-label", dayAgo(offset));
          b.onclick = () => toggle(h.id, dayAgo(offset));
          return b;
        }),
      );
      li.querySelector<HTMLButtonElement>(".remove")!.onclick = async () => {
        if (confirm(`Delete "${h.name}" and its history?`)) {
          habits = await api.deleteHabit({ id: h.id, today: today() });
          show();
        }
      };
      return li;
    }),
  );
}

async function toggle(id: string, day: string) {
  try {
    habits = await api.toggleDay({ id, day, today: today() });
  } catch (e) {
    $("#error").textContent = String(e);
  }
  show();
}

async function refresh() {
  shownOn = today();
  habits = await api.listHabits({ today: shownOn });
  show();
}

$("#habit-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const input = $<HTMLInputElement>("#habit-input");
  $("#error").textContent = "";
  try {
    await api.addHabit({ name: input.value });
    input.value = "";
    await refresh();
  } catch (err) {
    $("#error").textContent = String(err);
  }
});

// a new day started while the app was open: streaks and "today" move on
addEventListener("focus", () => today() !== shownOn && refresh());
setInterval(() => today() !== shownOn && refresh(), 60_000);

await refresh();
