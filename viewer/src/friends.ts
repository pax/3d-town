// The friends layer of an area scene (brief 108): popular segments of the owner's own tracks, only for a link with the key.
// main.ts loads this module only when the address holds `h=`. Nothing of it is in the page without the key.
import { Group, Vector3, type Mesh, type OrthographicCamera } from 'three';
import type { LineMaterial } from 'three/examples/jsm/lines/LineMaterial.js';
import { LineSegments2 } from 'three/examples/jsm/lines/LineSegments2.js';
import { LineSegmentsGeometry } from 'three/examples/jsm/lines/LineSegmentsGeometry.js';
import { CLASSES, FRIEND_TYPES, classOf, countOf, unpack, type FriendSegment, type FriendType } from './friends-data';
import { distToSegment2 } from './routes';
import { LINE_LIFT_M, PICK_PX, lineMaterial, type Trails } from './trails';

/** Fetch and decrypt the file of a scene. Null for any failure: the page shows nothing. */
export async function loadFriends(url: string, key: string, scene: string): Promise<FriendsLayer | null> {
  try {
    const res = await fetch(url, { cache: 'no-cache' });
    if (!res.ok) throw new Error('no file');
    return new FriendsLayer(await unpack(new Uint8Array(await res.arrayBuffer()), key, scene));
  } catch {
    console.debug('friends: layer not available');
    return null;
  }
}

export class FriendsLayer {
  readonly group = new Group();
  readonly types = new Set<FriendType>(FRIEND_TYPES.map((t) => t.key));
  on = true;
  private readonly materials: LineMaterial[];

  constructor(readonly segments: FriendSegment[]) {
    this.group.name = 'friends';
    this.materials = CLASSES.map((c) => lineMaterial(c.width));
    this.rebuild();
  }

  /** One batch for each class, so at most five draw calls. The stronger class lies on top. */
  private rebuild(): void {
    for (const m of [...this.group.children] as LineSegments2[]) {
      this.group.remove(m);
      m.geometry.dispose();
    }
    const pos: number[][] = CLASSES.map(() => []);
    for (const s of this.segments) {
      const out = pos[classOf(countOf(s.n, this.types))];
      if (!out) continue;
      const v = s.xyz;
      for (let i = 0; i + 5 < v.length; i += 3) out.push(v[i]!, v[i + 1]! + LINE_LIFT_M, v[i + 2]!, v[i + 3]!, v[i + 4]! + LINE_LIFT_M, v[i + 5]!);
    }
    CLASSES.forEach((c, k) => {
      const p = pos[k]!;
      if (!p.length) return;
      const hex = parseInt(c.colour.slice(1), 16);
      const rgb = [(hex >> 16) / 255, ((hex >> 8) & 255) / 255, (hex & 255) / 255].map((x) => (x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4)); // vertex colours are linear
      const g = new LineSegmentsGeometry();
      g.setPositions(p);
      g.setColors(p.map((_, i) => rgb[i % 3]!));
      const mesh = new LineSegments2(g, this.materials[k]!);
      mesh.renderOrder = 2.6 + k * 0.05; // over the hiking core (2), under the lift cables (3)
      mesh.frustumCulled = false;
      mesh.name = `friends_${k}`;
      this.group.add(mesh);
    });
  }

  setOn(on: boolean): void {
    this.on = on;
    this.group.visible = on;
  }

  setType(type: FriendType, on: boolean): void {
    if (on) this.types.add(type);
    else this.types.delete(type);
    this.rebuild();
  }

  /** Canvas size (CSS px) for the line width. The depth bias comes from `Trails.update`. */
  update(width: number, height: number): void {
    for (const m of this.materials) m.resolution.set(width, height);
  }

  /** The counts by type of the segment under a tap (x, y in CSS px of the canvas), or null. */
  describe(x: number, y: number, cam: OrthographicCamera, w: number, h: number, terrain: Mesh[], trails: Trails): string | null {
    if (!this.on) return null;
    const v = new Vector3();
    const screen = (s: FriendSegment, i: number): [number, number] => {
      v.set(s.xyz[i]!, s.xyz[i + 1]! + LINE_LIFT_M, s.xyz[i + 2]!).project(cam);
      return [((v.x + 1) / 2) * w, ((1 - v.y) / 2) * h];
    };
    const near: { d2: number; s: FriendSegment; point: Vector3 }[] = [];
    for (const s of this.segments) {
      if (countOf(s.n, this.types) === 0) continue;
      let best = PICK_PX * PICK_PX;
      let at = -1;
      let a = screen(s, 0);
      for (let i = 3; i + 2 < s.xyz.length; i += 3) {
        const b = screen(s, i);
        const d2 = distToSegment2(x, y, a[0], a[1], b[0], b[1]);
        if (d2 <= best) [best, at] = [d2, i];
        a = b;
      }
      if (at >= 0) near.push({ d2: best, s, point: new Vector3(s.xyz[at]!, s.xyz[at + 1]! + LINE_LIFT_M, s.xyz[at + 2]!) });
    }
    near.sort((p, q) => p.d2 - q.d2);
    const hit = near.slice(0, 8).find((c) => trails.hiddenBy(c.point, cam, terrain) === null);
    if (!hit) return null;
    return `Trasee parcurse: ${FRIEND_TYPES.filter((t) => this.types.has(t.key) && hit.s.n[t.key]).map((t) => `${t.label.toLowerCase()} ${hit.s.n[t.key]}`).join(' · ')}`;
  }

  /** The row, the type switches and the legend, before the season heading of the layer menu. */
  menu(before: Element, changed: () => void): void {
    const checkbox = (text: string, checked: boolean, onChange: (on: boolean) => void): HTMLLabelElement => {
      const label = document.createElement('label');
      const box = document.createElement('input');
      box.type = 'checkbox';
      box.checked = checked;
      box.addEventListener('change', () => {
        onChange(box.checked);
        changed();
      });
      label.append(box, text);
      return label;
    };
    const sub = document.createElement('div');
    sub.id = 'friends-box';
    const row = checkbox('Trasee parcurse', true, (on) => {
      this.setOn(on);
      sub.hidden = !on;
    });
    row.dataset.key = 'friends';
    for (const t of FRIEND_TYPES) {
      if (!this.segments.some((s) => s.n[t.key])) continue;
      const label = checkbox(t.label, true, (on) => this.setType(t.key, on));
      label.dataset.type = t.key;
      sub.append(label);
    }
    const legend = document.createElement('ul');
    legend.id = 'friends-legend';
    legend.setAttribute('aria-label', 'Număr de activități');
    for (const c of CLASSES) {
      const li = document.createElement('li');
      const bar = document.createElement('span');
      bar.style.cssText = `height:${c.width}px;background:${c.colour}`;
      li.append(bar, c.label);
      legend.append(li);
    }
    const caption = document.createElement('p');
    caption.textContent = 'Activități pe segment:';
    sub.append(caption, legend);
    before.before(row, sub);
  }
}
