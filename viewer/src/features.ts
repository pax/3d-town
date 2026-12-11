// Pure helpers for the `_FEATURE_ID` vertex attribute. No Three.js import, so tests stay light.

export interface AttrLike {
  getX(i: number): number;
  readonly count: number;
}

/** Vertex index of corner `corner` (0..2) of face `faceIndex`. */
export function vertexOfFace(index: AttrLike | null, faceIndex: number, corner = 0): number {
  return index ? index.getX(faceIndex * 3 + corner) : faceIndex * 3 + corner;
}

/** The building id (`fid`) of a face, or null when the attribute holds no valid id. */
export function featureIdAtFace(feature: AttrLike, index: AttrLike | null, faceIndex: number): number | null {
  const v = vertexOfFace(index, faceIndex);
  if (v < 0 || v >= feature.count) return null;
  const id = Math.round(feature.getX(v));
  return Number.isFinite(id) ? id : null;
}

/** Group the faces of a mesh by building id. */
export function groupFacesByFeature(feature: AttrLike, index: AttrLike | null): Map<number, number[]> {
  const faces = index ? Math.floor(index.count / 3) : Math.floor(feature.count / 3);
  const out = new Map<number, number[]>();
  for (let f = 0; f < faces; f++) {
    const id = featureIdAtFace(feature, index, f);
    if (id === null) continue;
    let list = out.get(id);
    if (!list) out.set(id, (list = []));
    list.push(f);
  }
  return out;
}

export interface OsmEntry {
  osm?: string | null;
  kind: string;
}

const KIND_RANK: Record<string, number> = { landmark: 0, building: 1, context: 2 };

/** OSM reference to `fid`. One OSM way can appear twice (a building cut by the square edge): the detailed one wins, then the lowest `fid`. */
export function buildOsmIndex(buildings: Map<number, OsmEntry>): Map<string, number> {
  const out = new Map<string, number>();
  for (const [fid, b] of buildings) {
    if (!b.osm) continue;
    const have = out.get(b.osm);
    if (have === undefined) {
      out.set(b.osm, fid);
      continue;
    }
    const rank = (id: number): number => KIND_RANK[buildings.get(id)?.kind ?? ''] ?? 3;
    if (rank(fid) < rank(have) || (rank(fid) === rank(have) && fid < have)) out.set(b.osm, fid);
  }
  return out;
}

/** The `fid` for a link: the OSM reference first, then the plain number. Null when the release has no such building. */
export function resolveSelection(
  index: Map<string, number>,
  buildings: Map<number, unknown>,
  link: { selectedOsm?: string | null; selected?: number | null },
): number | null {
  if (link.selectedOsm) return index.get(link.selectedOsm) ?? null;
  if (link.selected !== undefined && link.selected !== null) return buildings.has(link.selected) ? link.selected : null;
  return null;
}

/**
 * The OSM reference that a link writes for building `fid`, or null. Null when the building has no OSM object (EUBUCCO only,
 * `osm: null` in `buildings.json`) or when the reference leads to another `fid` (one way, two pieces): the link then carries the `fid`.
 */
export function linkReference(index: Map<string, number>, buildings: Map<number, OsmEntry>, fid: number | null): string | null {
  if (fid === null) return null;
  const osm = buildings.get(fid)?.osm;
  return osm && index.get(osm) === fid ? osm : null;
}
