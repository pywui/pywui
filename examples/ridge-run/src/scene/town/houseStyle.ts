// What the paint of the walls and the pieces that stand out of them must agree on.
export const FLOOR = 3.1; // metres, same as in services/town.py
export const CELL = 2.6; // metres at least from one window to the next
export const PITCH = 0.36; // height of the roof for one metre of depth
export const SHOPS = 0.45; // houses with a tint above have a shop
export const SHUTTERS = 0.35; // share of the houses without any
export const WOODS = [0x2f4a3c, 0x5a3a26];

/** Of the shutters and the doors. */
export const woodOf = (tint: number) => WOODS[(tint * 11) % 1 < 0.5 ? 0 : 1];
