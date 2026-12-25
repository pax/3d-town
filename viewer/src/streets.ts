// Brief 143, contract v2.63: the street names on the map (HTML text in a layer of its own) and the line of a searched street.
import { Group, type Mesh, type OrthographicCamera, type Scene, Vector3, type WebGLRenderer } from 'three';
import { Line2 } from 'three/examples/jsm/lines/Line2.js';
import { LineGeometry } from 'three/examples/jsm/lines/LineGeometry.js';
import { LineMaterial } from 'three/examples/jsm/lines/LineMaterial.js';
import { kindOfNode, renderMask, type Mask } from './street-mask';
import { TriIndex } from './tri-index';
import { BAND, CHOICE, GAP_PX, MAX_MPP, REPEAT_PX, arcs, bandCover, coverScore, fits, locate, pointAt, maxNames, overlaps, readable, straightRun, tries, type Box, type Street, type StreetsFile } from './street-choose';
import type { Manifest } from './types';

const STEP_M = 20; // a longer segment gets points between its ends, so that a street follows the ground
const LIFT_M = 0.5; // the anchor of a name, above the ground
const HIGHLIGHT_MS = 6000;
/** A name that does not fit at its size is tried smaller. Not below: 10 px is too small to read. */
const SMALLER_PX = [12, 11];
/** A place this far over the limits on the screen line is not looked at again. */
const ROUGH = { hard: 0.3, tree: 0.6, run: 0, column: 0, mid: 0 };
/** A bridge carries the street when its deck does not reach this far to the sides of it. */
const DECK_SIDE_M = 18;
/** Mask pixels for one screen pixel. */
const MASK_SCALE = 0.5;
const FONT_PX: Record<Street['class'], number> = { 1: 14, 2: 13, 3: 12 };

interface Line { p: Float32Array; cum: Float64Array; y: Float32Array | null; box: [number, number, number, number] }
/** A name on the map: the street, its line, the place (metres along the line), and the three world points that position it. */
interface Placed { street: number; line: number; s: number; at: Vector3; a: Vector3; b: Vector3; w: number; h: number; px: number; angle: number; deck: boolean; score: number; el: HTMLElement }

export interface StreetOpts {
  renderer: WebGLRenderer;
  scene: Scene;
  host: HTMLElement;
  manifest: Manifest;
  base: string;
  camera: () => OrthographicCamera;
  size: () => [number, number];
  /** Metres of ground for one screen pixel. */
  mpp: () => number;
  /** The lowest and highest ground of the scene. */
  yRange: [number, number];
  /** The overview terrain: a fast height for every street point. */
  ground: () => Mesh[];
  /** The terrain that is shown now: the height of a chosen name. */
  terrain: () => Mesh[];
  /** Screen boxes that a name must not meet: the title, the controls, open windows, place labels. */
  obstacles: () => Box[];
  requestRender: () => void;
  log: (...a: unknown[]) => void;
}

function prepare(flat: number[]): Line {
  const p: number[] = [flat[0]!, flat[1]!];
  for (let i = 2; i < flat.length; i += 2) {
    const [x0, z0, x1, z1] = [flat[i - 2]!, flat[i - 1]!, flat[i]!, flat[i + 1]!];
    const n = Math.max(1, Math.ceil(Math.hypot(x1 - x0, z1 - z0) / STEP_M));
    for (let k = 1; k <= n; k++) p.push(x0 + ((x1 - x0) * k) / n, z0 + ((z1 - z0) * k) / n);
  }
  const xs = p.filter((_, i) => i % 2 === 0);
  const zs = p.filter((_, i) => i % 2 === 1);
  return { p: Float32Array.from(p), cum: arcs(p), y: null, box: [Math.min(...xs), Math.min(...zs), Math.max(...xs), Math.max(...zs)] };
}

