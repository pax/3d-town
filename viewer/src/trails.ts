// Routes, piste lines, lift cables and place labels of an area scene (scene contract v2.31, trails.md section 9).
// The lines are `LineSegments2` batches: one object for each layer and state, not one for each line.
import {
  BufferGeometry,
  CanvasTexture,
  Color,
  Float32BufferAttribute,
  Group,
  Mesh,
  OrthographicCamera,
  Points,
  PointsMaterial,
  Raycaster,
  Vector3,
} from 'three';
import { LineMaterial } from 'three/examples/jsm/lines/LineMaterial.js';
import { LineSegments2 } from 'three/examples/jsm/lines/LineSegments2.js';
import { LineSegmentsGeometry } from 'three/examples/jsm/lines/LineSegmentsGeometry.js';
import { NEAR_MPP, TRACK_COLOUR, TRACK_WIDTH_PX, trackOpacity, alwaysShown, chooseLabels, distToSegment2, routeColour, type LabelCandidate, type LineKind, type Place, type RouteLine, type RoutesFile, type TrackKind, type TracksFile } from './routes';

/** A line lies this far above the ground (metres), so that the 20 m and 40 m terrain meshes do not cut it. A lift cable carries its own height. */
export const LINE_LIFT_M = 2;
/** Depth bias towards the camera (metres along the view direction): the line wins against the terrain where both are within this distance.
 *  The overview terrain has 40 m cells and cuts a line by more metres than a 20 m tile: the bias grows with the screen scale (`mpp`, metres for one pixel). */
export const DEPTH_BIAS_M = 6;
export const depthBias = (mpp: number): number => Math.min(40, DEPTH_BIAS_M + 4 * mpp);
/** A click within this distance (CSS px) of a line selects it. */
export const PICK_PX = 8;

export async function loadTrails(base: string, files: { routes: { path: string }; places?: { path: string } }, query: string): Promise<{ data: RoutesFile; places: Place[] }> {
  const get = async <T>(path: string): Promise<T> => {
    const res = await fetch(`${base}/${path}${query}`);
    if (!res.ok) throw new Error(`${path}: HTTP ${res.status}`);
    return (await res.json()) as T;
  };
  const [data, pl] = await Promise.all([get<RoutesFile>(files.routes.path), files.places ? get<{ places: Place[] }>(files.places.path) : Promise.resolve({ places: [] as Place[] })]);
  if (data.schema !== 1) throw new Error('routes.json: schema necunoscută');
  return { data, places: pl.places };
}

export async function loadTracks(base: string, file: { path: string; sha256?: string }): Promise<TracksFile> {
  const res = await fetch(`${base}/${file.path}?v=${(file.sha256 ?? '').slice(0, 12)}`);
  if (!res.ok) throw new Error(`${file.path}: HTTP ${res.status}`);
  const data = (await res.json()) as TracksFile;
  if (data.schema !== 1 || !Array.isArray(data.tracks)) throw new Error('tracks.json: schemă necunoscută');
  return data;
}

/** The heat layer of the owner's own tracks: one batch of line segments (one draw call), one hot colour, low opacity with normal
 *  blending, so that repeated passes add up. It is off until the viewer turns it on. The filter by kind rebuilds the batch. */
export class TracksLayer {
  readonly group = new Group();
  readonly data: TracksFile;
  private mesh: LineSegments2 | null = null;
  private readonly material: LineMaterial;
  private kinds: ReadonlySet<TrackKind>;
  private on = false;
  /** Segments in the batch now. */
  segments = 0;

  constructor(data: TracksFile) {
    this.data = data;
    this.material = lineMaterial(TRACK_WIDTH_PX, trackOpacity(data.activities));
    this.kinds = new Set(data.tracks.map((t) => t.kind));
    this.group.name = 'tracks';
    this.rebuild();
    this.group.visible = false;
  }

