import { describe, expect, it } from 'vitest';
import { formatAddr, osmLink, poiKind, recordFor, safeLink } from '../src/info';
import type { InfoMap } from '../src/info';

describe('safeLink', () => {
  it('allows only http(s) websites', () => {
    expect(safeLink('website', 'https://example.org/a')).toBe('https://example.org/a');
    expect(safeLink('website', 'javascript:alert(1)')).toBeNull();
    expect(safeLink('website', 'example.org')).toBeNull();
  });
  it('builds wikidata and wikipedia links from the value', () => {
    expect(safeLink('wikidata', 'Q123')).toBe('https://www.wikidata.org/wiki/Q123');
    expect(safeLink('wikidata', 'Q1"><script>')).toBeNull();
    expect(safeLink('wikipedia', 'ro:Biserica Neagră')).toBe('https://ro.wikipedia.org/wiki/Biserica_Neagr%C4%83');
    expect(safeLink('wikipedia', 'Biserica')).toBeNull();
    expect(safeLink('description', 'https://x.org')).toBeNull();
  });
  it('links only well-formed OSM references', () => {
    expect(osmLink('way/12')).toBe('https://www.openstreetmap.org/way/12');
    expect(osmLink('way/12/../x')).toBeNull();
    expect(osmLink(null)).toBeNull();
  });
});

describe('records', () => {
  const a = (street: string, n: string, from = 'building') => ({ street, housenumber: n, from });
  it('formats an address', () => {
    expect(formatAddr({ ...a('Strada Mare', '4'), postcode: '500001', city: 'Brașov' })).toBe('Strada Mare 4, 500001 Brașov');
  });
  it('merges the pieces of a group, main piece first, without duplicate addresses', () => {
    const info: InfoMap = new Map([
      [2, { addr: [a('S', '1')], tags: { building: 'yes' } }],
      [1, { addr: [a('S', '1'), a('T', '2', 'node/5')], pois: [{ osm: 'node/5', name: 'X' }] }],
    ]);
    const r = recordFor(info, 1, { name: null, kind: 'building', height_m: 1, top: 1, main: 2, fids: [1, 2] });
    expect(r?.addr?.map((x) => x.street)).toEqual(['S', 'T']);
    expect(r?.tags).toEqual({ building: 'yes' });
    expect(r?.pois).toHaveLength(1);
    expect(recordFor(info, 9, undefined)).toBeNull();
  });
});

describe('poiKind', () => {
  it('gives a Romanian label for a common kind and keeps the tag otherwise', () => {
    expect(poiKind('amenity=pharmacy')).toBe('farmacie');
    expect(poiKind('craft=brewery')).toBe('craft=brewery');
    expect(poiKind(undefined)).toBeUndefined();
  });
});
