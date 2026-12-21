import { describe, expect, it } from 'vitest';
import { DEFAULT_FOV, buildMarkers, coneArc, coneDir, dateText, isDemo, photosOfBuilding, placeNotes, sortPhotos, type PhotoRec, type PhotosFile, type PlaceRec } from '../src/photos';
import { decodeHash, encodeHash, encodePhotoId } from '../src/hash';
import type { ViewState } from '../src/types';

const ph = (id: string, from: number | null, extra: Partial<PhotoRec> = {}): PhotoRec => ({
  id, title: id, places: [], ...(from === null ? {} : { date: { text: String(from), from, to: from, precision: 'year' } }), ...extra,
});

describe('sortPhotos', () => {
  it('puts the oldest first and the undated last, then by id', () => {
    const list = [ph('c', null), ph('b', 1930), ph('a', 1890), ph('d', null), ph('e', 1930)];
    expect(sortPhotos(list).map((p) => p.id)).toEqual(['a', 'b', 'e', 'c', 'd']);
  });
  it('does not change its input', () => {
    const list = [ph('b', 1930), ph('a', 1890)];
    sortPhotos(list);
    expect(list.map((p) => p.id)).toEqual(['b', 'a']);
  });
  it('says "fără dată" for a photo with no year', () => {
    expect(dateText(ph('x', null))).toBe('fără dată');
    expect(dateText({ date: { text: 'cca. 1900', from: 1895, to: 1905, precision: 'circa' } })).toBe('cca. 1900');
    expect(dateText({ date: { text: 'necunoscut', from: null, to: null, precision: 'none' } })).toBe('fără dată');
  });
});

describe('cone direction', () => {
  const near = (a: number[], b: number[]): void => a.forEach((v, i) => expect(v).toBeCloseTo(b[i]!, 9));
  it('is (sin b, -cos b): 0 north (-z), 90 east (+x), 180 south (+z)', () => {
    near(coneDir(0), [0, -1]);
    near(coneDir(90), [1, 0]);
    near(coneDir(180), [0, 1]);
    near(coneDir(270), [-1, 0]);
  });
  it('has an arc that is centred on the bearing and spans the field of view', () => {
    const arc = coneArc([10, 20], 90, DEFAULT_FOV, 40, 8);
    expect(arc).toHaveLength(9);
    const mid = arc[4]!;
    near(mid, [50, 20]);
    for (const [x, z] of arc) expect(Math.hypot(x - 10, z - 20)).toBeCloseTo(40, 9);
    const ang = (p: [number, number]): number => (Math.atan2(p[0] - 10, -(p[1] - 20)) * 180) / Math.PI;
    expect(ang(arc[8]!) - ang(arc[0]!)).toBeCloseTo(DEFAULT_FOV, 6);
  });
});

describe('link f=', () => {
  const base: ViewState = { town: 'brasov', bearing: 0, tilt: 50, zoom: 1, cx: 0, cz: 0, selected: null, overlay: 'none' };
  it.each(["1_SLM_0022_anii'70", 'P 01/a&b=c', '1_PGE_0001_an1918', 'ș ț ă', '100%+x'])('round-trips %s', (id) => {
    const h = encodeHash({ ...base, photo: id });
    expect(decodeHash(h).photo).toBe(id);
    expect(h).not.toContain("'");
  });
  it('encodes the apostrophe and keeps l=photos next to it', () => {
    expect(encodePhotoId("a'b")).toBe('a%27b');
    const h = encodeHash({ ...base, layers: ['photos'], photo: 'x' });
    expect(decodeHash(h).layers).toEqual(['photos']);
    expect(decodeHash(h).photo).toBe('x');
  });
  it('has no f= without a photo and ignores an empty value', () => {
    expect(encodeHash(base)).not.toContain('f=');
    expect(decodeHash('t=brasov&f=').photo).toBeUndefined();
  });
});

const place = (id: string, extra: Partial<PlaceRec>): PlaceRec => ({ id, type: 'entity', title: id, photos: [], ...extra });
const file = (places: PlaceRec[], photos: PhotoRec[]): PhotosFile => ({
  schema: 1, title: 't', credit: 'c', licence: 'l', counts: { photos: photos.length, camera: 0, subject: 0, both: 0, street: 0, unplaced: 0 }, places, photos,
});

