import { describe, expect, it } from 'vitest';
import { decodeHash, decodeLink, encodeHash } from '../src/hash';
import type { ViewState } from '../src/types';

const base: ViewState = { town: 'brasov', bearing: 30, tilt: 50, zoom: 1, cx: 12.5, cz: -40.2, selected: 17, overlay: 'method' };

describe('the old trail scene of Brașov (brief 136)', () => {
  it('keeps the ground point of a link with a camera', () => { expect(decodeHash('#t=brasov-trasee&b=300&z=0.3&c=0,-1500')).toEqual({ town: 'brasov-mare', bearing: 300, zoom: 0.3, cx: 0, cz: -1500, overlay: 'none' }); });
  it('gives a bare link the old home view', () => { expect(decodeHash('#t=brasov-trasee')).toEqual({ town: 'brasov-mare', bearing: 180, tilt: 35, zoom: 0.14, cx: 0, cz: 0, overlay: 'none' }); });
  it('adds no camera to a link with a selection', () => { expect(decodeHash('#t=brasov-trasee&s=way/1').cx).toBeUndefined(); });
});

describe('the old Bucegi scene (brief 134)', () => {
  it('opens the wider scene at the same ground point', () => { expect(decodeHash('#t=bucegi&b=300&z=0.25&c=800,-1500')).toEqual({ town: 'bucegi-sud', bearing: 300, zoom: 0.25, cx: -152, cz: -3233, overlay: 'none' }); });
  it('keeps the old scene for a link with the friends layer', () => { expect(decodeHash('#t=bucegi&c=800,-1500&k=1')).toMatchObject({ town: 'bucegi', cx: 800, cz: -1500 }); });
});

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

  it('keeps the look (contract v2.51), and drops an unknown one', () => {
    const h = encodeHash({ ...base, look: 'clay' });
    expect(h).toContain('&m=clay');
    expect(decodeHash(h).look).toBe('clay');
    expect(encodeHash({ ...base, look: 'normal' })).not.toContain('m=');
    expect(decodeHash('t=brasov&m=x').look).toBeUndefined();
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

  it('orthoroof:0 switches the photo off on flat roofs; roofs are on by default (brief 103)', () => {
    expect(encodeHash({ ...base, ortho: true, fx: { orthoRoof: false } })).toContain('l=ortho,orthoroof:0');
    expect(encodeHash({ ...base, ortho: true, fx: { orthoRoof: true } })).not.toContain('orthoroof');
    expect(encodeHash({ ...base, ortho: true })).not.toContain('orthoroof');
    expect(encodeHash({ ...base, fx: { orthoRoof: false } })).not.toContain('orthoroof');       // counts with the photo only
    expect(decodeHash('#t=x&l=ortho,orthoroof:0').fx).toEqual({ ortho: 100, orthoRoof: false });
    expect(decodeHash('#t=x&l=ortho,orthoroof').fx?.orthoRoof).toBeUndefined();
    expect(decodeHash('#t=x&l=ortho,orthoroof:0').layers).toBeUndefined();
    expect(decodeHash('#t=x&l=ortho:60,orthobw').fx).toEqual({ ortho: 60, orthoSat: 0 });      // an old link opens grey (brief 106)
    expect(decodeHash('#t=x&l=ortho:60,orthosat:35').fx).toEqual({ ortho: 60, orthoSat: 35 });
    expect(decodeHash('#t=x&l=ortho,orthosat:0,orthobw').fx?.orthoSat).toBe(0);
    expect(decodeHash('#t=x&l=ortho,orthosat:999').fx?.orthoSat).toBe(100);
    expect(decodeHash('#t=x&l=orthosat:20').layers).toBeUndefined();      // not an information layer
    expect(encodeHash({ ...base, ortho: true, fx: { orthoSat: 100 } })).not.toContain('orthosat');      // the default writes nothing
    expect(encodeHash({ ...base, ortho: true, fx: { orthoSat: 0 } })).toContain('l=ortho,orthosat:0');
    expect(encodeHash({ ...base, ortho: true, fx: { orthoSat: 0 } })).not.toContain('orthobw');
  });

  it('writes and reads the strength of the far-view effects: token:percent, no value = 100 (brief T07 part E)', () => {
    const h = encodeHash({ ...base, contours: true, ortho: true, fx: { contours: 60, ortho: 30, relief: 150, orthoSat: 40 } });
    expect(h).toContain('l=contours:60,ortho:30,orthosat:40,relief:150');
    const d = decodeHash(`#${h}`);
    expect(d.contours).toBe(true);
    expect(d.ortho).toBe(true);
    expect(d.fx).toEqual({ contours: 60, ortho: 30, relief: 150, orthoSat: 40 });
    expect(d.layers).toBeUndefined();       // none of the tokens is an information layer
    // 100 is the default: the token has no value. The relief is on by default: only a change is written, and 0 means off.
    expect(encodeHash({ ...base, contours: true, ortho: true, fx: { contours: 100, ortho: 100, relief: 100 } })).toContain('l=contours,ortho');
    expect(encodeHash({ ...base, fx: { relief: 100 } })).not.toContain('relief');
    expect(encodeHash({ ...base, fx: { relief: 0 } })).toContain('l=relief:0');
    expect(decodeHash('#t=x&l=relief:0').fx).toEqual({ relief: 0 });
    // the photo options count only when the photo is on
    expect(encodeHash({ ...base, ortho: false, fx: { ortho: 40, orthoSat: 0 } })).not.toContain('ortho');
    // a token without a value, an old link, values out of range, bad values
    expect(decodeHash('#t=x&l=contours,ortho').fx).toEqual({ contours: 100, ortho: 100 });
    expect(decodeHash('#t=x&l=ortho:999,contours:150,relief:999').fx).toEqual({ ortho: 100, contours: 100, relief: 200 });
    expect(decodeHash('#t=x&l=ortho:abc,contours:-5,relief:1.5').contours).toBeUndefined();     // not a token: dropped
    expect(decodeHash('#t=x&l=osm-water,ortho:60').layers).toEqual(['osm-water']);
    expect(decodeHash('#t=x&l=lift,osm-water').fx).toBeUndefined();
  });
});

