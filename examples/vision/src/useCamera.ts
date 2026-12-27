import { useCallback, useEffect, useState, type RefObject } from "react";

const reasons: Record<string, string> = {
  NotAllowedError: "Allow the camera in the settings of your device, then try again.",
  NotFoundError: "This device has no camera.",
  NotReadableError: "Another app uses the camera.",
};

// not in the types of TypeScript yet
type Light = MediaTrackCapabilities & { torch?: boolean; focusMode?: string[] };

/** The last picture of the camera, small: the page blurs it while the other camera opens. */
function keep(video: HTMLVideoElement, still: HTMLCanvasElement | null) {
  if (!still || !video.videoWidth) return;
  still.width = 72;
  still.height = Math.round((72 * video.videoHeight) / video.videoWidth);
  still.getContext("2d")!.drawImage(video, 0, 0, still.width, still.height);
}

/** Shows the camera in `video`; it goes off when the app is hidden. */
export function useCamera(
  video: RefObject<HTMLVideoElement | null>,
  still: RefObject<HTMLCanvasElement | null>,
  front: boolean,
) {
  const [problem, setProblem] = useState("");
  const [track, setTrack] = useState<MediaStreamTrack>();
  const [hidden, setHidden] = useState(document.hidden);
  const [tries, setTries] = useState(0);

  useEffect(() => {
    const change = () => setHidden(document.hidden);
    document.addEventListener("visibilitychange", change);
    return () => document.removeEventListener("visibilitychange", change);
  }, []);

  useEffect(() => {
    const screen = video.current;
    if (hidden || !screen) return;
    let stream: MediaStream | undefined;
    let gone = false;
    const picture = still.current;
    const stop = () => {
      keep(screen, picture);
      screen.pause();
      screen.srcObject = null; // first: else the page of an old Linux may hang
      stream?.getTracks().forEach((t) => t.stop());
    };
    void (async () => {
      try {
        stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: front ? "user" : "environment", width: { ideal: 1920 }, height: { ideal: 1080 }, frameRate: { ideal: 30 } },
        });
        if (gone) return stop();
        screen.srcObject = stream;
        await screen.play();
        const [seen] = stream.getVideoTracks();
        if ((seen.getCapabilities?.() as Light | undefined)?.focusMode?.includes("continuous"))
          await seen.applyConstraints({ advanced: [{ focusMode: "continuous" } as MediaTrackConstraintSet] });
        if (gone) return;
        setTrack(seen);
        setProblem("");
      } catch (reason) {
        if (!gone) setProblem(reasons[(reason as DOMException).name] ?? String(reason));
      }
    })();
    return () => {
      gone = true;
      setTrack(undefined);
      stop();
    };
  }, [video, still, front, hidden, tries]);

  const hasLight = !!(track?.getCapabilities?.() as Light | undefined)?.torch;
  const setLight = useCallback(
    (on: boolean) => track?.applyConstraints({ advanced: [{ torch: on } as MediaTrackConstraintSet] }),
    [track],
  );
  return { on: !!track, problem, retry: () => setTries((n) => n + 1), hasLight, setLight };
}
