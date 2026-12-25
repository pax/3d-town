/**
 * The overview terrain of an area scene as a height grid (scene contract v2.36, brief T08).
 * `overview-terrain.bin` holds the heights of the coarse grid; this module builds the pieces `ovt_<tile>` from it:
 * positions, normals, uv for the land cover texture, vertex colours (white, a darker skirt) and a skirt round each piece.
 * The pieces have the same triangles, normals and skirts as the nodes that the pipeline wrote before v2.36.
 */
import { BufferAttribute, BufferGeometry, ImageBitmapLoader, Mesh, MeshBasicMaterial, SRGBColorSpace, Texture, TextureLoader } from 'three';

export interface OverviewGrid {
  /** Cells in x: the grid has n + 1 nodes in x. */
  n: number;
  /** Cells in y (v2.38): the grid has ny + 1 nodes in y. For a square, ny = n. */
  ny: number;
  cell: number;
  /** The grid covers -half .. +half in x and -halfY .. +halfY in y (north). A square has halfY = half. */
  half: number;
  halfY: number;
  /** Scene Y of the lower edge of the skirts. */
  skirtBottom: number;
  /** Node heights, row j = node at north -half + j * cell (south first), column i = east -half + i * cell. */
  h: Float32Array;
}

const HEADER_BYTES = 28;
/** The skirt colour: 0.8 of white in sRGB, as a linear 8-bit value (the pipeline wrote 154 of 255). */
const SKIRT_SHADE = 154;

export function parseOverviewGrid(buf: ArrayBuffer): OverviewGrid {
  const dv = new DataView(buf);
  if (buf.byteLength < HEADER_BYTES || String.fromCharCode(dv.getUint8(0), dv.getUint8(1), dv.getUint8(2), dv.getUint8(3)) !== 'OTG1') throw new Error('overview-terrain.bin: not a height grid');
  const n = dv.getUint16(4, true);
  const ny = dv.getUint16(6, true) || n; // 0: a square (v2.36)
  const cell = dv.getFloat32(8, true);
  const half = dv.getFloat32(12, true);
  const offset = dv.getFloat32(16, true);
  const scale = dv.getFloat32(20, true);
  const skirtBottom = dv.getFloat32(24, true);
  const count = (n + 1) * (ny + 1);
  if (buf.byteLength !== HEADER_BYTES + 2 * count) throw new Error('overview-terrain.bin: wrong size');
  const q = new Uint16Array(buf.slice(HEADER_BYTES)); // the file is little endian; so is every browser we run on
  const h = new Float32Array(count);
  for (let k = 0; k < count; k++) h[k] = offset + q[k]! * scale;
  return { n, ny, cell, half, halfY: ny === n ? half : (ny * cell) / 2, skirtBottom, h };
}

/** The height difference of the grid (metres): highest node minus lowest. */
export function gridRelief(g: OverviewGrid): number {
  let lo = Infinity, hi = -Infinity;
  for (const y of g.h) {
    if (y < lo) lo = y;
    if (y > hi) hi = y;
  }
  return hi - lo;
}

/** Vertex normals of the whole grid surface (the triangles `a b d` and `b c d` of each cell, summed by area), so that neighbouring pieces light a shared border alike. */
export function gridNormals(g: OverviewGrid): Float32Array {
  const { n, ny, cell, h } = g;
  const w = n + 1;
  const nr = new Float32Array(3 * w * (ny + 1));
  // A triangle of two cell edges has the normal (-dy/dx * c, c * c, ...): written out for the two triangles of a cell, z = -north.
  const add = (k: number, x: number, y: number, z: number): void => {
    nr[3 * k] = nr[3 * k]! + x;
    nr[3 * k + 1] = nr[3 * k + 1]! + y;
    nr[3 * k + 2] = nr[3 * k + 2]! + z;
  };
  const tri = (ka: number, kb: number, kc: number, ax: number, az: number, bx: number, bz: number, cx: number, cz: number): void => {
    const ay = h[ka]!, by = h[kb]!, cy = h[kc]!;
    const e1x = bx - ax, e1y = by - ay, e1z = bz - az, e2x = cx - ax, e2y = cy - ay, e2z = cz - az;
    const x = e1y * e2z - e1z * e2y, y = e1z * e2x - e1x * e2z, z = e1x * e2y - e1y * e2x;
    add(ka, x, y, z);
    add(kb, x, y, z);
    add(kc, x, y, z);
  };
  for (let j = 0; j < ny; j++) {
    for (let i = 0; i < n; i++) {
      const a = j * w + i, b = a + 1, d = a + w, c = d + 1;
      const x0 = i * cell, x1 = x0 + cell, z0 = -j * cell, z1 = z0 - cell; // the offset of the grid origin does not change a normal
      tri(a, b, d, x0, z0, x1, z0, x0, z1);
      tri(b, c, d, x1, z0, x1, z1, x0, z1);
    }
  }
  for (let k = 0; k < w * (ny + 1); k++) {
    const l = Math.hypot(nr[3 * k]!, nr[3 * k + 1]!, nr[3 * k + 2]!) || 1;
    nr[3 * k] = nr[3 * k]! / l;
    nr[3 * k + 1] = nr[3 * k + 1]! / l;
    nr[3 * k + 2] = nr[3 * k + 2]! / l;
  }
  return nr;
}

/**
 * The piece of the grid inside the tile with scene bounds [x0, z0, x1, z1]: the grid nodes of the tile and a vertical skirt on all four
 * sides (it closes the gap beside a loaded neighbour, and the outer edge of the scene). `map`: the land cover texture, or null.
 */
