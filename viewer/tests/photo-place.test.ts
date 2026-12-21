import { describe, expect, it } from 'vitest';
import { CSV_HEAD, createProjector, exportBearing, fromCsv, listPhotos, nextPhoto, parseCsv, sceneBearing, toCsv, type Store } from '../src/photo-place';
import type { PhotosFile, PhotoRec } from '../src/photos';

// Brasov origin of the manifest; the grid is pyproj (EPSG:3844 to EPSG:4326, always_xy) of scene (x, z) = (east, -north) offsets, 5 x 5 over the 2.5 km box.
const ORIGIN = { lon: 25.589, lat: 45.642, east: 546028.31, north: 460419.38 };
const GRID: [number, number, number, number][] = [
  [-1250, -1250, 45.653330695, 25.573078166], [-1250, -625, 45.647706244, 25.573020646], [-1250, 0, 45.64208179, 25.572963141], [-1250, 625, 45.636457331, 25.57290565], [-1250, 1250, 45.630832869, 25.572848174],
  [-625, -1250, 45.653290069, 25.581098194], [-625, -625, 45.647665624, 25.58103987], [-625, 0, 45.642041176, 25.58098156], [-625, 625, 45.636416723, 25.580923264], [-625, 1250, 45.630792267, 25.580864983],
  [0, -1250, 45.653248879, 25.589118208], [0, -625, 45.64762444, 25.589059079], [0, 0, 45.641999998, 25.588999964], [0, 625, 45.636375551, 25.588940864], [0, 1250, 45.630751101, 25.588881778],
  [625, -1250, 45.653207124, 25.597138207], [625, -625, 45.647582691, 25.597078273], [625, 0, 45.641958255, 25.597018353], [625, 625, 45.636333814, 25.596958449], [625, 1250, 45.63070937, 25.596898559],
  [1250, -1250, 45.653164804, 25.605158192], [1250, -625, 45.647540378, 25.605097452], [1250, 0, 45.641915948, 25.605036728], [1250, 625, 45.636291513, 25.604976019], [1250, 1250, 45.630667075, 25.604915324],
];
const P = createProjector(ORIGIN);
/** Metres between two WGS84 points (flat, at 45.64 N). */
const metres = (la1: number, ln1: number, la2: number, ln2: number): number => Math.hypot((la1 - la2) * 111_200, (ln1 - ln2) * 111_320 * Math.cos((45.64 * Math.PI) / 180));

describe('conversion scene <-> WGS84', () => {
  it('stays within 1 m of pyproj over the 2.5 km box, in both directions', () => {
    let worst = 0;
    let worstBack = 0;
    for (const [x, z, lat, lng] of GRID) {
      const ll = P.toLatLng(x, z);
      worst = Math.max(worst, metres(ll.lat, ll.lng, lat, lng));
      const [bx, bz] = P.toScene(lat, lng);
      worstBack = Math.max(worstBack, Math.hypot(bx - x, bz - z));
    }
    console.log(`conversion error over the box: ${worst.toFixed(3)} m (scene to WGS84), ${worstBack.toFixed(3)} m (WGS84 to scene)`);
    expect(worst).toBeLessThan(1);
    expect(worstBack).toBeLessThan(1);
  });
  it('round trips', () => {
    const ll = P.toLatLng(321.5, -87.25);
    const [x, z] = P.toScene(ll.lat, ll.lng);
    expect(x).toBeCloseTo(321.5, 6);
    expect(z).toBeCloseTo(-87.25, 6);
  });
  it('includes the grid convergence in the bearing: grid north is 0.43 degrees east of true north at Brasov', () => {
    // pyproj geodesic azimuths of the same lines: east 90.413, north 0.431, north-east 45.422
    const bearing = (x: number, z: number, x2: number, z2: number): number => P.trueBearing(P.toLatLng(x, z), P.toLatLng(x2, z2));
    expect(bearing(-1000, -1000, -920, -1000)).toBeCloseTo(90.413, 1);
    expect(bearing(1000, 1000, 1000, 920)).toBeCloseTo(0.431, 1);
    expect(bearing(0, 0, 56.57, -56.57)).toBeCloseTo(45.422, 1);
  });
  it('sceneBearing: 0 north, clockwise, z points south', () => {
    expect(sceneBearing([0, 0], [0, -10])).toBeCloseTo(0);
    expect(sceneBearing([0, 0], [10, 0])).toBeCloseTo(90);
    expect(sceneBearing([0, 0], [0, 10])).toBeCloseTo(180);
    expect(sceneBearing([0, 0], [-10, 0])).toBeCloseTo(270);
  });
});

