// The pieces of tools/town, ready to be repeated: each is one mesh, whatever its materials,
// and only the copies near the camera are drawn. Further, the painted walls are enough.
import * as THREE from "three/webgpu";
import { attribute, color, hash, mix, positionWorld } from "three/tsl";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { BUDGET } from "../budget";
import { lamps } from "../daylight";

const PAINTED = /_(wood|cloth)$/; // these take the colour given to each copy
const REFILL = 8; // metres of the camera before choosing the copies again

export type Copy = { matrix: THREE.Matrix4; tint: THREE.Color };

export class Pieces {
  readonly group = new THREE.Group();
  private readonly model: THREE.Group;
  private readonly material = pieceMaterial();
  private readonly kinds: { mesh: THREE.InstancedMesh; copies: Copy[]; range: number }[] = [];
  private readonly last = new THREE.Vector3(1e6, 0, 0);

  constructor(model: THREE.Group) {
    this.model = model;
  }

  /** `names`: of the parts in the model. `near`: small things, seen from closer only. */
  add(names: string[], copies: Copy[], near = false) {
    if (!copies.length) return;
    const geometry = mergeGeometries(
      this.model.children
        .filter((part) => names.includes(part.name.split("_")[0]))
        .map((part) => plain(part as THREE.Mesh)),
    );
    const mesh = new THREE.InstancedMesh(geometry, this.material, copies.length);
    geometry.setAttribute(
      "tint",
      new THREE.InstancedBufferAttribute(new Float32Array(copies.length * 3), 3),
    );
    mesh.frustumCulled = false; // its copies are on both sides of the road
    mesh.receiveShadow = true;
    mesh.castShadow = BUDGET.townShadows;
    this.group.add(mesh);
    this.kinds.push({ mesh, copies, range: BUDGET.townDetail * (near ? 0.55 : 1) });
  }

  update(camera: THREE.Vector3) {
    if (camera.distanceTo(this.last) < REFILL) return;
    this.last.copy(camera);
    for (const { mesh, copies, range } of this.kinds) {
      const tints = mesh.geometry.getAttribute("tint");
      let count = 0;
      for (const { matrix, tint } of copies) {
        const [x, z] = [matrix.elements[12] - camera.x, matrix.elements[14] - camera.z];
        if (x * x + z * z > range * range) continue;
        mesh.setMatrixAt(count, matrix);
        tints.setXYZ(count++, tint.r, tint.g, tint.b);
      }
      mesh.count = count;
      mesh.visible = count > 0;
      mesh.instanceMatrix.needsUpdate = tints.needsUpdate = true;
    }
  }
}

/** Its material goes in its vertices: what costs is the number of objects. */
function plain(part: THREE.Mesh): THREE.BufferGeometry {
  part.updateWorldMatrix(true, false);
  const source = part.geometry.clone().applyMatrix4(part.matrixWorld);
  const { color, metalness, roughness } = part.material as THREE.MeshStandardMaterial;
  const { count } = source.attributes.position;
  const painted = PAINTED.test(part.name) ? 1 : 0;
  const fill = (values: number[]) =>
    new THREE.BufferAttribute(
      Float32Array.from({ length: count * values.length }, (_, i) => values[i % values.length]),
      values.length,
    );
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", source.attributes.position);
  geometry.setAttribute("normal", source.attributes.normal);
  geometry.setAttribute("color", fill(color.toArray()));
  geometry.setAttribute("finish", fill([metalness, roughness, painted]));
  return geometry.setIndex(source.index);
}

function pieceMaterial() {
  const finish = attribute<"vec3">("finish", "vec3");
  const own = attribute<"vec3">("color", "vec3");
  const material = new THREE.MeshStandardNodeMaterial();
  // rain and dust: no two stones have quite the same shade
  const cell = positionWorld.mul(9).floor();
  const worn = hash(cell.x.add(cell.y.mul(57)).add(cell.z.mul(113)))
    .mul(0.12)
    .add(0.9);
  const paint = mix(own, attribute<"vec3">("tint", "vec3"), finish.z).mul(worn);
  material.colorNode = paint;
  material.emissiveNode = paint.mul(color(0xffb066)).mul(0.11).mul(lamps); // of the street
  material.metalnessNode = finish.x;
  material.roughnessNode = finish.y;
  return material;
}
