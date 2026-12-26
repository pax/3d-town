// The friends layer without Three.js and without the DOM (brief 108, scene contract v2.44): decrypt, check, count.

export const FRIEND_TYPES = [
  { key: 'run', label: 'Alergare' },
  { key: 'ride', label: 'Bicicletă' },
  { key: 'hike', label: 'Drumeție' },
  { key: 'ski', label: 'Schi' },
  { key: 'other', label: 'Altele' },
] as const;
export type FriendType = (typeof FRIEND_TYPES)[number]['key'];

export interface FriendSegment {
  /** Activities by type. */
  n: Partial<Record<FriendType, number>>;
  /** Scene coordinates [x, y, z, ...]. */
  xyz: number[];
}

/** Width and colour by the count, in steps of a log scale. */
export const CLASSES = [
  { min: 1, label: '1–2', colour: '#5b1a8c', width: 2 },
  { min: 3, label: '3–5', colour: '#a0208f', width: 2.75 },
  { min: 6, label: '6–12', colour: '#e0336b', width: 3.5 },
  { min: 13, label: '13–30', colour: '#f9732a', width: 4.5 },
  { min: 31, label: 'peste 30', colour: '#ffc21a', width: 6 },
];

/** The sum over the types that are on. */
export const countOf = (n: FriendSegment['n'], on: ReadonlySet<FriendType>): number => FRIEND_TYPES.reduce((s, t) => s + (on.has(t.key) ? (n[t.key] ?? 0) : 0), 0);

/** Index in `CLASSES`, or -1 for a count of 0 (the segment is hidden). */
export const classOf = (count: number): number => CLASSES.reduce((c, k, i) => (count >= k.min ? i : c), -1);

/** Decrypt and read one `friends/<id>.bin`. It throws for a wrong key, another scene or a broken file. */
export async function unpack(bytes: Uint8Array<ArrayBuffer>, key: string, scene: string): Promise<FriendSegment[]> {
  if (bytes.length < 33 || String.fromCharCode(...bytes.subarray(0, 4)) !== 'F3DT' || bytes[4] !== 1) throw new Error('not a friends file');
  const raw = Uint8Array.from(atob(key.replace(/-/g, '+').replace(/_/g, '/')), (c) => c.charCodeAt(0));
  if (raw.length !== 32) throw new Error('not a key');
  const k = await crypto.subtle.importKey('raw', raw, 'AES-GCM', false, ['decrypt']);
  const zipped = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: bytes.subarray(5, 17), additionalData: new TextEncoder().encode(scene) }, k, bytes.subarray(17));
  const data = (await new Response(new Blob([zipped]).stream().pipeThrough(new DecompressionStream('gzip'))).json()) as { schema?: number; segments?: FriendSegment[] };
  if (data.schema !== 1 || !Array.isArray(data.segments)) throw new Error('unknown schema');
  return data.segments;
}

/**
 * The parts of the segments outside the box [x0, z0, x1, z1] (brief 152): the lines of a joined scene stop at the box of the open
 * scene, which draws its own lines there. A cut end lies on the edge; its height comes from the step that it cuts.
 */
export function outside(segments: readonly FriendSegment[], [x0, z0, x1, z1]: readonly [number, number, number, number]): FriendSegment[] {
  const out: FriendSegment[] = [];
  for (const { n, xyz } of segments) {
    let cur: number[] = [];
    const end = (): void => {
      if (cur.length >= 6) out.push({ n, xyz: cur });
      cur = [];
    };
    for (let i = 0; i + 5 < xyz.length; i += 3) {
      const a = xyz.slice(i, i + 3);
      const d = [xyz[i + 3]! - a[0]!, xyz[i + 4]! - a[1]!, xyz[i + 5]! - a[2]!];
      const at = (t: number): number[] => a.map((v, k) => v + d[k]! * t);
      // the share [t0, t1] of the step that lies inside the box (Liang-Barsky)
      let t0 = 0;
      let t1 = 1;
      for (const [p, q] of [[-d[0]!, a[0]! - x0], [d[0]!, x1 - a[0]!], [-d[2]!, a[2]! - z0], [d[2]!, z1 - a[2]!]] as const) {
        if (p === 0) {
          if (q < 0) [t0, t1] = [1, 0];
        } else if (p < 0) t0 = Math.max(t0, q / p);
        else t1 = Math.min(t1, q / p);
      }
      const inside = t0 < t1;
      if (!inside || t0 > 0) {
        if (!cur.length) cur.push(...a);
        cur.push(...at(inside ? t0 : 1));
      }
      if (inside) {
        end();
        if (t1 < 1) cur.push(...at(t1), ...at(1));
      }
    }
    end();
  }
  return out;
}
