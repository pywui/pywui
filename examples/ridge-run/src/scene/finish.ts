// Many materials, few draw calls: the colour, the metal, the roughness and the varnish of
// each part are kept in its vertices. What costs is the number of objects, not triangles.
import * as THREE from "three/webgpu";
import {
  attribute,
  fract,
  mix,
  normalMap,
  normalWorld,
  positionGeometry,
  smoothstep,
  texture,
  uv,
  vec3,
} from "three/tsl";
import { cabinShadow } from "./car/cabinLight";
import { skyLight } from "./daylight";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";

/** The tiles of tools/car/grain.py: a lean of the surface, and its hollows in blue. */
export type Grains = { leather: THREE.Texture; weave: THREE.Texture };
type Grain = keyof Grains | "smooth";

/** Which tile a material of the cabin gets, and its size there: metres. */
const TILES: [name: RegExp, grain: Grain, size: number][] = [
  [/-(leather|glove)$/, "leather", 0.066],
  [/-(cloth|suit|suitdark)$/, "weave", 0.05],
  [/-headliner$/, "weave", 0.09],
  [/-carpet$/, "weave", 0.16],
];
const DEPTH = { leather: 0.8, weave: 1.1 };
const STITCHES = 150; // in a metre of seam

/**
 * Merge the opaque meshes of `group` (its own children only), except those of `apart`.
 * `grains`: for what is in the car, where the sun only comes through the windows.
 */
export function mergeParts(group: THREE.Object3D, apart: RegExp, grains?: Grains) {
  const parts = group.children.filter(
    (o): o is THREE.Mesh => o instanceof THREE.Mesh && !apart.test(o.name),
  );
  if (parts.length < (grains ? 1 : 2)) return;
  group.remove(...parts);
  for (const grain of ["smooth", "leather", "weave"] as const) {
    const some = parts.filter((part) => grain === (grains ? grainOf(part) : "smooth"));
    if (!some.length) continue;
    const geometry = mergeGeometries(some.map((part) => withFinish(part, grain, !!grains)));
    const material = grains ? cabinMaterial(grain, grains) : paintMaterial();
    const merged = new THREE.Mesh(geometry, material);
    merged.name = grain === "smooth" ? `${group.name}-merged` : `${group.name}-${grain}-merged`;
    group.add(merged);
  }
}

const tileOf = (part: THREE.Mesh) => TILES.find(([name]) => name.test(part.name));
const grainOf = (part: THREE.Mesh): Grain => tileOf(part)?.[1] ?? "smooth";

function withFinish(part: THREE.Mesh, grain: Grain, inside: boolean) {
  const { attributes, index } = part.geometry;
  const {
    color,
    metalness,
    roughness,
    clearcoat = 0,
    emissive,
    emissiveIntensity,
  } = part.material as THREE.MeshPhysicalMaterial;
  const count = attributes.position.count;
  const paint = new Float32Array(count * 3);
  const finish = new Float32Array(count * 4);
  const glow = emissive.r * emissiveIntensity;
  // the third is the varnish outside, and what is sewn inside
  const third = inside ? Number(part.name.endsWith("-stitch")) : clearcoat;
  for (let i = 0; i < count; i++) {
    const shade = attributes.color ? attributes.color.getX(i) : 1; // the contact shadow
    paint.set([color.r * shade, color.g * shade, color.b * shade], i * 3);
    finish.set([metalness, roughness, third, glow], i * 4);
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", attributes.position);
  geometry.setAttribute("normal", attributes.normal);
  geometry.setAttribute("color", new THREE.BufferAttribute(paint, 3));
  geometry.setAttribute("finish", new THREE.BufferAttribute(finish, 4));
  if (grain !== "smooth") {
    const size = tileOf(part)![2];
    const metres = attributes.uv.array;
    const tiles = Float32Array.from(metres, (v) => v / size);
    geometry.setAttribute("uv", new THREE.BufferAttribute(tiles, 2));
  }
  return geometry.setIndex(index);
}

let paint: THREE.MeshPhysicalNodeMaterial | null = null;

/** Everything outside, under its varnish. */
function paintMaterial() {
  if (paint) return paint;
  const finish = attribute<"vec4">("finish", "vec4");
  const color = attribute<"vec3">("color", "vec3");
  paint = new THREE.MeshPhysicalNodeMaterial({ side: THREE.DoubleSide, clearcoatRoughness: 0.03 });
  paint.colorNode = color;
  paint.metalnessNode = finish.x;
  paint.roughnessNode = finish.y;
  paint.clearcoatNode = finish.z;
  paint.emissiveNode = color.mul(finish.w);
  return paint;
}

const cabin = new Map<Grain, THREE.MeshStandardNodeMaterial>();

function cabinMaterial(grain: Grain, grains: Grains) {
  const known = cabin.get(grain);
  if (known) return known;
  const finish = attribute<"vec4">("finish", "vec4");
  const own = attribute<"vec3">("color", "vec3");
  const material = new THREE.MeshStandardNodeMaterial({ side: THREE.DoubleSide });
  let color;
  if (grain === "smooth") {
    // a seam is a row of stitches, with the dark holes of the needle between them
    const along = positionGeometry.dot(vec3(1, 0.7, 1)).mul(STITCHES);
    const thread = smoothstep(0.1, 0.28, fract(along).sub(0.5).abs().mul(2).oneMinus());
    color = own.mul(mix(1, thread.mul(0.9).add(0.1), finish.z));
    material.roughnessNode = finish.y;
  } else {
    const tile = texture(grains[grain], uv());
    const lean = tile.xy.mul(2).sub(1).mul(DEPTH[grain]);
    const up = lean.dot(lean).oneMinus().max(0.05).sqrt();
    material.normalNode = normalMap(vec3(lean, up).mul(0.5).add(0.5));
    color = own.mul(tile.z.mul(0.5).add(0.62)); // the hollows are darker
    material.roughnessNode = finish.y.sub(tile.z.mul(0.12)).add(0.05); // and duller
  }
  material.colorNode = color;
  material.metalnessNode = finish.x;
  // light also bounces from every side: the sky alone would leave the cabin black
  const bounced = skyLight(color, normalWorld.y.mul(0.35).add(0.35)).mul(0.5);
  material.emissiveNode = color.mul(finish.w).add(bounced);
  Object.assign(material, { receivedShadowNode: cabinShadow }); // its type is wrong
  cabin.set(grain, material);
  return material;
}
