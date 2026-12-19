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
  src?: string; // `eub/<EUBUCCO id>`: link key of a record without an OSM reference (contract v2.22)
  kind: string;
  parent?: string;
}

/** What a link or a click selects: one piece (`group` null), or a whole group of pieces. `fid` is a piece of it: the tallest one for a group link. */
export interface Selection {
  fid: number;
  group: string | null;
}

/** A click on piece `fid`. A piece of a group selects the whole group, unless the current selection is already that group or one of its pieces:
 *  then it selects the single piece. A group of one piece is a plain building. */
export function pickSelection(
  buildings: Map<number, OsmEntry>,
  groups: Map<string, { fids: number[] }>,
  current: Selection | null,
  fid: number,
): Selection {
  const parent = buildings.get(fid)?.parent;
  const g = parent ? groups.get(parent) : undefined;
  if (!parent || !g || g.fids.length < 2) return { fid, group: null };
  const here = current && (current.group === parent || buildings.get(current.fid)?.parent === parent);
  return here ? { fid, group: null } : { fid, group: parent };
}

/** A link: the group first (`s=` names the OSM id of an outline with parts), then one building by OSM reference, then the plain `fid`. */
export function resolveLink(
  index: Map<string, number>,
  buildings: Map<number, unknown>,
  groups: Map<string, { top: number; fids: number[] }>,
  link: { selectedOsm?: string | null; selected?: number | null },
): Selection | null {
  const g = link.selectedOsm ? groups.get(link.selectedOsm) : undefined;
  if (g && link.selectedOsm) return g.fids.length > 1 ? { fid: g.top, group: link.selectedOsm } : { fid: g.top, group: null };
  const fid = resolveSelection(index, buildings, link);
  return fid === null ? null : { fid, group: null };
}

const KIND_RANK: Record<string, number> = { landmark: 0, building: 1, context: 2 };

/** Link key to `fid`: the OSM reference, or `src` (`eub/<id>`) for a record without one. One OSM way can appear twice (a building cut by the square edge): the detailed one wins, then the lowest `fid`. */
export function buildOsmIndex(buildings: Map<number, OsmEntry>): Map<string, number> {
  const out = new Map<string, number>();
  for (const [fid, b] of buildings) {
    const key = b.osm || b.src;
    if (!key) continue;
    const have = out.get(key);
    if (have === undefined) {
      out.set(key, fid);
      continue;
    }
    const rank = (id: number): number => KIND_RANK[buildings.get(id)?.kind ?? ''] ?? 3;
    if (rank(fid) < rank(have) || (rank(fid) === rank(have) && fid < have)) out.set(key, fid);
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
 * The reference that a link writes for building `fid`, or null: the OSM reference, else `src` (`eub/<id>`, contract v2.22).
 * Null when the record has neither (a release before v2.22) or when the key leads to another `fid` (one way, two pieces): the link then carries the `fid`.
 */
export function linkReference(
  index: Map<string, number>,
  buildings: Map<number, OsmEntry>,
  fid: number | null,
  groups?: Map<string, unknown>,
): string | null {
  if (fid === null) return null;
  const e = buildings.get(fid);
  const osm = e?.osm || e?.src;
  // an id that names a group is the link of the whole group: a single piece with that id (the remainder of the outline) links by `fid`
  return osm && index.get(osm) === fid && !groups?.has(osm) ? osm : null;
}
