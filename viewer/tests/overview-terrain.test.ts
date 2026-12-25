import { describe, expect, it } from 'vitest';
import { gridRelief, gridNormals, overviewPiece, parseOverviewGrid } from '../src/overview-terrain';

/** A grid of n x n cells of 40 m on the square -half .. +half; the height of node (j, i) is `fn(j, i)` metres. */
function makeFile(n: number, fn: (j: number, i: number) => number, offset = -5, scale = 0.1, bottom = -20): ArrayBuffer {
  const w = n + 1;
  const buf = new ArrayBuffer(28 + 2 * w * w);
  const dv = new DataView(buf);
  'OTG1'.split('').forEach((c, k) => dv.setUint8(k, c.charCodeAt(0)));
  dv.setUint16(4, n, true);
  dv.setFloat32(8, 40, true);
  dv.setFloat32(12, (n * 40) / 2, true);
  dv.setFloat32(16, offset, true);
  dv.setFloat32(20, scale, true);
  dv.setFloat32(24, bottom, true);
  for (let j = 0; j < w; j++) for (let i = 0; i < w; i++) dv.setUint16(28 + 2 * (j * w + i), Math.round((fn(j, i) - offset) / scale), true);
  return buf;
}

describe('overview terrain grid (scene contract v2.36)', () => {
  it('reads the header and the heights', () => {
    const g = parseOverviewGrid(makeFile(4, (j, i) => 2 + j + 0.5 * i));
    expect(g.n).toBe(4);
    expect(g.half).toBe(80);
    expect(g.skirtBottom).toBe(-20);
    expect(g.h[1 * 5 + 2]!).toBeCloseTo(4, 5);
  });

  it('refuses a file that is not a grid or has the wrong size', () => {
    expect(() => parseOverviewGrid(new ArrayBuffer(40))).toThrow();
    expect(() => parseOverviewGrid(makeFile(4, () => 0).slice(0, 60))).toThrow();
  });

  it('has up-pointing normals on flat ground and tilts them on a slope', () => {
    const flat = gridNormals(parseOverviewGrid(makeFile(4, () => 3)));
    for (let k = 0; k < 25; k++) expect([flat[3 * k]!, flat[3 * k + 1]!, flat[3 * k + 2]!]).toEqual([0, 1, 0]);
    const slope = gridNormals(parseOverviewGrid(makeFile(4, (_j, i) => i * 4))); // rises 4 m for each 40 m to the east
    expect(slope[3 * 12]!).toBeLessThan(0); // the normal leans west, away from the rise
    expect(slope[3 * 12 + 1]!).toBeGreaterThan(0.9);
  });

  it('builds a piece for a tile: nodes, a skirt on all four sides, uv over the scene square, in scene coordinates', () => {
    const g = parseOverviewGrid(makeFile(4, (j, i) => j + i)); // 160 m square, tiles of 80 m
    const piece = overviewPiece(g, gridNormals(g), '1_0', [0, -80, 80, 0], null); // east of the middle, north half: scene z -80 .. 0
    expect(piece.name).toBe('ovt_1_0');
    const pos = piece.geometry.getAttribute('position');
    const uv = piece.geometry.getAttribute('uv');
    expect(pos.count).toBe(9 + 4 * 8); // 3 x 3 nodes and 8 skirt segments of 4 vertices
    expect(piece.geometry.index!.count).toBe(3 * (8 + 16));
    piece.geometry.computeBoundingBox();
    const box = piece.geometry.boundingBox!;
    expect([box.min.x, box.max.x, box.min.z, box.max.z]).toEqual([0, 80, -80, 0]);
    expect(box.min.y).toBe(-20); // the skirt reaches the stored bottom
    // the first node is the south-west corner of the piece: x 0, z 0 = column i 2, row j 2 (the file's row j lies at z = half - j * 40)
    expect([pos.getX(0), pos.getY(0), pos.getZ(0)]).toEqual([0, 4, 0]);
    for (let k = 0; k < uv.count; k++) {
      expect(uv.getX(k)).toBeCloseTo((pos.getX(k) + 80) / 160, 6);
      expect(uv.getY(k)).toBeCloseTo((pos.getZ(k) + 80) / 160, 6);
    }
    for (let k = 0; k < piece.geometry.index!.count; k++) expect(piece.geometry.index!.getX(k)).toBeLessThan(pos.count);
  });

  it('reads a rectangular grid (v2.38): ny in the second header field, half the depth from ny and the cell', () => {
    const nx = 6, ny = 2, w = nx + 1;
    const buf = new ArrayBuffer(28 + 2 * w * (ny + 1));
    const dv = new DataView(buf);
    'OTG1'.split('').forEach((c, k) => dv.setUint8(k, c.charCodeAt(0)));
    dv.setUint16(4, nx, true);
    dv.setUint16(6, ny, true);
    dv.setFloat32(8, 40, true);
    dv.setFloat32(12, (nx * 40) / 2, true);
    dv.setFloat32(16, 0, true);
    dv.setFloat32(20, 0.1, true);
    dv.setFloat32(24, -20, true);
    for (let j = 0; j <= ny; j++) for (let i = 0; i < w; i++) dv.setUint16(28 + 2 * (j * w + i), Math.round((10 * j + i) / 0.1), true);
    const g = parseOverviewGrid(buf);
    expect([g.n, g.ny, g.half, g.halfY]).toEqual([6, 2, 120, 40]);
    expect(g.h.length).toBe(21);
    expect(gridNormals(g).length).toBe(63);
    const piece = overviewPiece(g, gridNormals(g), '2_0', [0, -40, 80, 40], null); // the east half of the depth: x 0 .. 80, z -40 .. 40
    piece.geometry.computeBoundingBox();
    const box = piece.geometry.boundingBox!;
    expect([box.min.x, box.max.x, box.min.z, box.max.z]).toEqual([0, 80, -40, 40]);
    const pos = piece.geometry.getAttribute('position'), uv = piece.geometry.getAttribute('uv');
    expect(pos.count).toBe(3 * 3 + 4 * 8);
    for (let k = 0; k < uv.count; k++) {
      expect(uv.getX(k)).toBeCloseTo((pos.getX(k) + 120) / 240, 6);
      expect(uv.getY(k)).toBeCloseTo((pos.getZ(k) + 40) / 80, 6);
    }
    expect([pos.getX(0), pos.getY(0), pos.getZ(0)]).toEqual([0, 3, 40]); // the south-west node: column 3, row 0 (the south edge)
  });
});

describe('gridRelief (brief 147)', () => {
  it('is the highest node minus the lowest', () => {
    expect(gridRelief({ n: 1, ny: 1, cell: 20, half: 10, halfY: 10, skirtBottom: -5, h: new Float32Array([3, -2, 40, 1]) })).toBe(42);
  });
});