describe('brief 102: the photo switch of a town', () => {
  it('writes and reads the photo and its strength without the other far-view tokens', () => {
    const h = encodeHash({ ...base, ortho: true, fx: { ortho: 50, orthoSat: 0 } });
    expect(h).toContain('l=ortho:50,orthosat:0');
    expect(h).not.toContain('contours');
    expect(h).not.toContain('relief');
    const d = decodeHash(h);
    expect(d.ortho).toBe(true);
    expect(d.fx).toEqual({ ortho: 50, orthoSat: 0 });
  });
});

describe('default layers of a scene (contract v2.48)', () => {
  const defaults = ['bike', 'ortho:70', 'orthosat:35', 'relief:0'];
  const base: ViewState = { town: 'x', bearing: 0, tilt: 45, zoom: 1, cx: 0, cz: 0, selected: null, group: null, overlay: 'none' };
  it('a link without l= takes them, and keeps its own overlay', () => {
    const d = decodeLink('#t=x&o=method', defaults);
    expect(d).toMatchObject({ town: 'x', overlay: 'method', ortho: true, layersOff: ['bike'], fx: { ortho: 70, orthoSat: 35, relief: 0 } });
  });
  it('a link with l=, also empty, keeps its own choice', () => {
    expect(decodeLink('#t=x&l=contours', defaults)).toEqual(decodeHash('#t=x&l=contours'));
    expect(decodeLink('#t=x&l=', defaults).ortho).toBeUndefined();
    expect(decodeLink('#t=x').ortho).toBeUndefined();
  });
  it('a state without layers writes an empty l= only when asked', () => {
    expect(encodeHash(base)).not.toContain('l=');
    expect(decodeLink(encodeHash(base, true), defaults).ortho).toBeUndefined();
  });
});

describe('other names of a town', () => {
  it('opens Miercurea Ciuc by its Hungarian name, with and without accents', () => {
    for (const h of ['t=csíkszereda', 't=csikszereda', 't=Cs%C3%ADkszereda', '#csíkszereda', '#cs%C3%ADkszereda', 't=csi\u0301kszereda&z=3']) expect(decodeHash(h).town).toBe('miercurea-ciuc');
  });
  it('leaves other links alone', () => {
    expect(decodeHash('t=brasov').town).toBe('brasov');
    expect(decodeHash('brasov').town).toBeUndefined();
  });
});
