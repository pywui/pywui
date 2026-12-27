/**
 * How the picture of the camera moved, from one frame to another: small squares of the first
 * are looked for in the second. All in grey, and small: a millisecond or two on a phone.
 */

export type Gray = { width: number; height: number; data: Uint8Array };

/** Moves, turns and scales: (x, y) goes to (a x - b y + dx, b x + a y + dy). */
export type Pose = { a: number; b: number; dx: number; dy: number };

export const STILL: Pose = { a: 1, b: 0, dx: 0, dy: 0 };

export const move = (p: Pose, x: number, y: number): [number, number] => [
  p.a * x - p.b * y + p.dx,
  p.b * x + p.a * y + p.dy,
];

/** First `p`, then `q`. */
export function then(p: Pose, q: Pose): Pose {
  const [dx, dy] = move(q, p.dx, p.dy);
  return { a: q.a * p.a - q.b * p.b, b: q.b * p.a + q.a * p.b, dx, dy };
}

type Points = { x: number[]; y: number[]; value: number[] };

const mean = (values: ArrayLike<number>) => {
  let sum = 0;
  for (let i = 0; i < values.length; i++) sum += values[i];
  return sum / values.length;
};

/** Up to `side` x `side` points of a rectangle; nothing if it is too plain to be found. */
function sample(from: Gray, left: number, top: number, right: number, bottom: number, side: number) {
  const points: Points = { x: [], y: [], value: [] };
  let low = 255;
  let high = 0;
  for (let j = 0; j < side; j++) {
    const y = Math.round(top + ((bottom - top) * (j + 0.5)) / side);
    for (let i = 0; i < side; i++) {
      const x = Math.round(left + ((right - left) * (i + 0.5)) / side);
      if (x < 0 || y < 0 || x >= from.width || y >= from.height) continue;
      const value = from.data[y * from.width + x];
      points.x.push(x);
      points.y.push(y);
      points.value.push(value);
      low = Math.min(low, value);
      high = Math.max(high, value);
    }
  }
  return points.x.length > (side * side) / 2 && high - low > 24 ? points : null;
}

/** How different the points are from `to`, once moved; `light` is what the whole picture gained. */
function difference(points: Points, to: Gray, pose: Pose, x: number, y: number, light: number) {
  let sum = 0;
  let count = 0;
  for (let i = 0; i < points.x.length; i++) {
    const u = Math.round(pose.a * points.x[i] - pose.b * points.y[i] + pose.dx + x);
    const v = Math.round(pose.b * points.x[i] + pose.a * points.y[i] + pose.dy + y);
    if (u < 0 || v < 0 || u >= to.width || v >= to.height) continue;
    sum += Math.abs(to.data[v * to.width + u] - points.value[i] - light);
    count++;
  }
  return count > points.x.length / 2 ? sum / count : Infinity;
}

/** Between two steps: the bottom of the curve through three differences. */
function between(before: number, at: number, after: number) {
  const curve = before - 2 * at + after;
  return Number.isFinite(curve) && curve > 0 ? Math.max(-0.5, Math.min(0.5, (before - after) / (2 * curve))) : 0;
}

/** Where the points are, near where `pose` puts them; `error` says how well they fit. */
function find(points: Points, to: Gray, pose: Pose, reach: number, light: number, step = 2) {
  let best = { x: 0, y: 0, error: difference(points, to, pose, 0, 0, light) };
  const look = (x: number, y: number) => {
    const error = difference(points, to, pose, x, y, light);
    if (error < best.error) best = { x, y, error };
  };
  for (let y = -reach; y <= reach; y += step) for (let x = -reach; x <= reach; x += step) look(x, y);
  const { x, y } = best;
  for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) if (i || j) look(x + i, y + j);
  const at = (i: number, j: number) => difference(points, to, pose, best.x + i, best.y + j, light);
  return {
    x: best.x + between(at(-1, 0), best.error, at(1, 0)),
    y: best.y + between(at(0, -1), best.error, at(0, 1)),
    error: best.error,
  };
}

