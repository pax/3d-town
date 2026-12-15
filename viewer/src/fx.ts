// Windows and floor bands drawn by the wall shader (brief 33). On by default (owner, 2026-12-16); `?fx=off` turns them off.
// The query string is used because the viewer rewrites the hash. `fxf=face` picks the per-face floor (default: per building).
import { BufferAttribute, type BufferGeometry, type Material, type MeshLambertMaterial } from 'three';
import type { BuildingsFile } from './types';

const q = new URLSearchParams(location.search);
export const FX_WIN = q.get('fx') !== 'off';
/** Shared by all wall materials: 1 draws the window pattern, 0 draws the plain colour. The source overlay sets it to 0 (brief 37). */
export const fxWindows = { value: 1 };
const FLOOR_FACE = q.get('fxf') === 'face';

/** Per vertex: x = scene Y of the ground floor, y = scene Y below which windows may stand (eave minus 0.6 m). Computed at load from the wall mesh and `buildings.json`; no pipeline change. */
export function addFloorAttribute(g: BufferGeometry, feature: BufferAttribute, bfile: BuildingsFile): void {
  const pos = g.getAttribute('position');
  const n = pos.count;
  const low = new Map<number, number>();
  for (let i = 0; i < n; i++) {
    const f = Math.round(feature.getX(i));
    const y = pos.getY(i);
    const m = low.get(f);
    if (m === undefined || y < m) low.set(f, y);
  }
  const out = new Float32Array(n * 2);
  const idx = g.index;
  // per face: lowest vertex of the triangle (only with fxf=face; shows what a shader without the building floor would get)
  const faceLow = new Float32Array(n).fill(Infinity);
  if (FLOOR_FACE) {
    const tri = idx ? idx.count / 3 : n / 3;
    for (let t = 0; t < tri; t++) {
      const a = idx ? idx.getX(t * 3) : t * 3, b = idx ? idx.getX(t * 3 + 1) : t * 3 + 1, c = idx ? idx.getX(t * 3 + 2) : t * 3 + 2;
      const m = Math.min(pos.getY(a), pos.getY(b), pos.getY(c));
      for (const v of [a, b, c]) faceLow[v] = Math.min(faceLow[v]!, m);
    }
  }
  for (let i = 0; i < n; i++) {
    const f = Math.round(feature.getX(i));
    const b = bfile.buildings[String(f)];
    const foot = FLOOR_FACE ? faceLow[i]! : low.get(f)!;
    const floor = foot + 0.3 + (FLOOR_FACE ? 0 : (b?.floor_m ?? 0));
    const eave = b?.eave_m ?? b?.height_m ?? 0;
    out[i * 2] = floor;
    out[i * 2 + 1] = floor + eave - 0.6;
  }
  g.setAttribute('aFx', new BufferAttribute(out, 2));
}

const VERT_DECL = `attribute vec2 aFx;
attribute float _feature_id;
varying vec3 vFxP; varying vec3 vFxN; varying vec2 vFxF; varying float vFxId;
`;
const VERT_BODY = `
  vFxP = (modelMatrix * vec4(transformed, 1.0)).xyz;
  vFxN = normalize(mat3(modelMatrix) * objectNormal);
  vFxF = aFx; vFxId = _feature_id;
`;
const FRAG_DECL = `uniform float uFxOn;
varying vec3 vFxP; varying vec3 vFxN; varying vec2 vFxF; varying float vFxId;
float fxHash(float p) { p = fract(p * 0.1031); p *= p + 33.33; p *= p + p; return fract(p); }
`;
// Window pattern. Floor height 3.0 m. Pitch 2.5 .. 3.6 m by building. Fade by pixels per period (orthographic camera).
const FRAG_BODY = `
  {
    vec2 fn = vFxN.xz;
    float fl = length(fn);
    if (uFxOn > 0.5 && abs(vFxN.y) < 0.3 && fl > 0.5) {
      vec2 t = vec2(-fn.y, fn.x) / fl;
      if (t.x < -0.001 || (abs(t.x) <= 0.001 && t.y < 0.0)) t = -t;
      float id = floor(vFxId + 0.5);
      float h1 = fxHash(id), h2 = fxHash(id + 17.0), h3 = fxHash(id + 31.0);
      float pitch = 2.5 + 1.1 * h1;
      float top = vFxF.y - vFxF.x;                        // usable wall height above the floor
      float tall = step(6.4, top);          // taller than about 7 m: shop level
      float h = vFxP.y - vFxF.x;                         // height above the floor
      float u = dot(vFxP.xz, t) + h3 * pitch;            // distance along the wall
      float fwu = max(fwidth(u), 1e-4), fwh = max(fwidth(h), 1e-4);
      float ppx = max(fwu / pitch, fwh / 3.0);           // periods per pixel
      float fade = 1.0 - smoothstep(0.10, 0.28, ppx);    // on above 10 px per period, off below 3.6 px
      float k = floor(h / 3.0);
      float v = h - k * 3.0;
      bool shop = tall > 0.5 && k < 0.5;
      float ww = pitch * (shop ? 0.72 : 0.36 + 0.1 * h2);
      float wa = (pitch - ww) * 0.5;
      float cu = fract(u / pitch) * pitch;
      float mu = smoothstep(-0.7 * fwu, 0.7 * fwu, min(cu - wa, wa + ww - cu));
      float v0 = shop ? 0.45 : 0.85, v1 = shop ? 2.3 : 2.15;
      float mv = smoothstep(-0.7 * fwh, 0.7 * fwh, min(v - v0, v1 - v));
      float inside = step(0.0, h) * (1.0 - smoothstep(top - 0.05, top + 0.05, k * 3.0 + v1));
      float wm = mu * mv * inside;
      vec3 base = diffuseColor.rgb;
      vec3 shopBase = base * (tall > 0.5 && k < 0.5 && h >= 0.0 ? 0.86 : 1.0);
      vec3 winCol = shopBase * vec3(0.62, 0.68, 0.80) * (0.92 + 0.16 * h2);
      float band = (1.0 - smoothstep(0.0, 0.25, abs(v - 0.0))) * step(0.5, h) * 0.5;   // slab line
      vec3 patt = mix(shopBase, winCol, wm * 0.85) * (1.0 - 0.05 * band);
      float cov = (ww / pitch) * (shop ? 0.9 : 1.3 / 3.0) * 0.85 * inside;
      vec3 avg = mix(shopBase, winCol, cov);
      diffuseColor.rgb = mix(avg, patt, fade);
    }
  }
`;

/** Add the window shader to a wall material. */
export function patchWallMaterial(m: Material): void {
  const mat = m as MeshLambertMaterial;
  mat.customProgramCacheKey = () => 'fx-win';
  mat.onBeforeCompile = (s) => {
    s.uniforms.uFxOn = fxWindows;
    s.vertexShader = s.vertexShader.replace('void main() {', `${VERT_DECL}void main() {`).replace('#include <begin_vertex>', `#include <begin_vertex>\n${VERT_BODY}`);
    s.fragmentShader = s.fragmentShader.replace('void main() {', `${FRAG_DECL}void main() {`).replace('#include <color_fragment>', `#include <color_fragment>\n${FRAG_BODY}`);
  };
}
