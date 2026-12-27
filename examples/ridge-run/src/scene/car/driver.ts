// The driver: hands on the wheel, arms that follow, eyes towards the bend.
import * as THREE from "three/webgpu";

const LOCK = 1.05; // radians of the steering wheel at full lock: his hands do not let go of it
// from joint to joint, same as ARM in tools/car/driver.py
const UPPER = 0.2373;
const FORE = 0.2617;

type Arm = {
  side: number; // 1 on the left, -1 on the right
  shoulder: THREE.Vector3;
  wrist: THREE.Vector3; // on the steering wheel
  upper: THREE.Object3D;
  fore: THREE.Object3D;
};

const FORWARD = new THREE.Vector3(0, 0, 1);
const AXIS = new THREE.Vector3(0, 0, 1);
const DOWN = new THREE.Vector3(0, -1, 0);
const APART = 0.45; // how much the elbows go away from the body

export class Driver {
  private readonly wheel: THREE.Object3D;
  private readonly straight: THREE.Quaternion; // the steering wheel, not turned
  private readonly head: THREE.Object3D;
  private readonly arms: Arm[];

  /** `body`: the car, with the parts modelled by tools/car/driver.py. */
  constructor(body: THREE.Object3D) {
    const find = (name: string) => body.getObjectByName(name)!;
    this.wheel = find("steering");
    this.straight = this.wheel.quaternion.clone();
    this.head = find("helmet");
    const [upper, fore] = [find("upperarm"), find("forearm")];
    const place = (name: string) => find(name).position;
    this.arms = [
      { side: 1, shoulder: place("shoulder_left"), wrist: place("wrist_left"), upper, fore },
      {
        side: -1,
        shoulder: place("shoulder_right"),
        wrist: place("wrist_right"),
        upper: upper.clone(),
        fore: fore.clone(),
      },
    ];
    for (const part of [this.arms[1].upper, this.arms[1].fore]) {
      part.scale.x = -1; // only the left arm is modelled
      body.add(part);
    }
    this.steer(0);
  }

  showHead(visible: boolean) {
    this.head.visible = visible;
  }

  /** -1 to 1, positive to the left. */
  steer(amount: number) {
    this.wheel.quaternion.copy(this.straight);
    this.wheel.rotateOnAxis(AXIS, amount * LOCK);
    this.wheel.updateMatrix();
    this.head.rotation.set(0.04, amount * 0.35, -amount * 0.08);
    for (const arm of this.arms) reach(arm, arm.wrist.clone().applyMatrix4(this.wheel.matrix));
  }
}

/** Bend the elbow, downwards, so that the arm ends at the wrist. */
function reach({ side, shoulder, upper, fore }: Arm, hand: THREE.Vector3) {
  const line = hand.clone().sub(shoulder);
  const distance = Math.min(line.length(), UPPER + FORE - 0.001);
  line.normalize();
  const along = (UPPER ** 2 - FORE ** 2 + distance ** 2) / (2 * distance);
  const aside = Math.sqrt(Math.max(0, UPPER ** 2 - along ** 2));
  const bend = DOWN.clone().setX(side * APART);
  bend.addScaledVector(line, -bend.dot(line)).normalize();
  const elbow = shoulder.clone().addScaledVector(line, along).addScaledVector(bend, aside);
  point(upper, shoulder, elbow);
  point(fore, elbow, hand);
}

function point(part: THREE.Object3D, from: THREE.Vector3, to: THREE.Vector3) {
  part.position.copy(from);
  part.quaternion.setFromUnitVectors(FORWARD, to.clone().sub(from).normalize());
}
