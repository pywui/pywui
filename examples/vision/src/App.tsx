import { useEffect, useRef, useState, type CSSProperties } from "react";
import { useCamera } from "./useCamera";
import People, { type Face } from "./People";
import { useEyes, type Box, type Mode } from "./useEyes";

const modes: { id: Mode; name: string; hint: string }[] = [
  { id: "plates", name: "Plates", hint: "Point at a number plate" },
  { id: "codes", name: "Codes", hint: "Point at a QR code or a bar code" },
  { id: "objects", name: "Objects", hint: "Point at a street, a table, a pet" },
  { id: "faces", name: "Faces", hint: "Point at someone who agrees" },
];

/** Seen this many times before it is kept: one look can be wrong. */
const SURE = 3;

// else Android draws its own grey picture while a video has nothing to show
const NOTHING = "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7";

/** What was read, the last one first; each text once. */
function useNotes(mode: Mode, boxes: Box[]) {
  const [notes, setNotes] = useState<Record<Mode, string[]>>({ plates: [], codes: [], objects: [], faces: [] });
  const times = useRef(new Map<string, number>());
  useEffect(() => {
    if (mode === "objects" || mode === "faces") return;
    for (const { text, score } of boxes) {
      if (text.length < (mode === "plates" ? 4 : 1) || score < 0.6) continue;
      const key = `${mode} ${text}`;
      const seen = (times.current.get(key) ?? 0) + 1;
      times.current.set(key, seen);
      if (seen !== SURE) continue;
      navigator.vibrate?.(40);
      setNotes((all) => ({ ...all, [mode]: [text, ...all[mode].filter((t) => t !== text)].slice(0, 30) }));
    }
  }, [mode, boxes]);
  const clear = () => {
    times.current.clear();
    setNotes((all) => ({ ...all, [mode]: [] }));
  };
  return { notes: notes[mode], clear };
}

function count(boxes: Box[]) {
  const all = new Map<string, number>();
  for (const { text } of boxes) all.set(text, (all.get(text) ?? 0) + 1);
  return [...all].sort((a, b) => a[0].localeCompare(b[0]));
}

/** `https://a.b/c` -> `a.b`; a code that is not an address: its first words. */
function titleOf(text: string) {
  try {
    return new URL(text).hostname || text;
  } catch {
    return text;
  }
}

export default function App() {
  const video = useRef<HTMLVideoElement>(null);
  const still = useRef<HTMLCanvasElement>(null);
  const [mode, setMode] = useState<Mode>("plates");
  const [front, setFront] = useState(false);
  const [light, setLight] = useState(false);
  const [copied, setCopied] = useState("");
  const camera = useCamera(video, still, front);
  const [face, setFace] = useState<Face>(); // to give it a name; without `id`: the list
  const [people, setPeople] = useState(0); // how often they changed
  const eyes = useEyes(video, mode, camera.on, people);
  const { notes, clear } = useNotes(mode, eyes.boxes);
  const problem = camera.problem || eyes.problem;
  const things = count(mode === "objects" ? eyes.boxes : []);
  const faces = mode === "faces" ? eyes.boxes : [];
  const chosen = modes.findIndex((m) => m.id === mode);

  useEffect(() => setLight(false), [camera.on]);

  async function copy(text: string) {
    await navigator.clipboard.writeText(text);
    setCopied(text);
    setTimeout(() => setCopied(""), 1500);
  }

  return (
    <main className={`${camera.on ? "live" : ""} ${front ? "mirror" : ""}`}>
      <canvas ref={still} className="still" aria-hidden="true" />
      <video ref={video} playsInline muted poster={NOTHING} />

      {/* each look draws them again: a box never slides to the thing next to it */}
      <div className="marks" aria-hidden="true">
        <svg viewBox="0 0 1 1" preserveAspectRatio="none">
          {eyes.boxes.map((box, i) => {
            const points = box.corners.map(({ x, y }) => `${front ? 1 - x : x},${y}`).join(" ");
            return (
              <g key={i}>
                <polygon className="edge" points={points} />
                <polygon points={points} />
              </g>
            );
          })}
        </svg>
        {(mode === "objects" || mode === "faces") &&
          eyes.boxes.map((box, i) => box.text && (
            <span key={i} style={{ left: `${Math.max(0, front ? 1 - box.x - box.width : box.x) * 100}%`, top: `${Math.max(0, box.y) * 100}%` }}>
              {box.text}
            </span>
          ))}
      </div>

      <header>
        {camera.hasLight && (
          <button
            className="tool light"
            aria-label="Light"
            aria-pressed={light}
            onClick={() => {
              void camera.setLight(!light);
              setLight(!light);
            }}
          />
        )}
        <button className="tool turn" aria-label="Other camera" onClick={() => setFront(!front)} />
      </header>

      {problem && (
        <div className="problem" role="alert">
          <p>{problem}</p>
          <button onClick={camera.retry}>Try again</button>
        </div>
      )}

      {face && (
        <People
          face={face}
          onChange={() => setPeople((n) => n + 1)}
          onClose={() => setFace(undefined)}
        />
      )}

      <footer>
        <div className="results" role="status">
          {notes.length === 0 && things.length === 0 && faces.length === 0 && !problem && <p className="hint">{modes[chosen].hint}</p>}

          {mode === "plates" && notes.length > 0 && (
            <>
              <button key={notes[0]} className="plate last" aria-label={`Copy ${notes[0]}`} onClick={() => copy(notes[0])}>
                {copied === notes[0] ? "Copied" : notes[0]}
              </button>
              <div className="strip">
                {notes.slice(1).map((text) => (
                  <button key={text} className="plate" aria-label={`Copy ${text}`} onClick={() => copy(text)}>
                    {copied === text ? "Copied" : text}
                  </button>
                ))}
                <button className="clear" onClick={clear}>
                  Clear
                </button>
              </div>
            </>
          )}

          {mode === "codes" && notes.length > 0 && (
            <div className="strip cards">
              {notes.map((text) => (
                <article key={text}>
                  <h2>{titleOf(text)}</h2>
                  {titleOf(text) !== text && <p>{text}</p>}
                  <button onClick={() => copy(text)}>{copied === text ? "Copied" : "Copy"}</button>
                </article>
              ))}
              <button className="clear" onClick={clear}>
                Clear
              </button>
            </div>
          )}

          {mode === "faces" && (
            <div className="faces">
              {faces.length > 0 && faces.every((box) => !box.score) && <p className="hint">Come closer</p>}
              {faces.filter((box) => box.score).map((box) => (
                <button key={box.id} className={box.text ? "known" : ""} onClick={() => setFace({ id: box.id, name: box.text })}>
                  {box.text || "Name this face"}
                </button>
              ))}
              <button className="clear" onClick={() => setFace({ name: "" })}>
                People
              </button>
            </div>
          )}

          {things.length > 0 && (
            <ul>
              {things.map(([name, n]) => (
                <li key={name}>
                  {n > 1 && <b>{n}</b>} {name}
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="modes" role="group" aria-label="Look for" style={{ "--chosen": chosen } as CSSProperties}>
          {modes.map((m) => (
            <button key={m.id} className={m.id} aria-pressed={m.id === mode} onClick={() => setMode(m.id)}>
              {m.name}
            </button>
          ))}
        </div>
        <p className="pace">{camera.on && eyes.speed > 0 ? `${eyes.speed.toFixed(1)} looks per second, on this device` : "\u00a0"}</p>
      </footer>
    </main>
  );
}
