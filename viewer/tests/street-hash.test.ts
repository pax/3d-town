import { describe, expect, it } from 'vitest';
import { decodeHash, encodeHash } from '../src/hash';
import { openingState } from '../src/prefs';
import type { ViewState } from '../src/types';

const state: ViewState = { town: 'brasov', bearing: 0, tilt: 50, zoom: 1, cx: 0, cz: 0, selected: null, overlay: 'none' };

describe('street names in the link (contract v2.63)', () => {
  it('writes only the on state', () => {
    expect(encodeHash(state, true)).toMatch(/&l=$/);
    expect(encodeHash({ ...state, streetsOn: true })).toMatch(/&l=streets$/);
    const back = decodeHash(encodeHash({ ...state, streetsOn: true, layers: ['lmi'] }));
    expect(back.streetsOn).toBe(true);
    expect(back.layers).toEqual(['lmi']);
    expect(decodeHash('t=brasov&l=').streetsOn).toBeUndefined();
  });
  it('keeps the setting of the visitor for a link without l=, and not for a complete link', () => {
    expect(openingState('#t=brasov', [], false, { streetsOn: true }).streetsOn).toBe(true);
    expect(openingState('#t=brasov&l=', [], false, { streetsOn: true }).streetsOn).toBeUndefined();
  });
});