  private rebuild(): void {
    if (this.mesh) {
      this.group.remove(this.mesh);
      this.mesh.geometry.dispose();
      this.mesh = null;
    }
    const c = new Color(TRACK_COLOUR);
    const pos: number[] = [];
    for (const t of this.data.tracks) {
      if (!this.kinds.has(t.kind)) continue;
      const v = t.xyz;
      for (let i = 0; i + 5 < v.length; i += 3) pos.push(v[i]!, v[i + 1]! + LINE_LIFT_M, v[i + 2]!, v[i + 3]!, v[i + 4]! + LINE_LIFT_M, v[i + 5]!);
    }
    this.segments = pos.length / 6;
    if (!pos.length) return;
    const col = new Array<number>(pos.length).fill(0);
    for (let i = 0; i < col.length; i += 3) [col[i], col[i + 1], col[i + 2]] = [c.r, c.g, c.b];
    const g = new LineSegmentsGeometry();
    g.setPositions(pos);
    g.setColors(col);
    this.mesh = new LineSegments2(g, this.material);
    this.mesh.renderOrder = 2.5;     // over the hiking core (2), under the lift cables (3): a pass along a marked route stays visible
    this.mesh.frustumCulled = false;
    this.mesh.name = 'tracks_heat';
    this.group.add(this.mesh);
  }

  setOn(on: boolean): void {
    this.on = on;
    this.group.visible = on;
  }

  isOn(): boolean {
    return this.on;
  }

  /** Show only these kinds. */
  setKinds(kinds: Iterable<TrackKind>): void {
    this.kinds = new Set(kinds);
    this.rebuild();
  }

  kindsOn(): TrackKind[] {
    return [...this.kinds];
  }

  /** Canvas size (CSS px) for the line width. The depth bias comes from `Trails.update`. */
  update(width: number, height: number): void {
    this.material.resolution.set(width, height);
  }
}

interface Batch {
  kind: LineKind;
  /** One mesh for a layer and a state: `casing` is the white edge of a hiking line. */
  mesh: LineSegments2;
  material: LineMaterial;
}

export interface LineHit {
  lineId: number;
  line: RouteLine;
  /** Scene point on the line, nearest to the click. */
  point: Vector3;
  px: number;
}

const bias = { value: 0 };

export function lineMaterial(width: number, opacity = 1): LineMaterial {
  const m = new LineMaterial({ linewidth: width, vertexColors: true, transparent: true, opacity, worldUnits: false, depthTest: true, depthWrite: false });
  m.vertexShader = m.vertexShader
    .replace('#include <clipping_planes_pars_vertex>', '#include <clipping_planes_pars_vertex>\n\t\tuniform float uBias;')
    .replace('gl_Position = clip;', 'clip.z -= uBias * clip.w;\n\t\t\tgl_Position = clip;');
  m.uniforms.uBias = bias;
  return m;
}

let dotTexture: CanvasTexture | null = null;
function dot(): CanvasTexture {
  if (dotTexture) return dotTexture;
  const c = document.createElement('canvas');
  c.width = c.height = 32;
  const g = c.getContext('2d')!;
  g.fillStyle = '#fff';
  g.beginPath();
  g.arc(16, 16, 15, 0, Math.PI * 2);
  g.fill();
  g.fillStyle = '#3b444b';
  g.beginPath();
  g.arc(16, 16, 10, 0, Math.PI * 2);
  g.fill();
  return (dotTexture = new CanvasTexture(c));
}

let probeTexture: CanvasTexture | null = null;
function probeDot(): CanvasTexture {
  if (probeTexture) return probeTexture;
  const c = document.createElement('canvas');
  c.width = c.height = 32;
  const g = c.getContext('2d')!;
  g.fillStyle = '#fff';
  g.beginPath();
  g.arc(16, 16, 15, 0, Math.PI * 2);
  g.fill();
  g.fillStyle = '#e0662b';
  g.beginPath();
  g.arc(16, 16, 10, 0, Math.PI * 2);
  g.fill();
  return (probeTexture = new CanvasTexture(c));
}

