import heightsPy from '../../pipeline/pipeline/heights.py?raw';
import { describe, expect, it } from 'vitest';
import { METHODS, ROOFS, creditItems, groupCard, partsLabel, isEstimate, methodInfo, datasetLabel, releaseNotice, roofLabel, shortName, sourceRows } from '../src/labels';
import type { Building } from '../src/types';

describe('roofLabel', () => {
  it('maps every contract value to a Romanian label', () => {
    for (const k of ['skeleton', 'skeleton_cut', 'skeleton_single', 'gabled_fallback', 'flat', 'landmark', 'gabled', 'hipped', 'pyramidal', 'skillion', 'mansard']) {
      expect(roofLabel(k)).toBe(ROOFS[k]);
      expect(roofLabel(k)).not.toBe(k);
    }
  });
  it('shows unknown values as written and handles missing values', () => {
    expect(roofLabel('butterfly')).toBe('butterfly');
    expect(roofLabel('constructor')).toBe('constructor');
    expect(roofLabel(undefined)).toBeNull();
  });
});

const b = (over: Partial<Building>): Building => ({ kind: 'building', height_m: 12, height_method: 'eubucco_estimate', ...over });

describe('card rows', () => {
  it('never shows a path or an English value as the source', () => {
    for (const d of ['docs/specs/landmarks.md', 'towns/fixture/overrides', 'local type median', 'EUBUCCO v0.2', 'OpenStreetMap', 'some_internal_key']) {
      expect(datasetLabel(d)).not.toMatch(/\.md|docs\/|towns\/|local type|_/);
    }
    expect(datasetLabel('docs/specs/landmarks.md')).toBe('Model ilustrativ de reper');
    expect(datasetLabel('docs/specs/landmarks-sighisoara.md')).toBe('Model ilustrativ de reper');
    expect(datasetLabel('local type median')).toBe('Mediana clădirilor de același tip din zonă');
  });

  it('labels the EUBUCCO interval as model spread, not as error', () => {
    const rows = sourceRows(b({ height_source: { dataset: 'EUBUCCO v0.2', id: 'x-1', iou: 0.9, interval_m: [9, 13.2] } }));
    const r = rows.find((x) => x.value === '9–13 m');
    expect(r?.label).toBe('Dispersia modelului');
    expect(r?.hint).toMatch(/Nu este eroarea/);
    expect(rows.some((x) => x.label === 'Interval')).toBe(false);
  });

  it('knows each height method of the pipeline (pipeline/pipeline/heights.py), with an own label', () => {
    const py = /^METHODS = \[([^\]]+)\]/m.exec(heightsPy)![1]!;
    const keys = [...py.matchAll(/"(\w+)"/g)].map((m) => m[1]!);
    expect(keys.length).toBeGreaterThan(6);
    expect(METHODS.map((m) => m.key).sort()).toEqual([...new Set([...keys, 'landmark_model'])].sort());
    expect(new Set(METHODS.map((m) => m.label)).size).toBe(METHODS.length);
    for (const k of keys) expect(isEstimate(b({ height_method: k as never }))).toBe(!['override', 'osm_height'].includes(k));
    expect(methodInfo('a_future_method').label).toBe('Necunoscută');
  });

  it('labels the area transfer and shows its provenance', () => {
    expect(methodInfo('eubucco_area').label).toBe('Estimată pe suprafață');
    expect(METHODS.map((m) => m.key).slice(-3)).toEqual(['eubucco_area', 'open_buildings', 'default']);
    expect(new Set(METHODS.map((m) => m.colour)).size).toBe(METHODS.length);
    expect(isEstimate(b({ height_method: 'eubucco_area' }))).toBe(true);
    const rows = sourceRows(b({ height_method: 'eubucco_area', height_source: { dataset: 'EUBUCCO v0.2', ids: ['a', 'b'], covered: 0.834, spread_m: [9.2, 13.6] } as never }));
    expect(rows).toContainEqual({ label: 'Identificatori', value: 'a, b' });
    expect(rows.find((x) => x.label === 'Acoperire')?.value).toBe('83 %');
    expect(rows.find((x) => x.label === 'Înălțimi folosite')?.value).toBe('9–14 m');
  });

  it('shows pitch and plinth when present, the plinth only above 0.5 m', () => {
    const rows = sourceRows(b({ roof_pitch_deg: 44.6, floor_m: 1.5 }));
    expect(rows).toContainEqual({ label: 'Panta acoperișului', value: '≈ 45°' });
    expect(rows).toContainEqual({ label: 'Soclu', value: '≈ 1,5 m' });
    expect(sourceRows(b({ floor_m: 0.5 })).some((x) => x.label === 'Soclu')).toBe(false);
    expect(sourceRows(b({})).some((x) => x.label === 'Soclu' || x.label === 'Panta acoperișului')).toBe(false);
  });
});

