"""The driver. What moves in the game is on its own: steering wheel, head, arms.

The person comes from suit.py, the helmet and the buckle from gear.sculta. The moving parts
are around their own origin, then put in place by `JOINTS`; the game reads the places from
the file (src/scene/car/driver.ts).
"""

import math
from collections.abc import Iterator

import numpy as np
from hands import WRIST
from mesh import Mesh, join, keep, refined, rim, split
from primitives import ellipsoid, placed, turned
from sculpted import gear, suit
from steering import RADIUS

SEAT = 0.36  # x
SIDE = np.array([SEAT, 0, 0])
WHEEL_AT = (SEAT, 0.775, 0.315)
WHEEL_TILT = 0.40
BUCKLE = 0.560  # height
# the left arm as suit.py bends it, from the middle of the seat
SHOULDER = np.array([0.1867, 0.8224, -0.1498])
ELBOW = np.array([0.2640, 0.6601, 0.0051])
HAND = np.array([0.2110, 0.7905, 0.2157])
ARM = {"upperarm": (SHOULDER, ELBOW), "forearm": (ELBOW, HAND)}

Part = tuple[str, Mesh]


def body() -> Iterator[Part]:
    """What stays in the seat, x = 0 in its middle."""
    whole = suit("body")
    boots, cloth = split(whole, _off_boots)
    yield "leather", boots.moved(0.004)
    collar, cloth = split(cloth, lambda p: 0.946 - p[:, 1])
    band, cloth = split(cloth, _off_band)
    yield "yellow", join(collar.moved(0.001), band)
    sides, cloth = split(cloth, _off_sides)
    yield "suitdark", sides
    yield "suit", cloth
    yield "headliner", suit("neck")
    # straps over the shoulders and across the hips, to the buckle
    straps, _ = split(refined(whole), _off_straps)
    straps = straps.moved(0.005)
    yield "belt", join(straps, rim(straps, 0.007))
    p = whole.vertices
    near = (abs(p[:, 0]) < 0.012) & (abs(p[:, 1] - BUCKLE) < 0.02) & (p[:, 2] < 0.12)
    for look, mesh in gear("buckle").items():
        yield look, placed(turned(mesh, -0.35), (0, BUCKLE, p[near, 2].max() + 0.008))


def _off_boots(p: np.ndarray) -> np.ndarray:
    """Negative on the feet: across the shin, above the ankle."""
    return 0.40 - p[:, 2] * 0.88 + (p[:, 1] - 0.40) * 0.47 + 0.18


def _off_band(p: np.ndarray) -> np.ndarray:
    """Negative on a band across the chest."""
    return np.maximum(abs(p[:, 1] - 0.745) - 0.017, -0.13 - p[:, 2])


def _off_sides(p: np.ndarray) -> np.ndarray:
    """Negative on the sides of the chest and of the legs."""
    x, y, z = abs(p[:, 0]), p[:, 1], p[:, 2]
    chest = 0.115 + 0.05 * np.clip((y - 0.62) / 0.2, 0, 1)
    edge = chest + 0.075 * np.clip((z - 0.02) / 0.12, 0, 1)
    return np.maximum(edge - x, y - 0.80)


def _off_straps(p: np.ndarray) -> np.ndarray:
    x, y, z = abs(p[:, 0]), p[:, 1], p[:, 2]
    up = np.clip((y - BUCKLE) / 0.29, 0, 1)
    # not on the thighs, in front of them
    shoulders = np.maximum(
        abs(x - 0.020 - 0.062 * up) - 0.024, np.maximum(BUCKLE - y, z - 0.08)
    )
    hips = np.maximum(abs(y - BUCKLE + 0.42 * x) - 0.023, z - 0.075)
    return np.minimum(shoulders, hips)


def helmet() -> Iterator[Part]:
    parts = gear("helmet")
    shell = refined(parts.pop("helmet"))
    low, shell = split(shell, _off_flash)
    line, low = split(low, lambda p: -_off_flash(p) - 0.006)
    yield "helmet", shell
    yield "yellow", line
    yield "paint", low
    yield from parts.items()


def _off_flash(p: np.ndarray) -> np.ndarray:
    """Negative below a line that goes up from the chin to the back of the helmet."""
    back = np.clip((0.06 - p[:, 2]) / 0.2, 0, 1)
    return p[:, 1] + 0.062 - 0.115 * back * back * (3 - 2 * back)


def arm(name: str) -> Iterator[Part]:
    """Along z, from a joint to the next."""
    start, _ = ARM[name]
    mesh, turn = suit(name), arm_turn(name)
    cloth = Mesh((mesh.vertices - start) @ turn, mesh.normals @ turn, mesh.faces)
    if name == "upperarm":  # a band of colour around it
        band, cloth = split(cloth, lambda p: abs(p[:, 2] - 0.125) - 0.010)
        yield "yellow", band
    else:
        # what shows in the bend of the elbow when it opens
        inside = ellipsoid((0.088, 0.088, 0.10), (0, 0, 0))
        cloth = join(_tucked(cloth), inside)
    yield "suit", cloth


def _tucked(sleeve: Mesh) -> Mesh:
    """Its end is narrower, and goes in the cuff of the glove."""
    x, y, z = sleeve.vertices.T
    around = np.hypot(x, y)
    widest = np.interp(z, [0.13, 0.19, 0.22], [0.055, 0.032, 0.028])
    narrower = np.minimum(1, widest / np.maximum(around, 1e-6))
    points = np.stack([x * narrower, y * narrower, z], 1)
    return keep(Mesh(points, sleeve.normals, sleeve.faces), 0.222 - z)


def arm_turn(name: str) -> np.ndarray:
    """The shortest turn from z to the arm, as the game does it."""
    start, end = ARM[name]
    x, y, z = (end - start) / np.linalg.norm(end - start)
    k = np.array([[0, 0, x], [0, 0, y], [-x, -y, 0]])
    return np.eye(3) + k + k @ k / (1 + z)


def _wheel_turn() -> np.ndarray:
    """Its z axis comes back to the chest of the driver."""
    c, s = math.cos(WHEEL_TILT), math.sin(WHEEL_TILT)
    return np.array([[-1, 0, 0], [0, c, s], [0, s, -c]])


# name: position, rotation; the game finds them by name
JOINTS = {
    "steering": (WHEEL_AT, _wheel_turn()),
    "helmet": ((SEAT, 1.034, -0.178), np.eye(3)),
    # on the steering wheel, whose x goes to the right of the driver
    "wrist_left": ((-RADIUS - WRIST[0], *WRIST[1:]), np.eye(3)),
    "wrist_right": ((RADIUS + WRIST[0], *WRIST[1:]), np.eye(3)),
    "shoulder_left": (tuple(SHOULDER + SIDE), np.eye(3)),
    "shoulder_right": (tuple(SHOULDER * [-1, 1, 1] + SIDE), np.eye(3)),
}
