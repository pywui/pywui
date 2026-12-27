import { useEffect, useState, type RefObject } from "react";
import { pyInvoke } from "pywui";
import type { Seen } from "./client/_apiTypes";
import { Tracker, visible, type Shot } from "./tracker";

export type Mode = "plates" | "codes" | "objects" | "faces";
export type Box = Seen["boxes"][number];

/** The longest side of the pictures for Python: small ones go faster. */
const SIZE: Record<Mode, number> = { plates: 1280, codes: 1280, objects: 416, faces: 800 };

/** Milliseconds between two looks. The tracker moves the boxes meanwhile: a phone stays cooler. */
const PACE: Record<Mode, number> = { plates: 300, codes: 160, objects: 200, faces: 160 };

const NONE: Box[] = [];

/** Looks at a picture that does not change, before a rest. */
const ENOUGH = 5;

/** Whether the camera shows something else than the last time it was asked. */
function watcher() {
  const small = document.createElement("canvas");
  small.width = small.height = 24;
  const context = small.getContext("2d", { willReadFrequently: true })!;
  let last: Uint8ClampedArray | undefined;
  return (canvas: HTMLCanvasElement) => {
    context.drawImage(canvas, 0, 0, 24, 24);
    const now = context.getImageData(0, 0, 24, 24).data;
    let change = 0;
    if (last) for (let i = 1; i < now.length; i += 4) change += Math.abs(now[i] - last[i]);
    const moved = !last || change / (24 * 24) > 3;
    if (moved) last = now;
    return moved;
  };
}

/**
 * The picture as a file. Not `toBlob()`: Chrome does that one when the page has nothing else
 * to do, seconds later on a busy phone, and the boxes come too late.
 */
function jpeg(canvas: HTMLCanvasElement) {
  const text = atob(canvas.toDataURL("image/jpeg", 0.75).split(",")[1]);
  return Uint8Array.from(text, (letter) => letter.charCodeAt(0));
}

/**
 * Sends what the camera shows to Python, again and again. Each picture waits for the answer
 * of the one before: a slow phone looks less often, and is never late. When `again` changes,
 * it looks once more at a picture that did not.
 */
export function useEyes(video: RefObject<HTMLVideoElement | null>, mode: Mode, on: boolean, again: unknown) {
  const [seen, setSeen] = useState<{ mode: Mode; boxes: Box[]; shot?: Shot }>({ mode, boxes: [] });
  const [tracker, setTracker] = useState<Tracker>();
  const [speed, setSpeed] = useState(0);
  const [problem, setProblem] = useState("");

  useEffect(() => {
    if (!on || !video.current) return;
    const made = new Tracker(video.current);
    setTracker(made);
    return made.start();
  }, [video, on]);

  useEffect(() => {
    if (!on || !tracker) return;
    let going = true;
    const canvas = document.createElement("canvas");
    const context = canvas.getContext("2d")!;
    const ends: number[] = [];
    const moved = watcher();
    let same = 0;

    async function look() {
      const began = performance.now();
      const source = video.current;
      if (!source?.videoWidth || source.readyState < 2) {
        await new Promise((next) => setTimeout(next, 50));
        return;
      }
      const view = visible(source);
      const scale = Math.min(1, SIZE[mode] / Math.max(view.width, view.height));
      canvas.width = Math.round(view.width * scale);
      canvas.height = Math.round(view.height * scale);
      context.drawImage(source, view.x, view.y, view.width, view.height, 0, 0, canvas.width, canvas.height);
      same = moved(canvas) ? 0 : same + 1;
      if (same > ENOUGH) {
        ends.length = 0;
        await new Promise((next) => setTimeout(next, 150));
        return;
      }
      const shot = tracker!.shoot();
      const answer = await pyInvoke<Seen>(mode, jpeg(canvas));
      if (!going) return;
      setSeen({ mode, boxes: answer.boxes, shot });
      const early = PACE[mode] - (performance.now() - began);
      if (early > 0) await new Promise((next) => setTimeout(next, early));
      ends.push(performance.now());
      if (ends.length > 12) ends.shift();
      if (ends.length > 2) setSpeed(((ends.length - 1) * 1000) / (ends[ends.length - 1] - ends[0]));
    }

    void (async () => {
      setProblem("");
      try {
        while (going) await look();
      } catch (reason) {
        if (going) setProblem(String(reason));
      }
    })();
    return () => {
      going = false;
    };
  }, [video, mode, on, again, tracker]);

  const mine = seen.mode === mode && on;
  return { boxes: mine ? seen.boxes : NONE, shot: mine ? seen.shot : undefined, tracker, speed, problem };
}