export function createStreets(o: StreetOpts) {
  const file = o.manifest.files.streets;
  let streets: Street[] = [];
  let lines: Line[][] = [];
  let loading: Promise<void> | null = null;
  let on = true;
  let placed: Placed[] = [];
  let timer = 0;
  const indexes = new WeakMap<object, TriIndex>();
  const indexOf = (m: Mesh): TriIndex => {
    let t = indexes.get(m.geometry);
    if (!t) indexes.set(m.geometry, (t = new TriIndex(m)));
    return t;
  };
  /** `rejected`: why the places of the last choice did not take a name (debug). */
  const stats = { chooses: 0, chooseMs: 0, frameMs: 0, rejected: { short: 0, off: 0, taken: 0, hidden: 0 } };
  const no = (why: keyof typeof stats.rejected): null => {
    stats.rejected[why]++;
    return null;
  };

  function load(): Promise<void> {
    if (!file) return Promise.resolve();
    loading ??= fetch(`${o.base}/${file.path}?v=${encodeURIComponent(o.manifest.built)}`)
      .then((r) => {
        if (!r.ok) throw new Error(`${file.path}: ${r.status}`);
        return r.json() as Promise<StreetsFile>;
      })
      .then(async (d) => {
        await document.fonts.ready; // the width of a name depends on the font
        streets = d.streets;
        lines = streets.map((s) => s.lines.map(prepare));
        soon(0);
      })
      .catch((e) => console.warn('streets:', e)); // the map works without names
    return loading;
  }

  // ---- heights ----
  function heightIn(meshes: Mesh[], x: number, z: number, fallback: number): number {
    let best = -Infinity;
    for (const m of meshes) best = Math.max(best, indexOf(m).heightAt(x, z));
    return Number.isFinite(best) ? best : fallback;
  }
  function heights(line: Line): Float32Array {
    if (line.y) return line.y;
    const ground = o.ground();
    const y = new Float32Array(line.p.length / 2);
    let last = o.yRange[0];
    for (let i = 0; i < y.length; i++) y[i] = last = heightIn(ground, line.p[2 * i]!, line.p[2 * i + 1]!, last);
    return (line.y = y);
  }
  /** The bridge decks that are drawn now. */
  function decksNow(): Mesh[] {
    const out: Mesh[] = [];
    o.scene.traverseVisible((m) => {
      const name = m.name || m.parent?.name || '';
      if ((m as Mesh).isMesh && kindOfNode(name) === 5 && name !== 'piers' && name !== 'breakwaters') out.push(m as Mesh);
    });
    return out;
  }
  /** The height of the deck that carries the line at (x, z), or -Infinity: a bridge that only crosses the street reaches far to its sides. */
  function deckAt(line: Line, s: number, x: number, z: number, decks: Mesh[]): number {
    const y = heightIn(decks, x, z, -Infinity);
    if (y === -Infinity) return y;
    const [i] = locate(line.cum, s);
    const dx = line.p[2 * i + 2]! - line.p[2 * i]!, dz = line.p[2 * i + 3]! - line.p[2 * i + 1]!;
    const k = DECK_SIDE_M / (Math.hypot(dx, dz) || 1);
    const beside = [1, -1].some((side) => heightIn(decks, x - side * dz * k, z + side * dx * k, -Infinity) !== -Infinity);
    return beside ? -Infinity : y;
  }
  /** The world point at `s` metres along a line, on the given terrain or on the bridge that carries it. */
  function worldAt(line: Line, s: number, terrain: Mesh[], decks: Mesh[]): Vector3 {
    const [i, t] = locate(line.cum, s);
    const x = line.p[2 * i]! + (line.p[2 * i + 2]! - line.p[2 * i]!) * t;
    const z = line.p[2 * i + 1]! + (line.p[2 * i + 3]! - line.p[2 * i + 1]!) * t;
    const y = heights(line);
    const ground = heightIn(terrain, x, z, y[i]! + (y[i + 1]! - y[i]!) * t);
    return new Vector3(x, Math.max(ground, deckAt(line, s, x, z, decks)) + LIFT_M, z);
  }

  // ---- projection (orthographic: a linear map from the world to the screen) ----
  function projector(): (x: number, y: number, z: number) => [number, number] {
    const cam = o.camera();
    const [w, h] = o.size();
    const v = new Vector3();
    return (x, y, z) => {
      v.set(x, y, z).project(cam);
      return [((v.x + 1) / 2) * w, ((1 - v.y) / 2) * h];
    };
  }
  /** False when the box of a line cannot be on the screen. */
  function near(line: Line, to: ReturnType<typeof projector>): boolean {
    const [w, h] = o.size();
    const [x0, z0, x1, z1] = line.box;
    let a = Infinity, b = Infinity, c = -Infinity, d = -Infinity;
    for (const y of o.yRange) {
      for (const [x, z] of [[x0, z0], [x1, z0], [x0, z1], [x1, z1]] as const) {
        const [px, py] = to(x, y, z);
        a = Math.min(a, px);
        b = Math.min(b, py);
        c = Math.max(c, px);
        d = Math.max(d, py);
      }
    }
    return c >= 0 && d >= 0 && a <= w && b <= h;
  }

  // ---- widths ----
  const widths = new Map<string, number>();
  const ctx = document.createElement('canvas').getContext('2d')!;
  function textWidth(name: string, px: number): number {
    const key = `${px}|${name}`;
    let w = widths.get(key);
    if (w === undefined) {
      ctx.font = `800 ${px}px ${getComputedStyle(o.host).fontFamily}`;
      widths.set(key, (w = Math.ceil(ctx.measureText(name).width) + 4));
    }
    return w;
  }

  /** The start and the end of each word of a name, in pixels from the start of the text. */
  function wordSpans(name: string, px: number): [number, number][] {
    const all = textWidth(name, px) - 4;
    let at = 0;
    return name.split(' ').map((word) => {
      const w = textWidth(word, px) - 4;
      const span: [number, number] = [at, Math.min(all, at + w)];
      at += w + px * 0.27;
      return span;
    });
  }

  /** A candidate at `s` metres along a line, or null when it does not fit there. */
  function candidate(street: number, li: number, s: number, size: number, screen: Float64Array, cum: Float64Array, taken: Box[], terrain: Mesh[], decks: Mesh[], mask: () => Mask, to: ReturnType<typeof projector>): Omit<Placed, 'el'> | null {
    const line = lines[street]![li]!;
    const w = textWidth(streets[street]!.name, size);
    const h = size + 4;
    // `s` is in metres; `screen` and `cum` are the same line in pixels
    const [i, t] = locate(line.cum, s);
    const px = cum[i]! + (cum[i + 1]! - cum[i]!) * t;
    const run = straightRun(screen, cum, px, w);
    if (!run) return no('short');
    const [vw, vh] = o.size();
    if (run.some(([x, y]) => x < 2 || y < 2 || x > vw - 2 || y > vh - 2)) return no('off');
    // first on the screen line, with room to spare: the exact heights are read only for a place that can pass
    const spans = wordSpans(streets[street]!.name, size);
    const [mx, my] = pointAt(screen, cum, px);
    const flat: Box = { x: (mx + (run[0][0] + run[1][0]) / 2) / 2, y: (my + (run[0][1] + run[1][1]) / 2) / 2, w: w - 4, h: BAND * size, angle: readable(run[1][0] - run[0][0], run[1][1] - run[0][1]) };
    if (taken.some((q) => overlaps({ ...flat, h }, q, GAP_PX / 2))) return no('taken');
    const rough = bandCover(mask(), flat, [], true, CHOICE, ROUGH);
    if (rough.hard > ROUGH.hard || rough.tree > ROUGH.tree) return no('hidden');
    // the ends of the text, back in metres along the line
    const metres = (q: number): number => {
      const [j, u] = locate(cum, q);
      return line.cum[j]! + (line.cum[j + 1]! - line.cum[j]!) * u;
    };
    const s0 = metres(px - w / 2), s1 = metres(px + w / 2);
    const at = worldAt(line, s, terrain, decks);
    const a = worldAt(line, s0, terrain, decks);
    const b = worldAt(line, s1, terrain, decks);
    const [ax, ay] = to(a.x, a.y, a.z);
    const [bx, by] = to(b.x, b.y, b.z);
    const [x, y] = to(at.x, at.y, at.z);
    const angle = readable(bx - ax, by - ay);
    const box: Box = { x, y, w, h, angle };
    if (taken.some((q) => overlaps(box, q, GAP_PX))) return no('taken');
    const band: Box = { x, y, w: w - 4, h: BAND * size, angle };
    let cover = bandCover(mask(), band, spans, false, CHOICE, CHOICE);
    let deck = false;
    // a bridge that carries the street is its ground (read only when a bridge is in the way)
    if (!fits(cover, size, CHOICE) && decks.length) {
      deck = [s0, s, s1].some((q) => {
        const p = worldAt(line, q, terrain, []);
        return deckAt(line, q, p.x, p.z, decks) !== -Infinity;
      });
      if (deck) cover = bandCover(mask(), band, spans, true, CHOICE, CHOICE);
    }
    if (!fits(cover, size, CHOICE)) return no('hidden');
    return { street, line: li, s, at, a, b, w, h, px: size, angle, deck, score: coverScore(cover) };
  }

  /** Choose the names for the view. The names of the last choice stay where they still fit. */
  function choose(): void {
    if (!on || !streets.length) return;
    const t0 = performance.now();
    stats.rejected = { short: 0, off: 0, taken: 0, hidden: 0 };
    const to = projector();
    const mpp = o.mpp();
    const [vw, vh] = o.size();
    const max = maxNames(vw, vh);
    const terrain = o.terrain();
    const decks = decksNow();
    let drawn: Mask | null = null; // rendered when the first name needs it
    const mask = (): Mask => (drawn ??= renderMask(o.renderer, o.scene, o.camera(), vw, vh, MASK_SCALE));
    const taken = o.obstacles();
    const names: { name: string; x: number; y: number }[] = [];
    const next: Placed[] = [];
    const old = new Map<number, Placed[]>();
    for (const p of placed) old.set(p.street, [...(old.get(p.street) ?? []), p]);

    interface Seen { street: number; li: number; screen: Float64Array; cum: Float64Array; from: number; till: number }
    const byStreet = new Map<number, Seen[]>();
    const seen = (street: number): Seen[] => {
      let list = byStreet.get(street);
      if (list) return list;
      list = [];
      for (const [li, line] of lines[street]!.entries()) {
        if (!near(line, to)) continue;
        const y = heights(line);
        const screen = new Float64Array(line.p.length);
        for (let i = 0; i < y.length; i++) [screen[2 * i], screen[2 * i + 1]] = to(line.p[2 * i]!, y[i]! + LIFT_M, line.p[2 * i + 1]!);
        const cum = arcs(screen);
        // the stretches inside the screen
        let first = -1;
        for (let i = 0; i <= y.length; i++) {
          const inside = i < y.length && screen[2 * i]! >= 0 && screen[2 * i]! <= vw && screen[2 * i + 1]! >= 0 && screen[2 * i + 1]! <= vh;
          if (inside && first < 0) first = i;
          if (!inside && first >= 0) {
            if (i - 1 > first) list.push({ street, li, screen, cum, from: cum[first]!, till: cum[i - 1]! });
            first = -1;
          }
        }
      }
      list.sort((a, b) => b.till - b.from - (a.till - a.from));
      byStreet.set(street, list);
      return list;
    };

    /** True when the same name is near the place already. */
    const repeats = (c: Omit<Placed, 'el'>): boolean => {
      const name = streets[c.street]!.name;
      const [x, y] = to(c.at.x, c.at.y, c.at.z);
      return names.some((n) => n.name === name && Math.hypot(n.x - x, n.y - y) < REPEAT_PX);
    };
    const add = (c: Omit<Placed, 'el'> | null, el?: HTMLElement): boolean => {
      if (!c || next.length >= max || repeats(c)) return false;
      const [x, y] = to(c.at.x, c.at.y, c.at.z);
      names.push({ name: streets[c.street]!.name, x, y });
      taken.push({ x, y, w: c.w, h: c.h, angle: c.angle });
      const label = el ?? makeLabel(c.street);
      label.style.fontSize = c.px === FONT_PX[streets[c.street]!.class] ? '' : `${c.px}px`;
      next.push({ ...c, el: label });
      return true;
    };
    /** The sizes of a class: its own, then the smaller ones. */
    const sizes = (cls: Street['class']): number[] => [FONT_PX[cls], ...SMALLER_PX.filter((px) => px < FONT_PX[cls])];
    const fit = (street: number): void => {
      if (next.length >= max) return;
      // the largest size that fits somewhere on the street, at the place with the least cover
      for (const size of sizes(streets[street]!.class)) {
        let best: Omit<Placed, 'el'> | null = null;
        for (const v of seen(street)) {
          const line = lines[street]![v.li]!;
          for (const px of tries(v.from, v.till, textWidth(streets[street]!.name, size))) {
            const [j, u] = locate(v.cum, px);
            const s = line.cum[j]! + (line.cum[j + 1]! - line.cum[j]!) * u;
            const c = candidate(street, v.li, s, size, v.screen, v.cum, taken, terrain, decks, mask, to);
            if (c && (!best || c.score < best.score) && !repeats(c)) best = c;
            if (best?.score === 0) break;
          }
          if (best?.score === 0) break;
        }
        if (add(best)) return;
      }
    };

    for (const cls of [1, 2, 3] as const) {
      if (mpp > MAX_MPP[cls]) continue;
      // first the names that are on the map already: they must not jump
      for (const p of placed) {
        if (streets[p.street]!.class !== cls) continue;
        const v = seen(p.street).find((q) => q.li === p.line);
        if (v) {
          // the full size again when it fits
          for (const size of sizes(cls).filter((px) => px >= p.px).concat(sizes(cls).filter((px) => px < p.px))) {
            if (add(candidate(p.street, p.line, p.s, size, v.screen, v.cum, taken, terrain, decks, mask, to), p.el)) break;
          }
        }
      }
      const rest = streets
        .flatMap((s, i) => (s.class === cls && !next.some((p) => p.street === i) && seen(i).length ? [i] : []))
        .sort((a, b) => seen(b)[0]!.till - seen(b)[0]!.from - (seen(a)[0]!.till - seen(a)[0]!.from) || a - b);
      for (const i of rest) {
        if (next.length >= max) break;
        fit(i);
      }
    }
    // a long street takes its name again, after the other streets had their turn
    for (const p of [...next]) fit(p.street);

    const keep = new Set(next.map((p) => p.el));
    for (const p of placed) if (!keep.has(p.el)) p.el.remove();
    placed = next;
    stats.chooses++;
    chosenAt = view();
    frame();
    o.host.classList.remove('turned');
    stats.chooseMs = performance.now() - t0;
    o.log('streets', next.length, 'names', stats.chooseMs.toFixed(1), 'ms', JSON.stringify(stats.rejected));
  }

  function makeLabel(street: number): HTMLElement {
    const el = document.createElement('div');
    el.className = `street street-${streets[street]!.class}`;
    el.textContent = streets[street]!.name;
    o.host.append(el);
    return el;
  }

  /** The turn, the tilt and the zoom of the camera, without its place: a pure pan keeps the names over the same ground. */
  const view = (): number[] => [...o.camera().quaternion.toArray(), o.mpp()];
  let chosenAt: number[] = [];

  /** Move the chosen names with the camera. */
  function frame(): void {
    if (!placed.length) return;
    const t0 = performance.now();
    // A turn, a tilt or a zoom moves the names against the objects: they fade out until the view rests and the choice is new.
    if (!o.host.classList.contains('turned') && view().some((v, i) => Math.abs(v - chosenAt[i]!) > 1e-4 * Math.max(1, Math.abs(v)))) {
      o.host.classList.add('turned');
      soon();
    }
    const to = projector();
    const mpp = o.mpp();
    const [w, h] = o.size();
    const blocked = o.obstacles();
    for (const p of placed) {
      const [x, y] = to(p.at.x, p.at.y, p.at.z);
      const [ax, ay] = to(p.a.x, p.a.y, p.a.z);
      const [bx, by] = to(p.b.x, p.b.y, p.b.z);
      p.angle = readable(bx - ax, by - ay, p.angle);
      const box: Box = { x, y, w: p.w, h: p.h, angle: p.angle };
      // out of the screen, under a window, or far past the zoom of its class: hidden until the next choice
      const off = x < 0 || y < 0 || x > w || y > h || mpp > MAX_MPP[streets[p.street]!.class] * 1.15 || blocked.some((q) => overlaps(box, q));
      p.el.style.visibility = off ? 'hidden' : '';
      if (!off) p.el.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px) rotate(${p.angle.toFixed(2)}deg) translate(-50%, -50%)`;
    }
    stats.frameMs = performance.now() - t0;
  }

  /** Choose again when the view rests. */
  function soon(ms = 220): void {
    if (!on || !streets.length) return;
    clearTimeout(timer);
    timer = window.setTimeout(() => {
      timer = 0;
      choose();
    }, ms);
  }

  function clearNames(): void {
    for (const p of placed) p.el.remove();
    placed = [];
  }
  function setOn(v: boolean): void {
    on = v;
    if (v) soon(0);
    else {
      clearTimeout(timer);
      timer = 0;
      clearNames();
    }
  }

  // ---- the line of a searched street ----
  let mark: Group | null = null;
  let markTimer = 0;
  const widthsPx = [9, 5];
  function unmark(): void {
    clearTimeout(markTimer);
    if (!mark) return;
    o.scene.remove(mark);
    for (const c of mark.children as Line2[]) {
      c.geometry.dispose();
      c.material.dispose();
    }
    mark = null;
    o.requestRender();
  }
  function highlight(street: number): void {
    unmark();
    const meshes = o.terrain();
    mark = new Group();
    mark.name = 'street-mark';
    for (const line of lines[street]!) {
      const y = heights(line);
      const pts: number[] = [];
      for (let i = 0; i < y.length; i++) pts.push(line.p[2 * i]!, heightIn(meshes, line.p[2 * i]!, line.p[2 * i + 1]!, y[i]!) + 1, line.p[2 * i + 1]!);
      for (const [k, color] of [[0, 0x3a1500], [1, 0xffb020]] as const) {
        const material = new LineMaterial({ color, linewidth: widthsPx[k]!, transparent: true, opacity: 0.9, depthTest: false, depthWrite: false });
        material.resolution.set(...o.size());
        const l = new Line2(new LineGeometry().setPositions(pts), material);
        l.renderOrder = 10 + k;
        l.frustumCulled = false;
        mark.add(l);
      }
    }
    o.scene.add(mark);
    markTimer = window.setTimeout(unmark, HIGHLIGHT_MS);
    o.requestRender();
  }

  /** The box of a street on the ground [x0, z0, x1, z1] and its height there. */
  function extent(street: number): { box: [number, number, number, number]; y: number } {
    const list = lines[street]!;
    const box: [number, number, number, number] = [Math.min(...list.map((l) => l.box[0])), Math.min(...list.map((l) => l.box[1])), Math.max(...list.map((l) => l.box[2])), Math.max(...list.map((l) => l.box[3]))];
    return { box, y: heightIn(o.ground(), (box[0] + box[2]) / 2, (box[1] + box[3]) / 2, o.yRange[0]) };
  }

  /** For measurements: what lies over each shown name, over its whole box and over the band of its letters (brief 146). */
  function cover(): { name: string; class: number; px: number; box: number; hard: number; tree: number; run: number; mid: boolean; fits: boolean }[] {
    const [vw, vh] = o.size();
    const mask = renderMask(o.renderer, o.scene, o.camera(), vw, vh, 1);
    const to = projector();
    return placed.filter((p) => p.el.style.visibility !== 'hidden').map((p) => {
      const [x, y] = to(p.at.x, p.at.y, p.at.z);
      const name = streets[p.street]!.name;
      const whole = bandCover(mask, { x, y, w: p.w, h: p.h, angle: p.angle }, [], false);
      const band = bandCover(mask, { x, y, w: p.w - 4, h: BAND * p.px, angle: p.angle }, wordSpans(name, p.px), p.deck);
      return { name, class: streets[p.street]!.class, px: p.px, box: whole.hard + whole.tree, ...band, fits: fits(band, p.px) };
    });
  }

  return {
    has: !!file,
    cover,
    load,
    frame,
    soon,
    setOn,
    on: (): boolean => on,
    highlight,
    unmark,
    extent,
    list: (): Street[] => streets,
    stats,
    /** For tests and measurements: the names on the screen now. */
    shown: () => (o.host.classList.contains('turned') ? [] : placed).filter((p) => p.el.style.visibility !== 'hidden').map((p) => {
      const r = p.el.getBoundingClientRect();
      return { name: streets[p.street]!.name, class: streets[p.street]!.class, x: r.x + r.width / 2, y: r.y + r.height / 2, w: p.w, h: p.h, angle: p.angle };
    }),
    marked: (): boolean => mark !== null,
    pending: (): boolean => timer !== 0,
    choose,
  };
}
