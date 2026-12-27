import { follow, move, refine, STILL, then, type Gray, type Pose, type Step } from "./motion";
import type { Box } from "./useEyes";

/** The longest side of the grey pictures. */
const SIDE = 320;

type View = { x: number; y: number; width: number; height: number };

/** The part of the camera that `object-fit: cover` shows. */
export function visible(video: HTMLVideoElement): View {
  const scale = Math.max(video.clientWidth / video.videoWidth, video.clientHeight / video.videoHeight);
  const width = video.clientWidth / scale;
  const height = video.clientHeight / scale;
  return { x: (video.videoWidth - width) / 2, y: (video.videoHeight - height) / 2, width, height };
}

/** A picture that Python looks at, and how the camera moved since. */
export type Shot = { gray: Gray; pose: Pose };

export type Corners = [number, number][];

/**
 * Keeps the boxes on their things between two answers of Python, at each picture of the
 * camera: Python says what is there, some time ago; the move since then is found here.
 */
export class Tracker {
  /** Puts the boxes on the screen: their corners, from 0 to 1. */
  draw: (boxes: Corners[]) => void = () => {};

  private canvas = document.createElement("canvas");
  private context = this.canvas.getContext("2d", { willReadFrequently: true })!;
  private last?: Gray;
  private waiting?: Shot; // Python looks at it
  private shown?: Shot;
  private boxes: Box[] = [];
  private alone: Step[] = []; // what each box did besides the camera
  private video: HTMLVideoElement;

  constructor(video: HTMLVideoElement) {
    this.video = video;
  }

  /** Follows the camera until the returned function is called. */
  start() {
    let going = true;
    const each = () => {
      if (!going) return;
      if (this.boxes.length || this.waiting) this.step();
      next();
    };
    const next = () => {
      // once for each picture of the camera, where the browser knows it
      if ("requestVideoFrameCallback" in this.video) this.video.requestVideoFrameCallback(each);
      else requestAnimationFrame(each);
    };
    next();
    return () => {
      going = false;
      this.last = this.waiting = this.shown = undefined;
      this.boxes = [];
    };
  }

  /** What Python will look at: call it with the picture that is sent. */
  shoot(): Shot | undefined {
    this.step();
    this.waiting = this.last && { gray: this.last, pose: STILL };
    return this.waiting;
  }

  /** The answer of Python about `shot`. */
  show(shot: Shot | undefined, boxes: Box[]) {
    if (this.waiting === shot) this.waiting = undefined;
    this.shown = shot;
    this.boxes = shot ? boxes : [];
    this.alone = this.boxes.map(() => ({ x: 0, y: 0 }));
    this.put();
  }

  private step() {
    const now = this.grab();
    if (!now) return;
    const before = this.last;
    this.last = now;
    if (!before || before.width !== now.width || before.height !== now.height) return;
    const moved = follow(before, now);
    for (const shot of new Set([this.waiting, this.shown])) {
      // then against the first picture: small errors do not add up
      if (shot) shot.pose = follow(shot.gray, now, then(shot.pose, moved));
    }
    this.put();
  }

  private put() {
    const { shown, last } = this;
    if (!shown || !last) return this.draw([]);
    const { width, height } = shown.gray;
    const each = this.boxes.length <= 12; // many: they move together
    this.draw(
      this.boxes.map((box, i) => {
        const [left, top] = [box.x * width, box.y * height];
        const place = [left, top, left + box.width * width, top + box.height * height] as const;
        // a face or a car also moves by itself
        if (each && shown.gray !== last) {
          this.alone[i] = refine(shown.gray, last, shown.pose, [...place], this.alone[i]);
        }
        const own = this.alone[i];
        return box.corners.map(({ x, y }) => {
          const [u, v] = move(shown.pose, x * width, y * height);
          return [(u + own.x) / width, (v + own.y) / height];
        });
      }),
    );
  }

  private grab(): Gray | undefined {
    const { video, canvas, context } = this;
    if (!video.videoWidth || video.readyState < 2) return;
    const view = visible(video);
    const scale = SIDE / Math.max(view.width, view.height);
    const width = Math.round(view.width * scale);
    const height = Math.round(view.height * scale);
    if (canvas.width !== width || canvas.height !== height) Object.assign(canvas, { width, height });
    context.drawImage(video, view.x, view.y, view.width, view.height, 0, 0, width, height);
    const points = context.getImageData(0, 0, width, height).data;
    const data = new Uint8Array(width * height);
    for (let i = 0, j = 1; i < data.length; i++, j += 4) data[i] = points[j]; // green: close to grey
    return { width, height, data };
  }
}
