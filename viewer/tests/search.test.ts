import { describe, expect, it } from 'vitest';
import { suggestions, whereOnMap, buildIndex, fold, layerEntries, makeEntry, matches, search, words, barVariant } from '../src/search';
import type { Building, Group } from '../src/types';
import type { LayerDef } from '../src/layers';
import type { InfoMap } from '../src/info';

const T = { fid: 1, group: null };
const b = (o: Partial<Building> = {}): Building => ({ kind: 'building', height_m: 5, height_method: 'default', ...o });

describe('fold', () => {
  it('drops case and Romanian diacritics, comma and cedilla forms', () => {
    expect(fold('Piața Sfatului')).toBe('piata sfatului');
    expect(fold('Piaţa ŞTEFAN ĂÂÎ')).toBe('piata stefan aai');
    expect(words('Str. Republicii, 12/A')).toEqual(['str', 'republicii', '12', 'a']);
  });
});

describe('matches', () => {
  const e = words('Strada Republicii 12');
  it('takes prefixes of words, in any order', () => {
    expect(matches(words('repub'), e)).toBe(true);
    expect(matches(words('12 strada'), e)).toBe(true);
    expect(matches(words('piata'), e)).toBe(false);
  });
  it('needs the exact house number', () => {
    expect(matches(words('republicii 12'), e)).toBe(true);
    expect(matches(words('republicii 12'), words('Strada Republicii 120'))).toBe(false);
    expect(matches(words('republicii 1'), e)).toBe(false);
  });
});

describe('search ranking', () => {
  const entries = [
    makeEntry('Casa Sfatului', 'Nume', 'name', T),
    makeEntry('Strada Sfatului 3', 'Adresă', 'addr', T),
    makeEntry('Sfatul Café', 'Cafenea', 'poi', T),
    makeEntry('Sfatul vechi', 'Strat', 'layer', T),
    makeEntry('Sfatului', 'Nume', 'name', { fid: 2, group: null }),
  ];
  it('puts the exact name first, then name, address, POI, layer', () => {
    expect(search(entries, 'sfatului').map((e) => e.text)).toEqual(['Sfatului', 'Casa Sfatului', 'Strada Sfatului 3']);
    expect(search(entries, 'sfatul').map((e) => e.kind)).toEqual(['name', 'name', 'addr', 'poi', 'layer']);
  });
  it('gives at most 8 results and none for an empty query', () => {
    const many = Array.from({ length: 20 }, (_, i) => makeEntry(`Strada ${i}`, '', 'addr', T));
    expect(search(many, 'strada')).toHaveLength(8);
    expect(search(many, '  ')).toEqual([]);
  });
});