describe('CSV', () => {
  const store: Store = {
    "1_SBT_0007_anii'70": { cam: { lat: 45.6421, lng: 25.5891 }, sub: { lat: 45.6425, lng: 25.5895, osm: 'way/24278716' } },
    '2_ONLY_CAM': { cam: { lat: 45.64, lng: 25.59 }, dir: 123.4 },
    '3_ONLY_SUB': { sub: { lat: 45.641, lng: 25.588 }, gone: true },
    '4_EMPTY': {},
  };
  it('writes the contract headers, a BOM, `;`, a decimal point, and only photos with a value', () => {
    const t = toCsv(store, P);
    expect(t.startsWith('\uFEFF' + CSV_HEAD.join(';') + '\r\n')).toBe(true);
    const rows = t.slice(1).trim().split('\r\n');
    expect(rows).toHaveLength(4);
    expect(CSV_HEAD.slice(0, 4)).toEqual(['Cod inventariere', 'Lat (punct fotografiere)', 'Lng (punct fotografiere)', 'Direcție (grade)']);
    expect(rows[2]).toBe("2_ONLY_CAM;45.64;25.59;123.4;;;");
    expect(rows[3]).toBe('3_ONLY_SUB;;;;45.641;25.588;');
    expect(rows[1]!.endsWith(';way/24278716')).toBe(true);
    expect(t).not.toMatch(/\d,\d/);
  });
  it('derives the bearing of a photo that has both points, and leaves it out without a camera point', () => {
    const b = exportBearing(store["1_SBT_0007_anii'70"]!, P)!;
    expect(b).toBeGreaterThan(30);
    expect(b).toBeLessThan(40);
    expect(exportBearing(store['3_ONLY_SUB']!, P)).toBeNull();
  });
  it('loads again what it wrote', () => {
    const known = new Set(Object.keys(store));
    const r = fromCsv(toCsv(store, P), known);
    expect(r.unknown).toEqual([]);
    expect(Object.keys(r.store).sort()).toEqual(["1_SBT_0007_anii'70", '2_ONLY_CAM', '3_ONLY_SUB']);
    expect(r.store['1_SBT_0007_anii\'70']!.sub).toEqual({ lat: 45.6425, lng: 25.5895, osm: 'way/24278716' });
    expect(r.store['2_ONLY_CAM']).toEqual({ cam: { lat: 45.64, lng: 25.59 }, dir: 123.4 });
    expect(r.store['3_ONLY_SUB']).toEqual({ sub: { lat: 45.641, lng: 25.588 }, gone: true });
  });
  it('reads a comma file, a decimal comma in quotes, quoted cells and unknown codes', () => {
    const text = `${CSV_HEAD.join(',')}\n"a;b",45.5,25.5,,,,\nA,"45,6","25,6",90,,,\nZZ,45,25,,,,\nB,x,25,,,,\n`;
    const r = fromCsv(text, new Set(['a;b', 'A', 'B']));
    expect(r.store['a;b']!.cam).toEqual({ lat: 45.5, lng: 25.5 });
    expect(r.store['A']).toEqual({ cam: { lat: 45.6, lng: 25.6 }, dir: 90 });
    expect(r.unknown).toEqual(['ZZ']);
    expect(r.bad).toBe(1);
  });
  it('parseCsv keeps a doubled quote and a line break inside a quoted cell', () => {
    expect(parseCsv('a;b\r\n"x ""y"";z";"l1\nl2"\r\n')).toEqual([['a', 'b'], ['x "y";z', 'l1\nl2']]);
  });
});

describe('the list', () => {
  const ph = (id: string, extra: Partial<PhotoRec> = {}): PhotoRec => ({ id, title: `title ${id}`, places: [], ...extra });
  const file = { photos: [
    ph('a', { camera: { xz: [0, 0], y: 0, position: 'demo' }, subject: { xz: [0, 0], y: 0, position: 'demo' } }),   // invented: counts as missing
    ph('b', { camera: { xz: [0, 0], y: 0, position: 'catalogue' } }),
    ph('c', { subject: { xz: [0, 0], y: 0, position: 'local', place: 'E-X' } }),                                       // from a linked place: not a subject of its own
    ph('d'),
  ] } as unknown as PhotosFile;
  it('counts a demo position as missing', () => {
    expect(listPhotos(file, {}, 'nocam', '').map((p) => p.id)).toEqual(['a', 'c', 'd']);
    expect(listPhotos(file, {}, 'nosub', '').map((p) => p.id)).toEqual(['a', 'b', 'c', 'd']);
  });
  it('a value set in the tool removes the photo from the filter; the text filter matches code and title', () => {
    expect(listPhotos(file, { a: { cam: { lat: 1, lng: 1 } } }, 'nocam', '').map((p) => p.id)).toEqual(['c', 'd']);
    expect(listPhotos(file, {}, 'all', 'TITLE D').map((p) => p.id)).toEqual(['d']);
    const c = { c: { cam: { lat: 1, lng: 1 } } };
    expect(nextPhoto(file, c, 'nocam', '', 'c')?.id).toBe('d');      // `c` was just placed and left the list; the skipped `a` does not come back yet
    expect(nextPhoto(file, c, 'nocam', '', 'd')?.id).toBe('a');      // the end: from the start
  });
});
