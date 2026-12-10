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
