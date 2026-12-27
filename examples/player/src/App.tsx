import { useCallback, useEffect, useState } from "react";
import * as api from "./client/apiClient";
import { onPage, pages } from "./shell";
import Theater from "./Theater";
import { Bar, Icon } from "./ui";

type Item = { id: number; title: string; kind: "music" | "video" };
type Now = Awaited<ReturnType<typeof api.now>>;

const goBack = () => history.back();

export default function App() {
  const [page, setPage] = useState("home");
  const [items, setItems] = useState<Item[]>([]);
  const [now, setNow] = useState<Now>();
  const [video, setVideo] = useState<{ title: string; url: string }>();
  const [message, setMessage] = useState("");

  const refresh = useCallback(async () => {
    setItems(await api.library());
    setNow(await api.now());
  }, []);

  /** Does it, then shows what changed; the reason if it cannot. */
  async function act(action: () => Promise<unknown>) {
    setMessage("");
    try {
      await action();
      await refresh();
    } catch (reason) {
      setMessage(String(reason));
    }
  }

  useEffect(() => onPage(setPage), []);
  // Back, on a phone, closes the video: `open` adds a step to the history
  useEffect(() => {
    const back = () => setVideo(undefined);
    addEventListener("popstate", back);
    return () => removeEventListener("popstate", back);
  }, []);
  useEffect(() => {
    void refresh();
    // the lock screen and the headset move it too
    const timer = setInterval(async () => {
      if (!document.hidden) setNow(await api.now());
    }, 500);
    return () => clearInterval(timer);
  }, [refresh]);

  const add = () =>
    act(async () => {
      const known = new Set(items.map((item) => item.id));
      const refused = await api.add();
      const added = (await api.library()).filter((item) => !known.has(item.id));
      const here = page === "home" ? "music" : "video";
      if (added.length && !added.some((item) => item.kind === here)) location.hash = here === "music" ? "/videos" : "/home";
      if (refused) setMessage(`${refused} not added: neither music nor a video.`);
    });

  const open = (item: Item) =>
    act(async () => {
      if (item.kind === "music") await api.play({ id: item.id });
      else {
        setVideo({ title: item.title, url: await api.watch({ id: item.id }) });
        history.pushState(null, "");
      }
    });

  const shown = items.filter((item) => item.kind === (page === "home" ? "music" : "video"));
  const heard = items.find((item) => item.id === now?.id);

  return (
    <div className="app">
      <nav>
        {pages.map((p) => (
          <a key={p.id} href={`#/${p.id}`} aria-current={page === p.id ? "page" : undefined}>
            <i className={`icon ${p.id}`} />
            {p.title}
          </a>
        ))}
      </nav>

      <main>
        <h1>{pages.find((p) => p.id === page)?.title}</h1>
        {shown.length === 0 && <p className="empty">Add files of this device to play them.</p>}
        <ul className="list">
          {shown.map((item) => (
            <li key={item.id}>
              <button className="open" aria-current={item.id === now?.id || undefined} onClick={() => open(item)}>
                {item.title}
              </button>
              <button className="remove" aria-label={`Remove ${item.title}`} onClick={() => act(() => api.remove({ id: item.id }))} />
            </li>
          ))}
        </ul>
        <button className="add" onClick={add}>
          Add files
        </button>
        <p role="status">{message || now?.error}</p>

        {now && heard && (
          <section className="now" aria-label="Now playing">
            <div className="title">{heard.title}</div>
            <Bar position={now.position} duration={now.duration} onSeek={(position) => act(() => api.seek({ position }))} />
            <div className="line">
              <Icon name="previous" label="Previous" onClick={() => act(api.previousTrack)} />
              <Icon big name={now.playing ? "pause" : "play"} label={now.playing ? "Pause" : "Play"} onClick={() => act(api.toggle)} />
              <Icon name="next" label="Next" onClick={() => act(api.nextTrack)} />
            </div>
          </section>
        )}
      </main>

      {video && <Theater {...video} onClose={goBack} />}
    </div>
  );
}
