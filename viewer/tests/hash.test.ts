import { describe, expect, it } from 'vitest';
import { decodeHash, encodeHash } from '../src/hash';
import type { ViewState } from '../src/types';

const base: ViewState = { town: 'brasov', bearing: 30, tilt: 50, zoom: 1, cx: 12.5, cz: -40.2, selected: 17, overlay: 'method' };

describe('hash round trip', () => {
  it('restores every field', () => {
    const h = encodeHash(base);
    expect(h).toBe('t=brasov&b=30&p=50&z=1&c=12.5,-40.2&s=17&o=method');
    expect(decodeHash(`#${h}`)).toEqual(base);
  });

  it('omits selection and overlay when off, and decodes them as absent', () => {
    const h = encodeHash({ ...base, selected: null, overlay: 'none' });
    expect(h).not.toContain('s=');
    expect(h).not.toContain('o=');
    const d = decodeHash(h);
    expect(d.selected).toBeUndefined();
    expect(d.overlay).toBe('none');
  });

  it('wraps the bearing into [0, 360)', () => {
    expect(decodeHash('b=-30').bearing).toBe(330);
    expect(decodeHash('b=725').bearing).toBe(5);
    expect(encodeHash({ ...base, bearing: -90 })).toContain('b=270');
  });

  it('rounds on encode so that encode(decode(h)) is stable', () => {
    const h = encodeHash({ ...base, bearing: 33.333333, zoom: 1.23456, cx: 0.04999, cz: 99.96 });
    expect(encodeHash({ ...base, ...decodeHash(h) })).toBe(h);
  });

  it('writes the aerial switches that are off, and reads them back', () => {
    expect(encodeHash({ ...base, off: [] })).toBe(encodeHash(base));
    const h = encodeHash({ ...base, overlay: 'colour', off: ['roof', 'green'] });
    expect(h).toContain('o=colour&x=roof,green');
    const d = decodeHash(h);
    expect(d.overlay).toBe('colour');
    expect(d.off).toEqual(['roof', 'green']);
    expect(decodeHash('t=a&x=roof,zzz,roof').off).toEqual(['roof']);
    expect(decodeHash('t=a').off).toBeUndefined();
  });

  it('clamps tilt and zoom, and ignores garbage', () => {
    const d = decodeHash('t=a b&p=5&z=99&c=1&s=x&o=zzz');
    expect(d.town).toBeUndefined();
    expect(d.tilt).toBe(20);
    expect(d.zoom).toBe(8);
    expect(d.cx).toBeUndefined();
    expect(d.selected).toBeUndefined();
    expect(d.overlay).toBe('none');
  });

  it('writes the OSM reference instead of the fid, and reads both', () => {
    const h = encodeHash({ ...base, selectedOsm: 'way/123456' });
    expect(h).toContain('s=way/123456');
    expect(h).not.toContain('s=17');
    const d = decodeHash(`#${h}`);
    expect(d.selectedOsm).toBe('way/123456');
    expect(d.selected).toBeUndefined();
    expect(decodeHash('s=relation/9').selectedOsm).toBe('relation/9');
    expect(decodeHash('s=17')).toMatchObject({ selected: 17 });
    expect(decodeHash('s=17').selectedOsm).toBeUndefined();
  });

  it('reads and writes an eub/ reference, and rejects a malformed one', () => {
    const h = encodeHash({ ...base, selectedOsm: 'eub/0b764ce3f1ee4465-1' });
    expect(h).toContain('s=eub/0b764ce3f1ee4465-1');
    expect(decodeHash(h).selectedOsm).toBe('eub/0b764ce3f1ee4465-1');
    for (const bad of ['eub/', 'eub/a b', 'eub/../x', 'eub/a/b']) expect(decodeHash(`s=${bad}`).selectedOsm).toBeUndefined();
  });

  it('ignores a malformed OSM reference', () => {
    for (const bad of ['way/', 'way/x', 'wy/12', '../../etc', 'way/12/13']) {
      const d = decodeHash(`s=${bad}`);
      expect(d.selectedOsm).toBeUndefined();
      expect(d.selected).toBeUndefined();
    }
  });

  it('writes the far-view switches as tokens of l=, next to the layers, and reads them back (brief T07)', () => {
    const h = encodeHash({ ...base, layersOff: ['lift'], layers: ['osm-water'], contours: true, ortho: true });
    expect(h).toContain('l=lift,osm-water,contours,ortho');
    const d = decodeHash(`#${h}`);
    expect(d.contours).toBe(true);
    expect(d.ortho).toBe(true);
    expect(d.layersOff).toEqual(['lift']);
    expect(d.layers).toEqual(['osm-water']);       // the tokens are not information layers
    expect(encodeHash({ ...base, contours: false })).not.toContain('contours');
    const none = decodeHash('#t=x&l=lift');
    expect(none.contours).toBeUndefined();
    expect(none.ortho).toBeUndefined();
    expect(decodeHash('#t=x&l=contours').layers).toBeUndefined();
  });
});
