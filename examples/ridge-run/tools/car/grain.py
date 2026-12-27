"""The grain of the cabin, as tiles: leather, computed; woven cloth, from a photograph.

    uv run --with numpy --with pillow python tools/car/grain.py poly_wool_herringbone_nor_gl_1k.jpg

The photograph is https://polyhaven.com/a/poly_wool_herringbone (CC0). In each tile, red and
green lean the surface like in a normal map; blue is how much light reaches the hollows.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

ASSETS = Path(__file__).parents[2] / "src/assets"
SIZE = 512
PEBBLES = 26  # along a side of the tile


def leather() -> np.ndarray:
    """Pebbles of uneven size between fine creases, as heights from 0 to 1."""
    rng = np.random.default_rng(7)
    cell = SIZE / PEBBLES
    grid = np.stack(np.meshgrid(*[np.arange(PEBBLES)] * 2), -1).reshape(-1, 2)
    seeds = (grid + 0.5 + rng.uniform(-0.42, 0.42, grid.shape)) * cell
    y, x = np.mgrid[:SIZE, :SIZE]
    first = np.full((SIZE, SIZE), np.inf)
    second = first.copy()
    for sx, sy in seeds:
        dx, dy = (np.abs(a - b) for a, b in ((x, sx), (y, sy)))
        dx, dy = np.minimum(dx, SIZE - dx), np.minimum(dy, SIZE - dy)  # it tiles
        d = np.hypot(dx, dy)
        second = np.where(d < first, first, np.minimum(second, d))
        first = np.minimum(first, d)
    crease = np.clip((second - first) / (cell * 0.55), 0, 1)
    pores = _blurred(rng.normal(size=(SIZE, SIZE)), 1.6)
    return _blurred(crease**0.6, 1.2) + 0.05 * pores / pores.std()


def _blurred(a: np.ndarray, radius: float) -> np.ndarray:
    f = np.fft.fftfreq(SIZE)
    kernel = np.exp(-2 * (np.pi * radius) ** 2 * (f[:, None] ** 2 + f[None] ** 2))
    return np.fft.ifft2(np.fft.fft2(a) * kernel).real


def from_heights(h: np.ndarray, strength: float) -> np.ndarray:
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    dy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * strength
    length = np.sqrt(dx**2 + dy**2 + 1)
    return np.stack([-dx / length * 0.5 + 0.5, -dy / length * 0.5 + 0.5, h], -1)


def from_photograph(path: str) -> np.ndarray:
    picture = Image.open(path).convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)
    tile = np.asarray(picture) / 255
    lean = (tile[..., :2] - tile[..., :2].mean((0, 1))) * 2.2 + 0.5
    # a thread is dark where it dives: against the slope of its neighbours
    hollow = (
        lean[..., 1]
        - np.roll(lean[..., 1], 2, 0)
        + np.roll(lean[..., 0], 2, 1)
        - lean[..., 0]
    )
    return np.concatenate([lean, np.clip(0.75 + hollow, 0, 1)[..., None]], -1)


def save(name: str, tile: np.ndarray) -> None:
    pixels = (np.clip(tile, 0, 1) * 255).round().astype(np.uint8)
    Image.fromarray(pixels).save(ASSETS / name, quality=88, method=6)


save("leather.webp", from_heights(leather(), 2.6))
save("weave.webp", from_photograph(sys.argv[1]))
