// Lamps along the pavements of the town. Their light on the road is in its shader.
import * as THREE from "three/webgpu";
import { color } from "three/tsl";
import { besideRoad, RAIL, type Track } from "../../sim/track";
import { lamps } from "../daylight";
import type { Copy, Pieces } from "./pieces";

export const LAMP_SPACING = 7; // points of the road
const HEIGHT = 7;
const ARM = 2.4; // metres over the road

export function buildStreetLamps(track: Track, pieces: Pieces) {
  const { start, points } = track.town;
  const count = Math.floor(points / LAMP_SPACING);
  const light = new THREE.MeshStandardNodeMaterial({ color: 0x999080 });
  light.emissiveNode = color(0xffb868).mul(lamps).mul(9);
  const posts: Copy[] = [];
  const heads = new THREE.InstancedMesh(
    new THREE.BoxGeometry(0.2, 0.05, 0.62).translate(0, HEIGHT - 0.06, ARM),
    light,
    count,
  );
  const place = new THREE.Object3D();
  for (let i = 0; i < count; i++) {
    const point = start + Math.round((i + 0.5) * LAMP_SPACING);
    const side = i % 2 ? 1 : -1;
    place.position.set(...besideRoad(track, point, side * (RAIL + 0.7), 0));
    const k = point * 3;
    // its z axis looks across the road
    place.rotation.y = Math.atan2(-track.tangent[k + 2] * side, track.tangent[k] * side);
    place.updateMatrix();
    posts.push({ matrix: place.matrix.clone(), tint: new THREE.Color() });
    heads.setMatrixAt(i, place.matrix);
  }
  heads.computeBoundingSphere();
  pieces.add(["lamp", "lamparm", "lamphood"], posts);
  return heads;
}