describe('markers', () => {
  it('shares one marker between the photos of one building and counts each photo once', () => {
    const f = file(
      [place('E-A', { fid: 5, xz: [1, 2], y: 3, photos: ['p1', 'p2'] })],
      [
        ph('p1', 1900, { places: ['E-A'], subject: { xz: [1, 2], y: 3, fid: 5, place: 'E-A', position: 'catalogue' } }),
        ph('p2', 1910, { places: ['E-A'] }),
        ph('p3', 1920, { subject: { xz: [1, 2], y: 3, fid: 5, position: 'local' } }),
      ],
    );
    const m = buildMarkers(f);
    expect(m).toHaveLength(1);
    expect(m[0]!.photos.sort()).toEqual(['p1', 'p2', 'p3']);
  });
  it('puts a photo whose subject has no place at its own marker', () => {
    const f = file([], [ph('p1', 1900, { subject: { xz: [1, 2], y: 3, position: 'local' } })]);
    expect(buildMarkers(f).map((m) => m.key)).toEqual(['x1.0,2.0']);
  });
  it('marks lost, approximate and demo markers', () => {
    const f = file(
      [place('E-L', { lost: true, gone: 1938, xz: [0, 0], y: 0, position: 'demo', approx: true, photos: ['p1'] }), place('S-X', { type: 'street', xz: [9, 9], y: 0, approx: true, photos: ['p2'] })],
      [ph('p1', 1900, { places: ['E-L'] }), ph('p2', 1900, { places: ['S-X'] })],
    );
    const [lost, street] = [buildMarkers(f).find((x) => x.key === 'pE-L')!, buildMarkers(f).find((x) => x.key === 'pS-X')!];
    expect(lost).toMatchObject({ lost: true, demo: true, gone: 1938 });
    expect(street).toMatchObject({ lost: false, demo: false, approx: true });
  });
  it('makes no marker for a place without a position', () => {
    expect(buildMarkers(file([place('E-N', { photos: ['p1'] })], [ph('p1', 1900, { places: ['E-N'] })]))).toEqual([]);
  });
});

describe('building card', () => {
  const f = file(
    [place('E-A', { fid: 5, xz: [1, 2], y: 3, position: 'local', photos: ['p1', 'p4'] }), place('E-D', { fid: 6, xz: [5, 5], y: 3, position: 'demo', photos: ['p3'] })],
    [
      ph('p2', null, { subject: { xz: [1, 2], y: 3, fid: 5, position: 'catalogue' } }),
      ph('p1', 1930, { places: ['E-A'], subject: { xz: [1, 2], y: 3, fid: 5, place: 'E-A', position: 'local' } }),
      ph('p3', 1900, { places: ['E-D'], subject: { xz: [5, 5], y: 3, fid: 6, place: 'E-D', position: 'demo' } }),
      ph('p4', 1890, { places: ['E-A'] }),
      ph('p5', 1890, { subject: { xz: [5, 5], y: 3, fid: 6, position: 'demo' } }),
    ],
  );
  it('lists the photos of a building oldest first, the undated last', () => {
    expect(photosOfBuilding(f, [5]).real.map((p) => p.id)).toEqual(['p4', 'p1', 'p2']);
  });
  it('lists the photos with an invented subject or place apart', () => {
    const r = photosOfBuilding(f, [6]);
    expect(r.real).toEqual([]);
    expect(r.demo.map((p) => p.id)).toEqual(['p5', 'p3']);
  });
  it('lists nothing for another building', () => {
    expect(photosOfBuilding(f, [99])).toEqual({ real: [], demo: [] });
  });
});

describe('texts', () => {
  it('says "dispărut" with the year when known', () => {
    expect(placeNotes({ lost: true, gone: 1938 })).toEqual(['dispărut (1938)']);
    expect(placeNotes({ lost: true })).toEqual(['dispărut']);
    expect(placeNotes({ approx: true })).toEqual(['poziție aproximativă']);
    expect(placeNotes({ position: 'demo', approx: true })).toEqual(['poziție demonstrativă (inventată)']);
    expect(placeNotes({})).toEqual([]);
  });
  it('knows an invented value', () => {
    expect(isDemo(ph('a', 1900))).toBe(false);
    expect(isDemo(ph('a', 1900, { camera: { xz: [0, 0], y: 0, bearing: 1, bearing_from: 'demo', position: 'catalogue' } }))).toBe(true);
    expect(isDemo(ph('a', 1900, { subject: { xz: [0, 0], y: 0, position: 'demo' } }))).toBe(true);
  });
});