/** The lines, the lift stations, the selection and the labels of one area scene. */
export class Trails {
  readonly group = new Group();
  readonly data: RoutesFile;
  readonly places: Place[];
  readonly on: Record<LineKind, boolean> = { hiking: true, bike: true, piste: true, lift: true };
  winter = false;
  selected: string | null = null;
  private readonly batches: Batch[] = [];
  private readonly stations: Points | null;
  private highlight: Group | null = null;
  private readonly lineIds: number[];
  /** Projected vertices for picking, rebuilt when the camera changes. */
  private projected: { camKey: string; xy: Float32Array[] } | null = null;
  private readonly labelEls = new Map<string, HTMLElement>();
  private readonly labelSize = new Map<string, [number, number]>();
  /** The boxes of the labels on the screen now: the street names keep free of them. */
  labelBoxes: { x: number; y: number; w: number; h: number; angle: number }[] = [];
  private occluded = new Map<string, boolean>();
  private readonly raycaster = new Raycaster();
  /** Depth bias of the last frame, in metres. */
  biasM = DEPTH_BIAS_M;

  constructor(data: RoutesFile, places: Place[], private labelHost: HTMLElement) {
    this.data = data;
    this.places = places;
    this.lineIds = Object.keys(data.lines).map(Number);
    this.group.name = 'trails';
    this.build();
    const pts: number[] = [];
    for (const id of this.lineIds) {
      const l = data.lines[String(id)]!;
      if (l.kind !== 'lift' || l.xyz.length < 6) continue;
      pts.push(l.xyz[0]!, l.xyz[1]!, l.xyz[2]!, l.xyz[l.xyz.length - 3]!, l.xyz[l.xyz.length - 2]!, l.xyz[l.xyz.length - 1]!);
    }
    if (pts.length) {
      const g = new BufferGeometry();
      g.setAttribute('position', new Float32BufferAttribute(pts, 3));
      this.stations = new Points(g, new PointsMaterial({ map: dot(), size: 9, sizeAttenuation: false, transparent: true, alphaTest: 0.4, depthWrite: false }));
      this.stations.renderOrder = 6;
      this.stations.name = 'lift_stations';
      this.stations.frustumCulled = false;
      this.group.add(this.stations);
    } else this.stations = null;
    this.makeLabels();
    this.applyLook();
  }

  /** The keys of the routes that are drawn in the view now: a line has the colour of its first route, so only that route counts. A vertex inside the view puts a line in. */
  routesOnScreen(cam: OrthographicCamera): Set<string> {
    const out = new Set<string>();
    const v = new Vector3();
    for (const id of this.lineIds) {
      const l = this.data.lines[String(id)]!;
      const first = l.routes[0];
      if (first === undefined || out.has(first)) continue;
      for (let i = 0; i + 2 < l.xyz.length; i += 3) {
        v.set(l.xyz[i]!, l.xyz[i + 1]!, l.xyz[i + 2]!).project(cam);
        if (v.x >= -1 && v.x <= 1 && v.y >= -1 && v.y <= 1) {
          out.add(first);
          break;
        }
      }
    }
    return out;
  }

  private probePoint: Points | null = null;
  /** Mark one point of the selected route (the hover on the elevation profile), or none. `p` is a scene point on the line, without the lift. */
  probe(p: readonly [number, number, number] | null): void {
    if (!p) {
      if (this.probePoint) this.probePoint.visible = false;
      return;
    }
    if (!this.probePoint) {
      const g = new BufferGeometry();
      g.setAttribute('position', new Float32BufferAttribute([0, 0, 0], 3));
      this.probePoint = new Points(g, new PointsMaterial({ map: probeDot(), size: 16, sizeAttenuation: false, transparent: true, alphaTest: 0.4, depthTest: false, depthWrite: false }));
      this.probePoint.renderOrder = 9;
      this.probePoint.frustumCulled = false;
      this.probePoint.name = 'route_probe';
      this.group.add(this.probePoint);
    }
    this.probePoint.position.set(p[0], p[1] + LINE_LIFT_M, p[2]);
    this.probePoint.visible = true;
  }