describe('index', () => {
  const buildings = new Map<number, Building>([
    [1, b({ name: 'Biserica Neagră' })],
    [2, b({ parent: 'way/9' })],
    [3, b({ parent: 'way/9' })],
    [4, b()],
  ]);
  const groups = new Map<string, Group>([['way/9', { name: 'Casa Mureșenilor', kind: 'building', height_m: 9, top: 3, main: 2, fids: [2, 3] }]]);
  const info: InfoMap = new Map([
    [2, { addr: [{ street: 'Strada Mureșenilor', housenumber: '5', from: 'building' }] }],
    [3, { addr: [{ street: 'Strada Mureșenilor', housenumber: '5', from: 'building' }], pois: [{ osm: 'node/1', name: 'Cafeneaua Veche' }] }],
  ]);
  it('indexes names without info, and addresses and POIs after it', () => {
    expect(buildIndex(buildings, groups, null).map((e) => e.text).sort()).toEqual(['Biserica Neagră', 'Casa Mureșenilor']);
    const full = buildIndex(buildings, groups, info);
    expect(full.filter((e) => e.kind === 'addr')).toHaveLength(1); // the two pieces give one address
    const hit = search(full, 'muresenilor 5')[0]!;
    expect(hit.target).toEqual({ fid: 2, group: 'way/9' });
    expect(search(full, 'cafeneaua')[0]!.kind).toBe('poi');
    expect(search(full, 'biserica neagra')[0]!.text).toBe('Biserica Neagră');
  });
  it('tells equal names apart by address, street or place on the map, and reaches every exact match', () => {
    const many = new Map<number, Building>(Array.from({ length: 12 }, (_, i) => [i + 1, b({ name: 'Bloc C1', centroid: [100 * (i + 1), 0] })]));
    const some: InfoMap = new Map([[1, { addr: [{ street: 'Strada Portului', housenumber: '3', from: 'building' }] }], [2, { near_street: 'Strada Gării' }], [3, { near_street: 'Strada Gării' }]]);
    const hits = search(buildIndex(many, new Map(), some), 'bloc c1');
    expect(hits).toHaveLength(12);
    expect(new Set(hits.map((h) => h.sub)).size).toBe(12);
    const subs = hits.map((h) => h.sub);
    expect(subs).toContain('Strada Portului 3');
    expect(subs).toContain('lângă Strada Gării · 200 m E de centrul hărții');
    expect(subs).toContain('1,2 km E de centrul hărții');
    expect(whereOnMap([0, -500])).toBe('500 m N de centrul hărții');
    expect(whereOnMap([-400, 400])).toBe('570 m SV de centrul hărții');
  });
  it('puts a building with the exact name before a shop with the same name', () => {
    const e = [makeEntry('Rompetrol', 'Aleea', 'poi', { fid: 7, group: null }), makeEntry('Rompetrol', 'Nume', 'name', { fid: 8, group: null })];
    expect(search(e, 'rompetrol').map((h) => h.kind)).toEqual(['name', 'poi']);
  });
  it('offers the landmarks, then the viewpoints that are no landmark, in the empty field', () => {
    const marks = new Map<number, Building>([[1, b({ name: 'Turnul Mic', kind: 'landmark', height_m: 12 })], [2, b({ name: 'Castelul', kind: 'landmark', height_m: 40 })], [3, b({ name: 'Casa' })]]);
    const e = suggestions(marks, new Map(), [{ name: 'castelul' }, { name: 'Gara' }]);
    expect(e.map((x) => `${x.text} ${x.sub}`)).toEqual(['Castelul Reper', 'Turnul Mic Reper', 'Gara Vedere']);
    expect(e[2]!.target).toEqual({ view: 1 });
  });
  it('indexes only the layers that are on; a feature without a building opens its pin', () => {
    const def = { id: 'l', title: 'Muzee', features: [
      { id: 'a', title: 'Muzeul Țării Bârsei', fid: 1 }, { id: 'c', title: 'Muzeul liber' },
    ] } as unknown as LayerDef;
    expect(layerEntries([def], [], buildings, groups)).toEqual([]);
    const e = layerEntries([def], ['l'], buildings, groups);
    expect(e[0]!.target).toEqual({ fid: 1, group: null });
    expect('pin' in e[1]!.target).toBe(true);
  });
  it('a within feature selects the building and names its row', () => {
    const buildings = new Map<number, Building>([[1, b({ name: 'Biserica Neagră' })]]);
    const def = { id: 'l', title: 'Monumente', features: [{ id: 'w', title: 'Casa Parohială', fid: 1, join: 'within' }] } as unknown as LayerDef;
    const e = layerEntries([def], ['l'], buildings, new Map());
    expect(e[0]!.target).toEqual({ fid: 1, group: null, row: 'w' });
    expect(buildings.get(1)!.name).toBe('Biserica Neagră');
  });
});

it('puts the typed house number before a block with the same number', () => {
  const T = { fid: 1, group: null };
  const e = [makeEntry('Piața Dacia Bl.2, Buzău', 'Adresă', 'addr', T), makeEntry('Piața Dacia 2, 120040 Buzău', 'Adresă', 'addr', T)];
  expect(search(e, 'piata dacia 2').map((x) => x.text)[0]).toBe('Piața Dacia 2, 120040 Buzău');
});

describe('the search bar switch (brief 153)', () => {
  it('is off without the switch, and `?bara=` goes over the value of the session', () => {
    expect(barVariant(null, null)).toBe(0);
    expect(barVariant('1', null)).toBe(1);
    expect(barVariant(null, '2')).toBe(2);
    expect(barVariant('0', '2')).toBe(0);
  });
});
