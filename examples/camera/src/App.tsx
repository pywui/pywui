import { useCallback, useEffect, useRef, useState } from "react";
import { pyInvoke } from "pywui";
import * as api from "./client/apiClient";
import { apply, filters } from "./filters";

type Picture = Awaited<ReturnType<typeof api.gallery>>[number];

/** Why there is no camera, for the user. */
const reasons: Record<string, string> = {
  NotAllowedError: "Allow the camera in the settings of your device, then try again.",
  NotFoundError: "This device has no camera.",
  NotReadableError: "Another app uses the camera.",
};

// else Android draws its own grey picture while a video has nothing to show
const NOTHING = "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7";

export default function App() {
  const video = useRef<HTMLVideoElement>(null);
  const [front, setFront] = useState(false);
  const [mirror, setMirror] = useState(false);
  const [filter, setFilter] = useState(filters[0]);
  const [pictures, setPictures] = useState<Picture[]>([]);
  const [shown, setShown] = useState<Picture>(); // in the gallery
  const [open, setOpen] = useState(false); // the gallery
  const [flash, setFlash] = useState(0);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState("");
  const [tries, setTries] = useState(0);
  const [hidden, setHidden] = useState(document.hidden);

  const act = useCallback(async (action: () => Promise<unknown>) => {
    setProblem("");
    try {
      await action();
    } catch (reason) {
      const name = reason instanceof DOMException ? reason.name : "";
      setProblem(reasons[name] ?? String(reason));
    }
  }, []);

  useEffect(() => void act(async () => setPictures(await api.gallery())), [act]);

  // the camera is only on while it is shown: not in the gallery, nor behind another app
  useEffect(() => {
    if (open || hidden) return;
    let stream: MediaStream | undefined;
    let gone = false;
    const screen = video.current;
    const stop = () => {
      screen?.pause();
      if (screen) screen.srcObject = null; // first: else the page of an old Linux may hang
      stream?.getTracks().forEach((track) => track.stop());
    };
    void act(async () => {
      stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: front ? "user" : "environment", width: { ideal: 1920 } },
      });
      if (gone || !screen) return stop();
      // the camera of a computer looks at its user too
      setMirror(stream.getVideoTracks()[0].getSettings().facingMode !== "environment");
      screen.srcObject = stream;
    });
    return () => {
      gone = true;
      stop();
    };
  }, [act, front, hidden, open, tries]);

  // Back, on a phone: from the picture to the gallery, then to the camera
  useEffect(() => {
    const back = (e: PopStateEvent) => {
      setShown(undefined);
      setOpen(e.state === "gallery");
    };
    addEventListener("popstate", back);
    return () => removeEventListener("popstate", back);
  }, []);
  const openGallery = () => {
    history.pushState("gallery", "");
    setOpen(true);
  };
  const show = (picture: Picture) => {
    history.pushState("picture", "");
    setShown(picture);
  };

  useEffect(() => {
    const change = () => setHidden(document.hidden);
    document.addEventListener("visibilitychange", change);
    return () => document.removeEventListener("visibilitychange", change);
  }, []);

  const take = () =>
    act(async () => {
      const source = video.current;
      if (!source?.videoWidth || busy) return;
      setBusy(true);
      setFlash((n) => n + 1);
      try {
        const canvas = document.createElement("canvas");
        canvas.width = source.videoWidth;
        canvas.height = source.videoHeight;
        const context = canvas.getContext("2d")!;
        if (mirror) {
          context.translate(canvas.width, 0);
          context.scale(-1, 1); // as the user saw it
        }
        context.drawImage(source, 0, 0);
        if (filter.matrix) {
          const image = context.getImageData(0, 0, canvas.width, canvas.height);
          apply(image, filter.matrix);
          context.putImageData(image, 0, 0);
        }
        const file = await new Promise<Blob | null>((done) => canvas.toBlob(done, "image/jpeg", 0.92));
        if (!file) throw new Error("The picture could not be made.");
        const kept = await pyInvoke<Picture>("keep", await file.arrayBuffer());
        setPictures((all) => [kept, ...all]);
      } finally {
        setBusy(false);
      }
    });

  const forget = (picture: Picture) =>
    act(async () => {
      await api.forget({ name: picture.name });
      setPictures((all) => all.filter((p) => p.name !== picture.name));
      history.back();
    });

  if (open)
    return (
      <main className="gallery">
        <header>
          <button className="round back" aria-label="Back" onClick={() => history.back()} />
          <h1>{shown ? "" : "Pictures"}</h1>
          {shown && (
            <>
              <button onClick={() => act(() => api.save({ name: shown.name }))}>Save</button>
              <button onClick={() => forget(shown)}>Delete</button>
            </>
          )}
        </header>
        {problem && <p role="alert">{problem}</p>}
        {shown ? (
          <img className="shown" src={shown.url} alt="" />
        ) : (
          <div className="grid">
            {pictures.map((picture) => (
              <button key={picture.name} aria-label={`Open ${picture.name}`} onClick={() => show(picture)}>
                <img src={picture.url} alt="" loading="lazy" />
              </button>
            ))}
            {pictures.length === 0 && <p>No picture yet.</p>}
          </div>
        )}
      </main>
    );

  return (
    <main className="camera">
      <video
        ref={video}
        autoPlay
        playsInline
        muted
        poster={NOTHING}
        style={{ filter: filter.css, transform: mirror ? "scaleX(-1)" : undefined }}
      />
      {/* over the camera: any HTML */}
      <div className="over">
        <div className="frame" aria-hidden="true" />
        {problem && (
          <div className="problem" role="alert">
            <p>{problem}</p>
            <button onClick={() => setTries((n) => n + 1)}>Try again</button>
          </div>
        )}
        <div className="filters" role="group" aria-label="Filter">
          {filters.map((f) => (
            <button key={f.name} aria-pressed={f === filter} onClick={() => setFilter(f)}>
              {f.name}
            </button>
          ))}
        </div>
        <div className="buttons">
          <button className="last" aria-label="Pictures" onClick={openGallery}>
            {pictures[0] && <img src={pictures[0].url} alt="" />}
          </button>
          <button className="shutter" aria-label="Take the picture" disabled={busy} onClick={take} />
          <button className="round turn" aria-label="Other camera" onClick={() => setFront(!front)} />
        </div>
      </div>
      {flash > 0 && <div key={flash} className="flash" />}
    </main>
  );
}