/** Each `by` x `by` points become one. */
function shrink(from: Gray, by: number): Gray {
  const width = Math.floor(from.width / by);
  const height = Math.floor(from.height / by);
  const data = new Uint8Array(width * height);
  for (let y = 0; y < height; y++)
    for (let x = 0; x < width; x++) {
      let sum = 0;
      for (let j = 0; j < by; j++) for (let i = 0; i < by; i++) sum += from.data[(y * by + j) * from.width + x * by + i];
      data[y * width + x] = sum / (by * by);
    }
  return { width, height, data };
}

type Pair = { x: number; y: number; u: number; v: number };

/** The pose that brings each (x, y) closest to its (u, v). */
function fit(pairs: Pair[]): Pose {
  const n = pairs.length;
  const x = pairs.reduce((s, p) => s + p.x, 0) / n;
  const y = pairs.reduce((s, p) => s + p.y, 0) / n;
  const u = pairs.reduce((s, p) => s + p.u, 0) / n;
  const v = pairs.reduce((s, p) => s + p.v, 0) / n;
  let same = 0;
  let turned = 0;
  let size = 0;
  for (const p of pairs) {
    same += (p.x - x) * (p.u - u) + (p.y - y) * (p.v - v);
    turned += (p.x - x) * (p.v - v) - (p.y - y) * (p.u - u);
    size += (p.x - x) ** 2 + (p.y - y) ** 2;
  }
  const a = size ? same / size : 1;
  const b = size ? turned / size : 0;
  return { a, b, dx: u - a * x + b * y, dy: v - b * x - a * y };
}

/** A fast move, roughly. */
function rough(from: Gray, to: Gray, light: number): Pose {
  const by = 8;
  const [a, b] = [shrink(from, by), shrink(to, by)];
  const all = sample(a, 0, 0, a.width, a.height, 24);
  if (!all) return STILL;
  const far = find(all, b, STILL, 6, light);
  return { a: 1, b: 0, dx: far.x * by, dy: far.y * by };
}

/** The move of the whole picture, from `from` to `to`; `near` is about where it is, if known. */
export function follow(from: Gray, to: Gray, near?: Pose): Pose {
  const light = mean(to.data) - mean(from.data);
  const guess = near ?? rough(from, to, light);

  const pairs: Pair[] = [];
  const half = 9;
  const [columns, rows] = from.width < from.height ? [4, 7] : [7, 4];
  for (let j = 0; j < rows; j++)
    for (let i = 0; i < columns; i++) {
      const x = ((i + 0.5) * from.width) / columns;
      const y = ((j + 0.5) * from.height) / rows;
      const points = sample(from, x - half, y - half, x + half, y + half, 8);
      if (!points) continue;
      const found = find(points, to, guess, 6, light);
      if (found.error >= 18) continue;
      const [u, v] = move(guess, x, y);
      pairs.push({ x, y, u: u + found.x, v: v + found.y });
    }
  if (pairs.length < 4) return guess;
  // what moves by itself, or was not found, does not count
  let kept = pairs;
  for (let turn = 0; turn < 2; turn++) {
    const pose = fit(kept);
    const far = (p: Pair) => Math.hypot(move(pose, p.x, p.y)[0] - p.u, move(pose, p.x, p.y)[1] - p.v);
    const middle = pairs.map(far).sort((p, q) => p - q)[pairs.length >> 1];
    const close = pairs.filter((p) => far(p) <= Math.max(0.6, 2 * middle));
    if (close.length >= 4) kept = close;
  }
  const pose = fit(kept);
  return Math.abs(pose.a - guess.a) < 0.15 && Math.abs(pose.b - guess.b) < 0.15 ? pose : guess;
}

export type Step = { x: number; y: number };

/** How far a thing, in a box of `from`, went by itself, besides `pose`; `last` is what it was before. */
export function refine(from: Gray, to: Gray, pose: Pose, box: [number, number, number, number], last: Step): Step {
  const points = sample(from, ...box, 14);
  if (!points) return last;
  const start = { ...pose, dx: pose.dx + last.x, dy: pose.dy + last.y };
  // the same thing: much closer to it than a plain square of its mean grey
  const grey = mean(points.value);
  const good = 0.6 * mean(points.value.map((value) => Math.abs(value - grey)));
  for (const reach of [3, 16]) {
    const found = find(points, to, start, reach, 0, 1); // a code has small squares: step by step
    if (found.error < good) return { x: last.x + found.x, y: last.y + found.y };
  }
  return last;
}
