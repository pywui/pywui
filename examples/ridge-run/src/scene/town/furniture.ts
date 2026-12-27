// On the pavements: benches, planters, bins, and two bus shelters.
import * as THREE from "three/webgpu";
import { besideRoad, RAIL, type Track } from "../../sim/track";
import type { Copy, Pieces } from "./pieces";

const EVERY = 3; // points of the road
const KERB = 0.13; // metres, same as in ground/road.ts
const ALONG: (keyof ReturnType<typeof empty>)[] = ["planter", "bench", "planter", "bin", "bench"];
const SHELTERS = [0.3, 0.72]; // shares of the town

const empty = () => ({
  bench: [] as Copy[],
  planter: [] as Copy[],
  bin: [] as Copy[],
  shelter: [] as Copy[],
});

export function furnishPavements(track: Track, pieces: Pieces) {
  const { start, points } = track.town;
  const put = empty();
  for (const side of [1, -1]) {
    const stop = start + Math.round(points * SHELTERS[side > 0 ? 0 : 1]);
    put.shelter.push(lookingAtRoad(track, stop, side, RAIL + 2.4));
    for (let i = start + 3, k = side > 0 ? 0 : 2; i < start + points - 3; i += EVERY, k++) {
      if (Math.abs(i - stop) < 2) continue;
      const kind = ALONG[k % ALONG.length];
      put[kind].push(lookingAtRoad(track, i, side, RAIL + (kind === "bench" ? 1.5 : 1.2)));
    }
  }
  for (const [kind, copies] of Object.entries(put)) pieces.add([kind], copies, kind === "bin");
}

/** At point `i` of the road, `offset` metres from its middle. */
export function lookingAtRoad(track: Track, i: number, side: number, offset: number): Copy {
  const k = i * 3;
  const yaw = Math.atan2(-track.tangent[k + 2] * side, track.tangent[k] * side);
  const matrix = new THREE.Matrix4().makeRotationY(yaw);
  matrix.setPosition(...besideRoad(track, i, side * offset, KERB));
  return { matrix, tint: new THREE.Color(1, 1, 1) };
}
