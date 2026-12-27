import { useEffect, useState, type RefObject } from "react";
import { pyInvoke } from "pywui";
import type { Seen } from "./client/_apiTypes";

export type Mode = "plates" | "codes" | "objects";
export type Box = Seen["boxes"][number];

/** The longest side of the pictures for Python: small ones go faster. */
const SIZE: Record<Mode, number> = { plates: 640, codes: 800, objects: 416 };

/** Milliseconds between two looks: faster is not seen, and a phone gets hot. */
const PACE = 125;

type View = { x: number; y: number; width: number; height: number };

/**
 * The picture as a file. Not `toBlob()`: Chrome does that one when the page has nothing else
 * to do, seconds later on a busy phone, and the boxes come too late.
 */
function jpeg(canvas: HTMLCanvasElement) {
  const text = atob(canvas.toDataURL("image/jpeg", 0.75).split(",")[1]);
  return Uint8Array.from(text, (letter) => letter.charCodeAt(0));
}

/** The part of the camera that `object-fit: cover` shows. */
function visible(video: HTMLVideoElement): View {
  const scale = Math.max(video.clientWidth / video.videoWidth, video.clientHeight / video.videoHeight);
  const width = video.clientWidth / scale;
  const height = video.clientHeight / scale;
  return { x: (video.videoWidth - width) / 2, y: (video.videoHeight - height) / 2, width, height };
}

/**
 * Sends what the camera shows to Python, again and again. Each picture waits for the answer
 * of the one before: a slow phone looks less often, and is never late.
 */
export function useEyes(video: RefObject<HTMLVideoElement | null>, mode: Mode, on: boolean) {
  const [seen, setSeen] = useState<{ mode: Mode; boxes: Box[] }>({ mode, boxes: [] });
  const [speed, setSpeed] = useState(0);
  const [problem, setProblem] = useState("");

  useEffect(() => {
    if (!on) return;
    let going = true;
    const canvas = document.createElement("canvas");
    const context = canvas.getContext("2d")!;
    const ends: number[] = [];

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
      const answer = await pyInvoke<Seen>(mode, jpeg(canvas));
      if (!going) return;
      setSeen({ mode, boxes: answer.boxes });
      const early = PACE - (performance.now() - began);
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
  }, [video, mode, on]);

  return { boxes: seen.mode === mode && on ? seen.boxes : [], speed, problem };
}
