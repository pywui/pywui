// The files: photographed materials and sky (CC0, polyhaven.com), the vehicles, modelled by
// tools/car, and the pieces of the town, by tools/town.
import * as THREE from "three/webgpu";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { HDRLoader } from "three/addons/loaders/HDRLoader.js";
import asphaltColor from "../assets/asphalt_color.webp";
import asphaltNormal from "../assets/asphalt_normal.webp";
import car from "../assets/car.glb?url";
import dryGrassColor from "../assets/drygrass_color.webp";
import fir from "../assets/fir.webp";
import grassColor from "../assets/grass_color.webp";
import grassNormal from "../assets/grass_normal.webp";
import gravelColor from "../assets/gravel_color.webp";
import gravelNormal from "../assets/gravel_normal.webp";
import pavementColor from "../assets/pavement_color.webp";
import pavementNormal from "../assets/pavement_normal.webp";
import plasterColor from "../assets/plaster_color.webp";
import rockColor from "../assets/rock_color.webp";
import rockNormal from "../assets/rock_normal.webp";
import leatherGrain from "../assets/leather.webp";
import weaveGrain from "../assets/weave.webp";
import { type Grains, mergeParts } from "./finish";
import skyLight from "../assets/sky.hdr?url";
import skyPicture from "../assets/sky.jpg";
import tilesColor from "../assets/tiles_color.webp";
import town from "../assets/town.glb?url";
import traffic from "../assets/traffic.glb?url";

const LIVE = /glass|-lens|taillight|mirror|dials|screen/; // transparent, or drawn by the game
const CABIN = /cabin|steering|arm|helmet/;

function mergeAll(group: THREE.Object3D, grains: Grains) {
  for (const child of [...group.children])
    if (!(child instanceof THREE.Mesh)) mergeAll(child, grains);
  mergeParts(group, LIVE, CABIN.test(group.name) ? grains : undefined);
}

/**
 * Anisotropic filtering: a sharp road in the distance. Not on Linux: without a graphics
 * driver (virtual machines), Mesa takes minutes to compile it, and WebKit hides which
 * driver draws.
 */
const SHARPNESS = navigator.userAgent.includes("Linux") ? 1 : 4;

export type Assets = Awaited<ReturnType<typeof loadAssets>>;

/** `onProgress` gets the share of the files that are here, 0 to 1. */
export async function loadAssets(onProgress: (share: number) => void) {
  let [files, here] = [0, 0];
  const count = async <T>(file: Promise<T>): Promise<T> => {
    files++;
    const loaded = await file;
    onProgress(++here / files);
    return loaded;
  };
  const loader = new THREE.TextureLoader();
  const load = async (url: string, colorSpace: THREE.ColorSpace) => {
    const texture = await count(loader.loadAsync(url));
    texture.colorSpace = colorSpace;
    texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
    texture.anisotropy = SHARPNESS;
    return texture;
  };
  const material = async (colorUrl: string, normalUrl: string) => {
    const files = [load(colorUrl, THREE.SRGBColorSpace), load(normalUrl, THREE.NoColorSpace)];
    const [color, normal] = await Promise.all(files);
    return { color, normal };
  };
  const [
    asphalt,
    grass,
    gravel,
    rock,
    dryGrass,
    firTwigs,
    sky,
    light,
    model,
    vehicles,
    townPieces,
    pavement,
    plaster,
    tiles,
    leather,
    weave,
  ] = await Promise.all([
    material(asphaltColor, asphaltNormal),
    material(grassColor, grassNormal),
    material(gravelColor, gravelNormal),
    material(rockColor, rockNormal),
    load(dryGrassColor, THREE.SRGBColorSpace),
    load(fir, THREE.SRGBColorSpace),
    load(skyPicture, THREE.SRGBColorSpace),
    count(new HDRLoader().loadAsync(skyLight)),
    count(new GLTFLoader().loadAsync(car)),
    count(new GLTFLoader().loadAsync(traffic)),
    count(new GLTFLoader().loadAsync(town)),
    material(pavementColor, pavementNormal),
    load(plasterColor, THREE.SRGBColorSpace),
    load(tilesColor, THREE.SRGBColorSpace),
    load(leatherGrain, THREE.NoColorSpace),
    load(weaveGrain, THREE.NoColorSpace),
  ]);
  // the glass is transparent, the lamps change: they stay on their own
  for (const root of model.scene.children) mergeAll(root, { leather, weave });
  for (const group of vehicles.scene.children) mergeParts(group, /paint|light/);
  return {
    asphalt,
    grass,
    gravel,
    rock,
    dryGrass,
    firTwigs,
    sky,
    light,
    car: model.scene,
    traffic: vehicles.scene,
    town: townPieces.scene,
    pavement,
    plaster: { color: plaster },
    tiles: { color: tiles },
  };
}
