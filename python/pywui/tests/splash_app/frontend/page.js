// draws late, like a page that waits for its data
window.py = (name, body) =>
  window.__TAURI_INTERNALS__.invoke(
    "plugin:pywui|pyfunc",
    new TextEncoder().encode(JSON.stringify(body ?? null)),
    { headers: { pyfunc: name } },
  );
const covered = () => !!document.querySelector("html > div");
window.look = (id) => py("seen", { id, covered: covered(), page: performance.timeOrigin });
py("seen", { id: "first line of the page", covered: covered(), page: performance.timeOrigin });
setTimeout(() => (document.getElementById("root").textContent = "The page"), 600);
