// Windows drawn by the wall shader (briefs 33 and 39). On by default (owner, 2026-12-16); `?fx=off` turns them off.
// The query string is used because the viewer rewrites the hash.
//
// The pipeline writes the vertex attribute `_WALL` (contract v2.11), four unsigned 16-bit integers:
//   x  offset c of the wall coordinate, (c + 2048 m) in 1/16 m: u = X tx + Z tz + c, (tx, tz) = (nz, -nx) / |(nx, nz)| of the face normal
//   y  length of the wall run, 1/16 m                          z  (height above the floor + 32 m) in 1/64 m
//   w  bits 0-8 eave height in 1/4 m, bits 9-11 class, bit 12 shop level, bit 13 party wall
// The shader centres whole window bays on each wall run. A release without `_WALL` gets zeros: no pattern.
import { BufferAttribute, type BufferGeometry, type Material, type MeshLambertMaterial } from 'three';

const q = new URLSearchParams(location.search);
export const FX_WIN = q.get('fx') !== 'off';
/** Shared by all wall materials: 1 draws the window pattern and the stone plinth, 0 draws the plain colour. The source overlay sets it to 0 (brief 37). */
export const fxWindows = { value: 1 };

/** Give a wall geometry the `_WALL` attribute when the release has none (a release before v2.11): all zeros, class 0, no pattern. */
export function ensureWallAttribute(g: BufferGeometry): void {
  if (g.getAttribute('_wall') ?? g.getAttribute('_WALL')) return;
  g.setAttribute('_wall', new BufferAttribute(new Uint16Array(g.getAttribute('position').count * 4), 4));
}

