// node --experimental-strip-types tests/motion.test.ts
import { strict as assert } from "node:assert";
import { follow, move, refine, STILL, type Gray, type Pose } from "../src/motion.ts";

const [width, height] = [180, 320];

/** Hills that never repeat: a grid of random heights, 12 points apart, and a smooth way between. */
const heightAt = (i: number, j: number) => Math.abs(Math.sin(i * 127.1 + j * 311.7) * 43758.5) % 1;
function hills(x: number, y: number) {
  const [i, j] = [Math.floor(x / 12), Math.floor(y / 12)];
  const [p, q] = [x / 12 - i, y / 12 - j];
  const top = heightAt(i, j) * (1 - p) + heightAt(i + 1, j) * p;
  const bottom = heightAt(i, j + 1) * (1 - p) + heightAt(i + 1, j + 1) * p;
  return 30 + 200 * (top * (1 - q) + bottom * q);
}

/** The hills, seen from `pose`; and a code at 90, 160 that is moved by `x`. */
function picture(pose: Pose, x = 0): Gray {
  const data = new Uint8Array(width * height);
  const size = pose.a ** 2 + pose.b ** 2;
  for (let j = 0; j < height; j++)
    for (let i = 0; i < width; i++) {
      const [p, q] = [i - pose.dx, j - pose.dy];
      const u = (pose.a * p + pose.b * q) / size;
      const v = (pose.a * q - pose.b * p) / size;
      const code = Math.abs(u - 90 - x) < 15 && Math.abs(v - 160) < 15;
      data[j * width + i] = code ? (heightAt(Math.floor((u - x) / 5), Math.floor(v / 5)) > 0.5 ? 220 : 30) : hills(u, v);
    }
  return { width, height, data };
}

const first = picture(STILL);
for (const pose of [
  { a: 1, b: 0, dx: 0, dy: 0 },
  { a: 1, b: 0, dx: 5, dy: -3 },
  { a: 1.02, b: 0.02, dx: -4, dy: 2 },
]) {
  const found = follow(first, picture(pose));
  for (const [x, y] of [[30, 30], [90, 160], [150, 290]]) {
    const [u, v] = move(found, x, y);
    const [p, q] = move(pose, x, y);
    assert(Math.hypot(u - p, v - q) < 1, `${JSON.stringify(pose)}: ${u}, ${v} is not ${p}, ${q}`);
  }
}

const own = refine(first, picture(STILL, 7), STILL, [76, 146, 104, 174], { x: 0, y: 0 });
assert(Math.hypot(own.x - 7, own.y) < 1, JSON.stringify(own));
console.log("ok");