  /** Segments of the lines of `kind`, with the colour of the first route of each line. Hiking and piste lines lie `LINE_LIFT_M` over the ground. */
  private segments(kind: LineKind, only?: ReadonlySet<number>): { pos: number[]; col: number[] } {
    const pos: number[] = [];
    const col: number[] = [];
    const c = new Color();
    const lift = kind === 'lift' ? 0 : LINE_LIFT_M;
    for (const id of this.lineIds) {
      if (only && !only.has(id)) continue;
      const l = this.data.lines[String(id)]!;
      if (l.kind !== kind) continue;
      const r = this.data.routes[l.routes[0] ?? ''];
      c.set(r ? routeColour(r) : '#6b4e9b');
      const v = l.xyz;
      for (let i = 0; i + 5 < v.length; i += 3) {
        pos.push(v[i]!, v[i + 1]! + lift, v[i + 2]!, v[i + 3]!, v[i + 4]! + lift, v[i + 5]!);
        col.push(c.r, c.g, c.b, c.r, c.g, c.b);
      }
    }
    return { pos, col };
  }

  private add(kind: LineKind, name: string, pos: number[], col: number[], material: LineMaterial, order: number): void {
    if (!pos.length) return;
    const g = new LineSegmentsGeometry();
    g.setPositions(pos);
    g.setColors(col);
    const mesh = new LineSegments2(g, material);
    mesh.renderOrder = order;
    mesh.frustumCulled = false;
    mesh.name = name;
    this.group.add(mesh);
    this.batches.push({ kind, mesh, material });
  }

  private build(): void {
    for (const kind of ['hiking', 'bike'] as LineKind[]) {
      const s = this.segments(kind);
      this.add(kind, `${kind}_casing`, s.pos, this.casingColours(s.pos.length / 6), lineMaterial(5), 1);
      this.add(kind, kind, s.pos, s.col, lineMaterial(3), 2);
    }
    const p = this.segments('piste');
    this.add('piste', 'piste', p.pos, p.col, lineMaterial(2), 0);      // under the hiking casing (1) and core (2): a hiking route on a piste way stays readable
    const l = this.segments('lift');
    this.add('lift', 'lift', l.pos, l.col, lineMaterial(1.5), 3);
  }

  private casingColours(n: number): number[] {
    return new Array<number>(n * 6).fill(1);
  }

  /** Set the width and the opacity of each batch for the season, and show or hide the layers. */
  applyLook(): void {
    for (const b of this.batches) {
      const casing = b.mesh.name.endsWith('_casing');
      b.mesh.visible = this.on[b.kind];
      const m = b.material;
      if (b.kind === 'hiking' || b.kind === 'bike') {
        m.opacity = this.winter ? 0.5 : 1;
        m.linewidth = casing ? 5 : 3;
      } else if (b.kind === 'piste') {
        // Summer: a thin, dim line on the meadow band. Winter: the band is white, the line gives the difficulty colour.
        m.opacity = this.winter ? 1 : 0.5;
        m.linewidth = this.winter ? 2.5 : 1.5;
      }
    }
    if (this.stations) this.stations.visible = this.on.lift;
    if (this.highlight) this.highlight.visible = this.selected !== null && this.on[this.data.routes[this.selected]?.kind ?? 'hiking'];
  }

  setLayer(kind: LineKind, on: boolean): void {
    this.on[kind] = on;
    this.applyLook();
  }

  setWinter(on: boolean): void {
    this.winter = on;
    this.applyLook();
  }

