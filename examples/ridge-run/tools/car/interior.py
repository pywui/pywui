"""The cabin around the driver: lining, doors, seats. The dashboard has its own file."""

import math
from collections.abc import Iterator

import numpy as np
from mesh import Mesh, join, keep, mirrored, refined, rim, split
from outlines import Outline
from primitives import beam, box, cushion, lathe, placed
from tubes import tube

DRIVER, PASSENGER = 0.36, -0.36  # x of the seats
FLOOR = 0.27
INSIDE = 0.034  # metres between the paint and the lining

Part = tuple[str, Mesh]


def parts(skin: Mesh, windows: Outline) -> Iterator[Part]:
    """`windows`: how far a point is outside the glass."""
    lining = _lining(skin, windows)
    roof, sides = split(lining, lambda p: 1.13 - p[:, 1])
    yield "headliner", roof
    yield "leather", sides
    # from the lining to the glass: hides the folded edge of the paint
    yield "leather", rim(lining, -INSIDE + 0.004)
    yield "leather", _pillars()
    yield "carpet", _fine(box((1.60, 0.05, 2.5), (0, FLOOR, -0.35), 0.01))
    yield "carpet", box((1.10, 0.03, 0.62), (0, 0.885, -1.42), 0.01)  # rear shelf
    yield (
        "gloss",
        box((0.11, 0.014, 0.16), (0, 1.196, -0.01), 0.005, tilt=0.0),
    )  # roof lamp
    for x in (DRIVER, PASSENGER):
        yield "headliner", cushion((0.34, 0.014, 0.10), (x, 1.176, 0.035), tilt=0.0)
        yield from _seat(x)
    yield from _bench()
    yield from _doors()


def _lining(skin: Mesh, windows: Outline) -> Mesh:
    """The inside of the skin, wherever there is no glass."""

    def cabin(p: np.ndarray, margin: float) -> np.ndarray:
        return np.minimum.reduce(
            [windows(p) + margin, p[:, 1] - FLOOR, 1.02 - p[:, 2], p[:, 2] + 1.72]
        )

    # cut roughly, then finely: the pillars are thinner than the triangles of the skin
    rough = refined(keep(skin, cabin(skin.vertices, 0.06)))
    return keep(rough, cabin(rough.vertices, 0.012)).moved(-INSIDE)


def _pillars() -> Mesh:
    """From the dashboard to the roof, on each side of the windscreen."""
    path = [
        (0.668, 0.850, 0.955), (0.650, 0.888, 0.885), (0.626, 0.938, 0.790), (0.600, 1.010, 0.655),
        (0.578, 1.085, 0.490), (0.562, 1.150, 0.330), (0.552, 1.190, 0.200), (0.549, 1.206, 0.090), (0.549, 1.212, -0.060),
    ]  # fmt: skip
    inwards = np.array([-0.024, -0.020, -0.028])
    left = tube(
        np.array(path) + inwards, [(0.038, 0.017)] * len(path), (0.55, 0.35, 0.75), 14
    )
    return join(left, mirrored(left))


