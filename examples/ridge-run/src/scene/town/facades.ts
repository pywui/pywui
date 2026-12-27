// Where the pieces go on the houses: on the cells painted by houseMaterial.ts, and on the roofs.
import * as THREE from "three/webgpu";
import type { Track } from "../../sim/track";
import { CELL, FLOOR, PITCH, SHOPS, SHUTTERS, woodOf } from "./houseStyle";
import type { Copy, Pieces } from "./pieces";

const FRONT_ROW = 15; // metres from the road to the walls: behind, only the roofs are seen
const MODEL_CELL = 2.9; // width of a cell in tools/town
const CLOTHS = [0x7a1f1c, 0x1f4a3a, 0x24466b, 0xa9762a, 0x5b2436];
const PLAIN = new THREE.Color(1, 1, 1);

const fract = (x: number) => x - Math.floor(x);

export function dressHouses(track: Track, pieces: Pieces) {
  const put = {
    window: [] as Copy[],
    shutters: [] as Copy[],
    flowers: [] as Copy[],
    balcony: [] as Copy[],
    door: [] as Copy[],
    shop: [] as Copy[],
    awning: [] as Copy[],
    cafe: [] as Copy[],
    cornice: [] as Copy[],
    pipe: [] as Copy[],
    chimney: [] as Copy[],
    dormer: [] as Copy[],
  };
  const { houses, houseCount } = track.town;
  const place = new THREE.Object3D();
  const house = new THREE.Matrix4();
  for (let h = 0; h < houseCount; h++) {
    const [x, y, z, yaw, width, height, depth, tint] = houses.subarray(h * 8, h * 8 + 8);
    house.makeRotationY(yaw).setPosition(x, y, z);
    /** In the axes of the house: its front looks at +z. */
    const at = (px: number, py: number, pz: number, sx = 1, sy = 1, color = PLAIN): Copy => {
      place.position.set(px, py, pz);
      place.scale.set(sx, sy, 1);
      place.updateMatrix();
      return { matrix: new THREE.Matrix4().multiplyMatrices(house, place.matrix), tint: color };
    };
    const roof = depth * PITCH;
    const chance = (k: number) => fract(tint * k + h * 0.618);
    put.chimney.push(at((chance(3) - 0.5) * width * 0.7, height + roof - 0.3, -0.4));
    if (toRoad(track, x, z) - depth / 2 > FRONT_ROW) continue;

    const wood = new THREE.Color(woodOf(tint));
    const cloth = new THREE.Color(CLOTHS[Math.floor(chance(5) * CLOTHS.length)]);
    const front = depth / 2;
    const columns = Math.floor(width / CELL);
    const wide = width / columns / MODEL_CELL;
    const floors = Math.floor(height / FLOOR);
    const shop = tint >= SHOPS;
    const door = Math.floor(chance(7) * columns);
    const balcony = chance(23) < 0.45 ? Math.floor(columns / 2) : -1;
    for (let c = 0; c < columns; c++) {
      const cx = ((c + 0.5) / columns - 0.5) * width;
      for (let f = shop ? 1 : 0; f < floors; f++) {
        if (f === 0 && c === door) {
          put.door.push(at(cx, 0, front, 1, 1, wood));
          continue;
        }
        const window = at(cx, f * FLOOR, front, wide, 1, wood);
        put.window.push(window);
        if (f > 0 && fract(tint * 7.3) >= SHUTTERS) put.shutters.push(window);
        if (f > 0 && f < 3 && c === balcony) put.balcony.push(at(cx, f * FLOOR, front));
        else if (f > 0 && fract(tint * 91 + c * 0.37 + f * 0.71) < 0.4) put.flowers.push(window);
      }
      if (!shop) continue;
      put.shop.push(at(cx, 0, front, wide, 1, wood));
      if (chance(17) > 0.3) put.awning.push(at(cx, 0, front, wide, 1, cloth));
    }
    if (shop && chance(31) < 0.45)
      for (const side of [-0.27, 0.27])
        put.cafe.push(at(side * width, 0.13, front + 1.75, 1, 1, cloth));
    put.cornice.push(at(0, height, front, width, 1));
    put.pipe.push(at(width / 2 - 0.2, 0, front, 1, height));
    if (chance(13) > 0.45)
      for (const side of [-0.23, 0.23]) {
        const out = depth * 0.27;
        put.dormer.push(at(side * width, height + roof * (1 - out / (front + 0.55)), out));
      }
  }
  pieces.add(["window"], put.window, true);
  pieces.add(["shutters", "shutterframes"], put.shutters, true);
  pieces.add(["flowers"], put.flowers, true);
  pieces.add(["balcony"], put.balcony);
  pieces.add(["door"], put.door, true);
  pieces.add(["shop"], put.shop);
  pieces.add(["awning"], put.awning);
  pieces.add(["cafe"], put.cafe);
  pieces.add(["cornice", "gutter"], put.cornice);
  pieces.add(["pipe"], put.pipe);
  pieces.add(["chimney"], put.chimney);
  pieces.add(["dormer"], put.dormer);
}

function toRoad({ road, town }: Track, x: number, z: number) {
  let nearest = Infinity;
  for (let i = town.start - 5; i < town.start + town.points + 5; i++)
    nearest = Math.min(nearest, Math.hypot(road[i * 3] - x, road[i * 3 + 2] - z));
  return nearest;
}