export function overviewPiece(g: OverviewGrid, normals: Float32Array, id: string, bounds: readonly number[], map: Texture | null): Mesh {
  const { n, cell, half, halfY, h, skirtBottom } = g;
  const w = n + 1;
  const i0 = Math.round((bounds[0]! + half) / cell), i1 = Math.round((bounds[2]! + half) / cell);
  const j0 = Math.round((halfY - bounds[3]!) / cell), j1 = Math.round((halfY - bounds[1]!) / cell); // the file's row j lies at scene z = halfY - j * cell, so the south edge (larger z) is row j0
  const gw = i1 - i0 + 1, gh = j1 - j0 + 1;
  const skirtSegments = 2 * (i1 - i0) + 2 * (j1 - j0);
  const count = gw * gh + 4 * skirtSegments;
  const pos = new Float32Array(3 * count), nor = new Float32Array(3 * count), uv = new Float32Array(2 * count), col = new Uint8Array(3 * count);
  const index = new (count < 65536 ? Uint16Array : Uint32Array)(3 * (2 * (gw - 1) * (gh - 1) + 2 * skirtSegments));
  const put = (v: number, x: number, y: number, z: number, nx: number, ny: number, nz: number, shade: number): void => {
    pos[3 * v] = x;
    pos[3 * v + 1] = y;
    pos[3 * v + 2] = z;
    nor[3 * v] = nx;
    nor[3 * v + 1] = ny;
    nor[3 * v + 2] = nz;
    uv[2 * v] = (x + half) / (2 * half);
    uv[2 * v + 1] = (halfY + z) / (2 * halfY);
    col[3 * v] = col[3 * v + 1] = col[3 * v + 2] = shade;
  };
  // The grid nodes of the tile.
  const local = (j: number, i: number): number => (j - j0) * gw + (i - i0);
  for (let j = j0; j <= j1; j++) {
    for (let i = i0; i <= i1; i++) {
      const k = j * w + i;
      put(local(j, i), -half + i * cell, h[k]!, halfY - j * cell, normals[3 * k]!, normals[3 * k + 1]!, normals[3 * k + 2]!, 255);
    }
  }
  let f = 0;
  for (let j = j0; j < j1; j++) {
    for (let i = i0; i < i1; i++) {
      const a = local(j, i), b = a + 1, d = local(j + 1, i), c = d + 1;
      index[f++] = a; index[f++] = b; index[f++] = d;
      index[f++] = b; index[f++] = c; index[f++] = d;
    }
  }
  // The skirts: south, east, north, west (as the pipeline walked them), a quad for each cell edge, facing outward.
  let v = gw * gh;
  const quad = (pj: number, pi: number, qj: number, qi: number, nx: number, nz: number): void => {
    const kp = pj * w + pi, kq = qj * w + qi;
    const px = -half + pi * cell, pz = halfY - pj * cell, qx = -half + qi * cell, qz = halfY - qj * cell;
    put(v, px, skirtBottom, pz, nx, 0, nz, SKIRT_SHADE);
    put(v + 1, qx, skirtBottom, qz, nx, 0, nz, SKIRT_SHADE);
    put(v + 2, qx, h[kq]!, qz, nx, 0, nz, SKIRT_SHADE);
    put(v + 3, px, h[kp]!, pz, nx, 0, nz, SKIRT_SHADE);
    index[f++] = v; index[f++] = v + 1; index[f++] = v + 2;
    index[f++] = v; index[f++] = v + 2; index[f++] = v + 3;
    v += 4;
  };
  for (let i = i0; i < i1; i++) quad(j0, i, j0, i + 1, 0, 1);
  for (let j = j0; j < j1; j++) quad(j, i1, j + 1, i1, 1, 0);
  for (let i = i1; i > i0; i--) quad(j1, i, j1, i - 1, 0, -1);
  for (let j = j1; j > j0; j--) quad(j, i0, j - 1, i0, -1, 0);
  const geo = new BufferGeometry();
  geo.setAttribute('position', new BufferAttribute(pos, 3));
  geo.setAttribute('normal', new BufferAttribute(nor, 3));
  geo.setAttribute('uv', new BufferAttribute(uv, 2));
  geo.setAttribute('color', new BufferAttribute(col, 3, true));
  geo.setIndex(new BufferAttribute(index, 1));
  geo.computeBoundingBox();
  geo.computeBoundingSphere();
  const mesh = new Mesh(geo, new MeshBasicMaterial({ map })); // `ingest` swaps the material for the shared cover material
  mesh.name = `ovt_${id}`;
  return mesh;
}

/** An image as a texture with row 0 at v = 0. The browser decodes it off the main thread where it can, so a large photo does not stop the page. */
export async function loadImageTexture(url: string): Promise<Texture> {
  if (typeof createImageBitmap !== 'undefined') {
    const bitmap = await new ImageBitmapLoader().loadAsync(url); // default options: premultiplyAlpha 'none', no flip
    const tex = new Texture(bitmap);
    tex.addEventListener('dispose', () => bitmap.close());
    return tex;
  }
  const tex = await new TextureLoader().loadAsync(url);
  tex.flipY = false;
  return tex;
}

/** The land cover texture of an area overview (an RGBA PNG; the alpha is the wooded share, so it must not be premultiplied). Same sampling as the glTF loader gave it. */
export async function loadCoverTexture(url: string): Promise<Texture> {
  const tex = await loadImageTexture(url);
  tex.colorSpace = SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}
