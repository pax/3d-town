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