  /** Resolution of the canvas (CSS px) and depth bias for the camera. Call before each render. */
  update(width: number, height: number, cam: OrthographicCamera, mpp = 0): void {
    for (const b of this.batches) b.material.resolution.set(width, height);
    if (this.highlight) this.highlight.traverse((o) => ((o as LineSegments2).isLineSegments2 && ((o as LineSegments2).material as LineMaterial).resolution.set(width, height)));
    this.biasM = depthBias(mpp);
    bias.value = (2 * this.biasM) / (cam.far - cam.near);
  }

  /** Draw the lines of route `key` in a wide halo. Null clears it. */
  select(key: string | null): void {
    this.probe(null);
    if (this.highlight) {
      this.group.remove(this.highlight);
      this.highlight.traverse((o) => (o as Mesh).geometry?.dispose());
      this.highlight = null;
    }
    const r = key ? this.data.routes[key] : undefined;
    this.selected = r ? key : null;
    if (!r || !key) return;
    const only = new Set(r.lines);
    const s = this.segments(r.kind, only);
    const g = new Group();
    g.name = 'selection';
    const halo = new Array<number>((s.pos.length / 6) * 6).fill(1);
    const c = new Color('#ffd23f');
    for (let i = 0; i < halo.length; i += 3) [halo[i], halo[i + 1], halo[i + 2]] = [c.r, c.g, c.b];
    const mk = (col: number[], w: number, order: number): void => {
      const geo = new LineSegmentsGeometry();
      geo.setPositions(s.pos);
      geo.setColors(col);
      const m = lineMaterial(w);
      const mesh = new LineSegments2(geo, m);
      mesh.renderOrder = order;
      mesh.frustumCulled = false;
      g.add(mesh);
    };
    mk(halo, 9, 4);
    mk(s.col, 4.5, 5);
    this.highlight = g;
    this.group.add(g);
    this.applyLook();
  }

  // ---- picking ----

  private project(cam: OrthographicCamera, w: number, h: number): Float32Array[] {
    const key = `${cam.matrixWorld.elements.join(',')}|${cam.left},${cam.top}|${w}x${h}`;
    if (this.projected?.camKey === key) return this.projected.xy;
    const v = new Vector3();
    const xy = this.lineIds.map((id) => {
      const xyz = this.data.lines[String(id)]!.xyz;
      const out = new Float32Array((xyz.length / 3) * 2);
      for (let i = 0, j = 0; i < xyz.length; i += 3, j += 2) {
        v.set(xyz[i]!, xyz[i + 1]! + (this.data.lines[String(id)]!.kind === 'lift' ? 0 : LINE_LIFT_M), xyz[i + 2]!).project(cam);
        out[j] = ((v.x + 1) / 2) * w;
        out[j + 1] = ((1 - v.y) / 2) * h;
      }
      return out;
    });
    this.projected = { camKey: key, xy };
    return xy;
  }