def _doors() -> Iterator[Part]:
    """The left one, then the same on the right."""
    x = 0.795
    left: list[Part] = [
        ("cloth", _fine(cushion((0.05, 0.20, 0.92), (x + 0.015, 0.735, 0.08)))),
        ("leather", cushion((0.105, 0.055, 0.62), (x - 0.012, 0.640, 0.02))),  # armrest
        ("leather", _fine(cushion((0.06, 0.22, 0.95), (x + 0.015, 0.45, 0.08)))),
        ("trim", box((0.012, 0.022, 0.90), (x - 0.014, 0.847, 0.08), 0.004)),
        (
            "chrome",
            beam(
                (x - 0.032, 0.800, 0.36),
                (x - 0.032, 0.796, 0.26),
                (0.008, 0.016),
                soft=0.003,
            ),
        ),
        ("gloss", box((0.045, 0.008, 0.11), (x - 0.02, 0.669, 0.17), 0.002)),
        (
            "steel_switch",
            join(
                *(
                    box((0.013, 0.008, 0.03), (x - 0.02 + dx, 0.675, 0.17 + dz), 0.002)
                    for dx in (-0.01, 0.01)
                    for dz in (-0.025, 0.025)
                )
            ),
        ),
        (
            "stitch",
            _seam([(x - 0.0105, 0.655, z) for z in np.linspace(-0.36, 0.52, 20)]),
        ),
        (
            "stitch",
            _seam([(x - 0.0105, 0.815, z) for z in np.linspace(-0.36, 0.52, 20)]),
        ),
        (
            "steel",
            lathe(
                [
                    (0.0, x - 0.024),
                    *(
                        (0.012 * k + d, x - 0.024 + 0.003 * (d > 0.004))
                        for k in range(5)
                        for d in (0.002, 0.004, 0.006, 0.010)
                    ),
                    (0.066, x - 0.021),
                    (0.072, x - 0.026),
                    (0.078, x - 0.010),
                    (0.078, x + 0.01),
                ],
                28,
            ),
        ),
    ]
    for look, mesh in left:
        # the speaker is turned around the x axis: it still has to go low and far
        there = placed(mesh, (0, 0.45, 0.44)) if look == "steel" else mesh
        yield look.removesuffix("_switch"), join(there, mirrored(there))


def _fine(mesh: Mesh) -> Mesh:
    """The contact shadow is kept at the vertices: a large flat face needs some inside."""
    return refined(refined(refined(mesh)))


def _seam(path: list[tuple[float, float, float]]) -> Mesh:
    return tube(path, [0.0014] * len(path), (0, 1, 0), 5)


def _seat(x: float) -> Iterator[Part]:
    yield "leather", cushion((0.50, 0.12, 0.54), (x, 0.283, 0.03), tilt=0.08)
    yield "leather", cushion((0.48, 0.78, 0.15), (x, 0.65, -0.31), tilt=0.30)
    yield "leather", cushion((0.26, 0.18, 0.10), (x, 1.050, -0.45), tilt=0.25)
    # quilted: ribs across the seat and the back
    lean = 0.30
    for along in np.linspace(-0.18, 0.18, 6):
        yield (
            "cloth",
            cushion((0.285, 0.062, 0.074), (x, 0.322 + along * 0.08, 0.04 + along)),
        )
    for up in np.linspace(-0.35, 0.21, 9):
        middle = (x, 0.725 + up * math.cos(lean), -0.273 - up * math.sin(lean))
        yield "cloth", cushion((0.268, 0.073, 0.062), middle, tilt=lean)
    for side in (-1, 1):
        yield (
            "leather",
            cushion((0.09, 0.66, 0.21), (x + side * 0.215, 0.63, -0.26), tilt=0.30),
        )
        yield (
            "leather",
            cushion((0.09, 0.13, 0.50), (x + side * 0.225, 0.335, 0.05), tilt=0.08),
        )
        edge = [
            (x + side * 0.137, 0.37 + 0.60 * t, -0.140 - 0.187 * t)
            for t in np.linspace(0, 1, 7)
        ]
        yield "stitch", tube(edge, [0.0035] * 7, (1, 0, 0), 6)
        yield (
            "chrome",
            tube(
                [(x + side * 0.05, 0.94, -0.42), (x + side * 0.05, 1.02, -0.445)],
                [0.006] * 2,
                (1, 0, 0),
                8,
            ),
        )


def _bench() -> Iterator[Part]:
    for x in (DRIVER, PASSENGER):
        yield "leather", cushion((0.56, 0.16, 0.42), (x, 0.44, -0.80))
        yield "leather", cushion((0.56, 0.46, 0.13), (x, 0.70, -1.04), tilt=0.35)
        yield "cloth", cushion((0.34, 0.36, 0.05), (x, 0.71, -0.975), tilt=0.35)