const VERT_DECL = `attribute vec4 _wall;
attribute float _feature_id;
varying vec2 vWuh; flat varying vec3 vWf;
`;
const VERT_BODY = `
  vec2 fxT = vec2(objectNormal.z, -objectNormal.x) / max(length(objectNormal.xz), 1e-4);
  vWuh = vec2(dot(transformed.xz, fxT) + _wall.x / 16.0 - 2048.0, _wall.z / 64.0 - 32.0);
  vWf = vec3(_wall.y / 16.0, _wall.w, _feature_id);
`;
const FRAG_DECL = `uniform float uFxOn;
varying vec2 vWuh; flat varying vec3 vWf;
float fxHash(float p) { p = fract(p * 0.1031); p *= p + 33.33; p *= p + p; return fract(p); }
`;
// Window pattern. u: metres along the wall run, h: metres above the floor, L: run length. Classes: 1 house, 2 old-core house, 3 grid (block or
// institution), 4 hall. Bays: a whole number, centred, with the same margin at both ends. Fade by pixels per period (orthographic camera).
const FRAG_BODY = `
  if (uFxOn > 0.5) {
    float u = vWuh.x, h = vWuh.y, L = vWf.x;
    float wd = floor(vWf.y + 0.5);
    float eave = mod(wd, 512.0) * 0.25;
    float cls = mod(floor(wd / 512.0), 8.0);
    bool shop = mod(floor(wd / 4096.0), 2.0) > 0.5;
    bool party = mod(floor(wd / 8192.0), 2.0) > 0.5;
    vec3 base = diffuseColor.rgb;
    float plinth = (L > 0.0 ? 1.0 : 0.0) * (1.0 - smoothstep(-0.02, 0.02, h));      // below the floor line; no run (L = 0): a release without _WALL, no change
    if (cls > 0.5 || plinth > 0.5) {
      // stone tone under the floor: a quiet grey-brown, with a slow darkening towards the ground
      vec3 stone = vec3(0.30, 0.275, 0.24) * (1.0 - 0.12 * smoothstep(0.0, 2.0, -h));
      base = mix(base, stone, 0.5 * plinth);
    }
    if (cls > 0.5 && !party && h > -0.02 && L > 2.0) {
      float id = floor(vWf.z + 0.5);
      float h1 = fxHash(id), h2 = fxHash(id + 17.0);
      float gH, uH, pitch, ww, sill, wh;
      bool strip = false;
      if (cls < 1.5) { gH = 3.0; uH = 3.0; pitch = 2.7 + 0.6 * h1; ww = 1.1 + 0.2 * h2; sill = 0.9; wh = 1.3; }
      else if (cls < 2.5) { gH = 4.0; uH = 3.4; pitch = 2.3 + 0.4 * h1; ww = 1.0 + 0.1 * h2; sill = 0.95; wh = 1.6; }
      else if (cls < 3.5) { gH = 2.9; uH = 2.8; pitch = 3.0 + 0.4 * h1; ww = 1.3 + 0.1 * h2; sill = 0.9; wh = 1.3; }
      else { strip = true; gH = 100.0; uH = 3.0; pitch = 6.0; ww = 3.2; wh = 1.1; sill = clamp(eave - 1.8, 1.8, 2.6); }
      // layout of the bays on this run
      float mm = 0.85 + ww * 0.5;                       // window centre to run end
      float x = (L - 2.0 * mm) / pitch;
      float nR = floor(x + 0.5) + 1.0;
      float step1 = x * pitch / max(nR - 1.0, 1.0);
      if (nR > 1.5 && step1 < ww + 0.75) nR -= 1.0;
      bool one = nR < 1.5;
      float stepB = one ? pitch : step1;
      float c0 = one ? 0.5 * L : mm;
      float nB = one ? 1.0 : nR;
      float bi = clamp(floor((u - c0) / stepB + 0.5), 0.0, nB - 1.0);
      float du = abs(u - (c0 + bi * stepB));
      // rows
      float k = h < gH ? 0.0 : 1.0 + floor((h - gH) / uH);
      float y0 = k < 0.5 ? 0.0 : gH + (k - 1.0) * uH;
      float hr = h - y0;
      bool shopRow = shop && k < 0.5 && !strip;
      float s0 = shopRow ? 0.5 : sill;
      float s1 = shopRow ? max(gH - 0.9, 1.4) : sill + wh;
      float wwR = shopRow ? min(ww * 1.5, stepB - 0.7) : ww;
      float fwu = max(fwidth(u), 1e-4), fwh = max(fwidth(h), 1e-4);
      float ppx = max(fwu / pitch, fwh / uH);          // periods per pixel
      float fade = 1.0 - smoothstep(0.09, 0.20, ppx);  // on above 11 px per period, off below 5 px (a finer pattern reads as dots)
      float mu = smoothstep(-0.7 * fwu, 0.7 * fwu, 0.5 * wwR - du);
      float mv = smoothstep(-0.7 * fwh, 0.7 * fwh, min(hr - s0, s1 - hr));
      float fits = step(y0 + s1, eave - 0.3);          // the row stays under the eave
      float wm = mu * mv * fits * step(0.5, nB) * (L >= pitch ? 1.0 : 0.0);
      vec3 rowBase = base * (shopRow ? 0.9 : 1.0);
      vec3 winCol = rowBase * vec3(0.62, 0.68, 0.80) * (0.92 + 0.16 * h2);
      float slab = strip ? 0.0 : (1.0 - smoothstep(0.0, 0.2, abs(hr))) * step(0.5, k) * fits;
      vec3 patt = mix(rowBase, winCol, wm * 0.85) * (1.0 - 0.04 * slab);
      float cov = (wwR / stepB) * ((s1 - s0) / (k < 0.5 ? gH : uH)) * 0.85 * fits * (L >= pitch ? 1.0 : 0.0);
      vec3 avg = mix(rowBase, winCol, min(cov, 0.5));
      base = mix(avg, patt, fade);
    }
    diffuseColor.rgb = base;
  }
`;

/** Add the window shader to a wall material. */
export function patchWallMaterial(m: Material): void {
  const mat = m as MeshLambertMaterial;
  mat.customProgramCacheKey = () => 'fx-win-3';
  mat.onBeforeCompile = (s) => {
    s.uniforms.uFxOn = fxWindows;
    s.vertexShader = s.vertexShader.replace('void main() {', `${VERT_DECL}void main() {`).replace('#include <begin_vertex>', `#include <begin_vertex>\n${VERT_BODY}`);
    s.fragmentShader = s.fragmentShader.replace('void main() {', `${FRAG_DECL}void main() {`).replace('#include <color_fragment>', `#include <color_fragment>\n${FRAG_BODY}`);
  };
}
