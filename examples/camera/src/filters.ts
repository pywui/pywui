/**
 * Each filter twice: for the live picture, in CSS, and for the one that is kept.
 * WebKit cannot draw a CSS filter in a canvas, so the same matrix is applied to its points:
 * those of https://www.w3.org/TR/filter-effects-1/#ShorthandEquivalents
 */
type Filter = { name: string; css: string; matrix?: number[] };

export const filters: Filter[] = [
  { name: "None", css: "none" },
  {
    name: "Mono",
    css: "grayscale(1)",
    matrix: [0.2126, 0.7152, 0.0722, 0.2126, 0.7152, 0.0722, 0.2126, 0.7152, 0.0722],
  },
  {
    name: "Sepia",
    css: "sepia(1)",
    matrix: [0.393, 0.769, 0.189, 0.349, 0.686, 0.168, 0.272, 0.534, 0.131],
  },
  {
    name: "Vivid",
    css: "saturate(1.8)",
    matrix: [1.6296, -0.572, -0.0576, -0.1704, 1.228, -0.0576, -0.1704, -0.572, 1.7424],
  },
];

/** Changes the points of `image`, red, green, blue and alpha. */
export function apply(image: ImageData, m: number[]) {
  const points = image.data; // it rounds, and stays from 0 to 255
  for (let i = 0; i < points.length; i += 4) {
    const [r, g, b] = [points[i], points[i + 1], points[i + 2]];
    points[i] = m[0] * r + m[1] * g + m[2] * b;
    points[i + 1] = m[3] * r + m[4] * g + m[5] * b;
    points[i + 2] = m[6] * r + m[7] * g + m[8] * b;
  }
}