  /** The line nearest to the click (x, y in CSS px of the canvas) within `PICK_PX`, not hidden by the terrain, or null. */
  pick(x: number, y: number, cam: OrthographicCamera, w: number, h: number, terrain: Mesh[]): LineHit | null {
    const xy = this.project(cam, w, h);
    const cands: { i: number; d2: number; seg: number; t: number }[] = [];
    const lim = PICK_PX * PICK_PX;
    this.lineIds.forEach((id, i) => {
      const l = this.data.lines[String(id)]!;
      if (!this.on[l.kind]) return;
      const p = xy[i]!;
      let best = Infinity;
      let seg = 0;
      for (let k = 0; k + 3 < p.length; k += 2) {
        const d2 = distToSegment2(x, y, p[k]!, p[k + 1]!, p[k + 2]!, p[k + 3]!);
        if (d2 < best) {
          best = d2;
          seg = k / 2;
        }
      }
      if (best <= lim) cands.push({ i, d2: best, seg, t: 0 });
    });
    cands.sort((a, b) => a.d2 - b.d2);
    for (const c of cands.slice(0, 8)) {
      const id = this.lineIds[c.i]!;
      const line = this.data.lines[String(id)]!;
      const k = c.seg * 3;
      const lift = line.kind === 'lift' ? 0 : LINE_LIFT_M;
      const a = new Vector3(line.xyz[k]!, line.xyz[k + 1]! + lift, line.xyz[k + 2]!);
      const b = new Vector3(line.xyz[k + 3]!, line.xyz[k + 4]! + lift, line.xyz[k + 5]!);
      const pa = xy[c.i]!;
      const ax = pa[c.seg * 2]!;
      const ay = pa[c.seg * 2 + 1]!;
      const bx = pa[c.seg * 2 + 2]!;
      const by = pa[c.seg * 2 + 3]!;
      const dx = bx - ax;
      const dy = by - ay;
      const l2 = dx * dx + dy * dy;
      const t = l2 === 0 ? 0 : Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / l2));
      const point = a.lerp(b, t);
      if (this.hiddenBy(point, cam, terrain) !== null) continue;
      return { lineId: id, line, point, px: Math.sqrt(c.d2) };
    }
    return null;
  }

  /** Distance (m, toward the camera) from `p` to the first terrain surface in front of it beyond the depth bias, or null when the point is visible. */
  hiddenBy(p: Vector3, cam: OrthographicCamera, terrain: Mesh[]): number | null {
    const d = this.hitDistance(p, cam, terrain);
    return d !== null && d > this.biasM ? d : null;
  }

  /** Distance from `p` toward the camera to the first terrain surface, or null. */
  hitDistance(p: Vector3, cam: OrthographicCamera, terrain: Mesh[]): number | null {
    const dir = cam.getWorldDirection(new Vector3()).negate(); // toward the camera
    this.raycaster.set(p, dir);
    this.raycaster.near = 0;
    this.raycaster.far = 6000;
    let best = Infinity;
    for (const mesh of terrain) {
      const hits = this.raycaster.intersectObject(mesh, false);
      if (hits[0] && hits[0].distance < best) best = hits[0].distance;
    }
    return Number.isFinite(best) ? best : null;
  }

  /** Depth of a scene point along the view direction, to compare with a building hit. */
  static depthOf(p: Vector3, cam: OrthographicCamera): number {
    return p.clone().sub(cam.position).dot(cam.getWorldDirection(new Vector3()));
  }

  /** Measurement for the report: the share of the line length on screen that the terrain hides, by the distance to the occluder. */
  visibilityStats(cam: OrthographicCamera, terrain: Mesh[], stepM = 40, biasM = this.biasM): Record<string, number> {
    const out = { onScreenM: 0, visibleM: 0, hiddenM: 0, hidden_6_15: 0, hidden_15_30: 0, hidden_over_30: 0, buriedM: 0 };
    const v = new Vector3();
    const down = new Vector3(0, -1, 0);
    const ray = new Raycaster();
    for (const id of this.lineIds) {
      const l = this.data.lines[String(id)]!;
      if (!this.on[l.kind]) continue;
      const lift = l.kind === 'lift' ? 0 : LINE_LIFT_M;
      for (let i = 0; i + 5 < l.xyz.length; i += 3) {
        const a = new Vector3(l.xyz[i]!, l.xyz[i + 1]! + lift, l.xyz[i + 2]!);
        const b = new Vector3(l.xyz[i + 3]!, l.xyz[i + 4]! + lift, l.xyz[i + 5]!);
        const len = a.distanceTo(b);
        const n = Math.max(1, Math.round(len / stepM));
        for (let k = 0; k < n; k++) {
          const p = a.clone().lerp(b, (k + 0.5) / n);
          v.copy(p).project(cam);
          if (Math.abs(v.x) > 1 || Math.abs(v.y) > 1) continue;
          const seg = len / n;
          out.onScreenM += seg;
          const d = this.hitDistance(p, cam, terrain);
          if (d === null || d <= biasM) out.visibleM += seg;
          else {
            out.hiddenM += seg;
            if (d <= 15) out.hidden_6_15 += seg;
            else if (d <= 30) out.hidden_15_30 += seg;
            else out.hidden_over_30 += seg;
          }
          if (l.kind !== 'lift') {
            ray.set(new Vector3(p.x, p.y + 400, p.z), down);
            let top = -Infinity;
            for (const m of terrain) {
              const h = ray.intersectObject(m, false)[0];
              if (h && h.point.y > top) top = h.point.y;
            }
            if (top > p.y + 0.5) out.buriedM += seg;
          }
        }
      }
    }
    return out;
  }

  // ---- labels ----

  private makeLabels(): void {
    for (const p of this.places) {
      const el = document.createElement('div');
      el.className = `place place-${p.kind}`;
      const name = document.createElement('span');
      name.textContent = p.name;
      el.append(name);
      if (p.kind === 'peak' && p.ele_m !== undefined) {
        const e = document.createElement('small');
        e.textContent = `${p.ele_m} m`;
        el.append(e);
      }
      el.hidden = true;
      this.labelHost.append(el);
      this.labelEls.set(p.osm, el);
    }
  }

  /** Recompute which places the terrain hides (a ray from the camera). Call when the view has settled or a tile has loaded. */
  refreshOcclusion(cam: OrthographicCamera, terrain: Mesh[]): void {
    this.occluded = new Map();
    for (const p of this.places) {
      const pt = new Vector3(p.xyz[0], p.xyz[1] + 3, p.xyz[2]);
      const d = this.hitDistance(pt, cam, terrain);
      this.occluded.set(p.osm, d !== null && d > 18);
    }
  }

  /** Place and show the labels for the current view. */
  updateLabels(cam: OrthographicCamera, w: number, h: number, mpp: number, visible = true): void {
    const cands: LabelCandidate[] = [];
    const v = new Vector3();
    const pos = new Map<string, [number, number]>();
    for (const p of this.places) {
      const el = this.labelEls.get(p.osm)!;
      el.hidden = true;
      if (!visible || this.occluded.get(p.osm)) continue;
      if (!alwaysShown(p.kind) && mpp > NEAR_MPP) continue;
      v.set(p.xyz[0], p.xyz[1] + 3, p.xyz[2]).project(cam);
      if (v.x < -1 || v.x > 1 || v.y < -1 || v.y > 1) continue;
      let size = this.labelSize.get(p.osm);
      if (!size) {
        el.hidden = false;
        size = [el.offsetWidth, el.offsetHeight];
        el.hidden = true;
        if (size[0] > 0) this.labelSize.set(p.osm, size);
      }
      const x = ((v.x + 1) / 2) * w;
      const y = ((1 - v.y) / 2) * h;
      pos.set(p.osm, [x, y]);
      cands.push({ id: p.osm, kind: p.kind, x, y: y - size[1] / 2 - 2, w: size[0], h: size[1], ele: p.ele_m });
    }
    this.labelBoxes = [];
    for (const c of chooseLabels(cands)) {
      this.labelBoxes.push({ x: c.x, y: c.y, w: c.w, h: c.h, angle: 0 });
      const el = this.labelEls.get(c.id)!;
      const [x, y] = pos.get(c.id)!;
      el.style.transform = `translate(${Math.round(x)}px, ${Math.round(y)}px) translate(-50%, -100%)`;
      el.hidden = false;
    }
  }

  /** Number of labels that are shown now (tests). */
  labelsShown(): string[] {
    return [...this.labelEls].filter(([, el]) => !el.hidden).map(([k]) => k);
  }

  /** Count of line objects and triangles of the batches (tests and the frame report). */
  batchCount(): number {
    return this.batches.length + (this.highlight ? this.highlight.children.length : 0);
  }
}
