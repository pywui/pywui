import * as py from "./client/py";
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
      <p id="error" class="empty" hidden></p>
      <p id="empty" class="empty">No habits yet. Add your first one below.</p>
      <ul id="habit-list" class="list"></ul>
      <form id="habit-form" class="composer">
        <input id="habit-input" placeholder="New habit" aria-label="New habit" maxlength="60" />
        <button>Add</button>
      </form>
    </main>

    <main id="tasks">
      <h1>History</h1>
      <p id="empty-history" class="empty">Nothing to show yet.</p>
      <div id="history"></div>
    </main>
  </div>
`;

const $ = <T extends HTMLElement>(selector: string) => document.querySelector<T>(selector)!;

onPage((id) => {
  for (const p of pages) {
    $(`#${p.id}`).hidden = p.id !== id;
    $(`nav a[href="#/${p.id}"]`).setAttribute("aria-current", p.id === id ? "page" : "false");
  }
});

type State = Awaited<ReturnType<typeof py.listHabits>>;

function showError(e: unknown) {
  const box = $("#error");
  box.textContent = e instanceof Error ? e.message : String(e);
  box.hidden = false;
}

function render({ habits }: State) {
  $("#error").hidden = true;
  $("#empty").hidden = habits.length > 0;
  $("#empty-history").hidden = habits.length > 0;
  const done = habits.filter((h) => h.done_today).length;
  $("#summary").textContent = habits.length ? `${done} of ${habits.length} done` : "";

  $("#habit-list").replaceChildren(
    ...habits.map((h) => {
      const line = document.createElement("li");
      line.innerHTML = `
        <label><input type="checkbox" /><span></span></label>
        <span class="streak quiet"></span>
        <button class="remove" aria-label="Remove"></button>`;
      const box = line.querySelector("input")!;
      box.checked = h.done_today;
      box.onchange = () => act(py.toggleToday({ id: h.id }));
      line.querySelector("label span")!.textContent = h.name;
      line.querySelector(".streak")!.textContent = h.streak ? `🔥 ${h.streak}` : "";
      line.querySelector("button")!.onclick = () => {
        if (confirm(`Delete "${h.name}" and its history?`)) act(py.deleteHabit({ id: h.id }));
      };
      return line;
    }),
  );

  $("#history").replaceChildren(
    ...habits.map((h) => {
      const section = document.createElement("section");
      section.innerHTML = `<h2></h2><div class="grid"></div><p class="quiet"></p>`;
      section.querySelector("h2")!.textContent = h.name;
      section.querySelector(".grid")!.replaceChildren(
        ...h.history.map((on) => {
          const cell = document.createElement("i");
          cell.className = on ? "cell on" : "cell";
          return cell;
        }),
      );
      section.querySelector("p")!.textContent =
        `Current streak ${h.streak} · best ${h.best} · ${h.total} days in total`;
      return section;
    }),
  );
}

async function act(p: Promise<State>) {
  try {
    render(await p);
  } catch (e) {
    showError(e);
    py.listHabits().then(render, () => {});
  }
}

$("#habit-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const input = $<HTMLInputElement>("#habit-input");
  const name = input.value.trim();
  if (!name) return;
  input.value = "";
  act(py.addHabit({ name }));
});

// a new day starts while the app is open: refresh when it comes back to the front
const refresh = () => act(py.listHabits());
addEventListener("focus", refresh);
document.addEventListener("visibilitychange", () => !document.hidden && refresh());
refresh();