describe('aerial roof colour (v2.9)', () => {
  it('labels a roof colour that came from the image, and says so for the neighbour fallback', () => {
    const own = sourceRows(b({ roof_colour: '#b0523a', roof_family: 'red', roof_source: { method: 'roof_colour/1:trusted', px: 200, score: 0.8 } }));
    expect(own.find((x) => x.label === 'Culoarea acoperișului')?.value).toBe('din ortofoto 2017–2020');
    const nb = sourceRows(b({ roof_colour: '#b0523a', roof_family: 'red', roof_source: { method: 'roof_colour/1:neighbour' } }));
    expect(nb.find((x) => x.label === 'Culoarea acoperișului')?.value).toContain('vecine');
    expect(JSON.stringify(own)).not.toMatch(/reală"/);
    expect(sourceRows(b({})).some((x) => x.label === 'Culoarea acoperișului')).toBe(false);
  });
});

describe('credits', () => {
  const sources = [
    { name: 'OpenStreetMap', url: 'https://download.geofabrik.de/europe/romania-latest.osm.pbf', licence: 'ODbL 1.0' },
    { name: 'EUBUCCO', url: 'x', licence: 'ODbL 1.0' },
    { name: 'GEDTM30', url: 'x', licence: 'CC BY 4.0' },
    { name: 'Copernicus DEM GLO-30', url: 'x', licence: 'Copernicus DEM licence' },
  ];

  it('builds the short line from the sources', () => {
    expect(creditItems(sources).map((i) => i.text).join(' · ')).toBe('© OpenStreetMap · EUBUCCO · GEDTM30 · Copernicus DEM');
  });

  it('links OSM to the copyright page unless the source url is on openstreetmap.org', () => {
    expect(creditItems(sources)[0]!.href).toBe('https://www.openstreetmap.org/copyright');
    expect(creditItems([{ name: 'OpenStreetMap', url: 'https://www.openstreetmap.org/copyright' }])[0]!.href).toBe('https://www.openstreetmap.org/copyright');
    expect(creditItems([{ name: 'OpenStreetMap' }])[0]!.href).toBe('https://www.openstreetmap.org/copyright');
    expect(creditItems(sources)[1]!.href).toBeUndefined();
  });

  it('shortens names', () => {
    expect(shortName('Copernicus DEM GLO-30')).toBe('Copernicus DEM');
    expect(shortName('EUBUCCO v0.2')).toBe('EUBUCCO');
  });

  it('writes the release notice only when the manifest has a licence', () => {
    expect(releaseNotice({ licence: 'ODbL 1.0', sources })).toBe('Conține date OpenStreetMap și EUBUCCO, disponibile sub ODbL 1.0');
    expect(releaseNotice({ sources })).toBeNull();
  });
});

describe('eave row', () => {
  const rows = (x: Building) => sourceRows(x).map((r) => r.label);
  it('is shown for a pitched roof and hidden for a flat roof, also when the parapet makes the numbers differ', () => {
    expect(rows(b({ roof_shape: 'skeleton', height_m: 12, eave_m: 9 }))).toContain('Până la streașină');
    expect(rows(b({ roof_shape: 'flat', height_m: 6.5, eave_m: 6.2 }))).not.toContain('Până la streașină');
    expect(rows(b({ roof_shape: 'flat', height_m: 6.5, eave_m: 6.5 }))).not.toContain('Până la streașină');
  });
});

describe('card of a building with parts', () => {
  it('counts the parts in Romanian', () => {
    expect([2, 5, 19, 20, 21, 101, 119, 120].map(partsLabel)).toEqual(['2 părți', '5 părți', '19 părți', '20 de părți', '21 de părți', '101 părți', '119 părți', '120 de părți']);
  });

  it('shows the name of the outline, the height of the tallest piece with its source, and the count', () => {
    const top = { kind: 'building', height_m: 21.3, eave_m: 18, levels: 4, roof_shape: 'hipped', height_method: 'osm_height', height_source: { dataset: 'OpenStreetMap' }, osm: 'way/12' } as Building;
    const c = groupCard('way/10', { name: 'Teatrul Național', kind: 'building', height_m: 21.3, top: 2, fids: [1, 2, 3] }, top);
    expect(c.title).toBe('Teatrul Național');
    expect(c.kind).toBe('Clădire · 3 părți');
    expect(c.height).toBe('≈ 21 m');
    const labels = c.rows.map((r) => r.label);
    expect(labels).toContain('Sursă');
    expect(labels).not.toContain('Acoperiș'); // roof and floors belong to one piece
    expect(c.rows.find((r) => r.label === 'OSM')?.value).toBe('way/10');
  });

  it('shows the height of the main piece and the top as a second line (v2.8)', () => {
    const main = { kind: 'building', height_m: 23, height_method: 'osm_height', height_source: { dataset: 'OpenStreetMap' } } as Building;
    const c = groupCard('way/10', { name: 'Teatru', kind: 'building', height_m: 34, top: 2, main: 1, main_height_m: 23, fids: [1, 2] }, main);
    expect(c.height).toBe('≈ 23 m');
    expect(c.peak).toBe('vârf ≈ 34 m');
  });

  it('has no second line when the main piece is the top or the heights round alike', () => {
    expect(groupCard('way/10', { name: 'A', kind: 'building', height_m: 21.3, top: 2, main: 2, main_height_m: 21.3, fids: [1, 2] }, undefined).peak).toBeNull();
    expect(groupCard('way/10', { name: 'A', kind: 'building', height_m: 21.4, top: 2, main: 1, main_height_m: 21.0, fids: [1, 2] }, undefined).peak).toBeNull();
    expect(groupCard('way/10', { name: 'A', kind: 'building', height_m: 21.3, top: 2, fids: [1, 2] }, undefined).peak).toBeNull(); // a release before v2.8
  });

  it('has a neutral title for an outline without a name', () => {
    expect(groupCard('way/10', { name: null, kind: 'building', height_m: 9, top: 1, fids: [1, 2] }, undefined).title).toBe('Clădire fără nume');
  });
});

describe('height from levels (contract v2.22)', () => {
  const lv = b({ height_method: 'osm_levels', levels: 3, height_source: { dataset: 'OpenStreetMap', rule: '3 m per level, roof rises up to 3 m above the eave' } });
  it('says that the height is a conversion, and is an estimate', () => {
    const r = sourceRows(lv).find((x) => x.label === 'Înălțimea');
    expect(r?.value).toBe('Calculată din numărul de etaje: 3 m pe etaj');
    expect(r?.hint).toMatch(/3 m/);
    expect(isEstimate(lv)).toBe(true);
  });
  it('leaves the roof hint out for a flat roof', () => {
    const flat = b({ height_method: 'osm_levels', levels: 3, height_source: { dataset: 'OpenStreetMap', rule: '3 m per level' } });
    expect(sourceRows(flat).find((x) => x.label === 'Înălțimea')?.hint).toBeUndefined();
  });
});
