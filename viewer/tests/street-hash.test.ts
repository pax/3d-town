import { describe, expect, it } from 'vitest';
import { decodeHash, encodeHash } from '../src/hash';
import { openingState } from '../src/prefs';
import type { ViewState } from '../src/types';

const state: ViewState = { town: 'brasov', bearing: 0, tilt: 50, zoom: 1, cx: 0, cz: 0, selected: null, overlay: 'none' };

describe('street names in the link (contract v2.63)', () => {
  it('writes only the off state', () => {
    expect(encodeHash(state, true)).toMatch(/&l=$/);
    expect(encodeHash({ ...state, streetsOff: true })).toContain('l=streets:0');
    const back = decodeHash(encodeHash({ ...state, streetsOff: true, layers: ['lmi'] }));
    expect(back.streetsOff).toBe(true);
    expect(back.layers).toEqual(['lmi']);
    expect(decodeHash('t=brasov&l=').streetsOff).toBeUndefined();
  });
  it('keeps the setting of the visitor for a link without l=, and not for a complete link', () => {
    expect(openingState('#t=brasov', [], false, { streetsOff: true }).streetsOff).toBe(true);
    expect(openingState('#t=brasov&l=', [], false, { streetsOff: true }).streetsOff).toBeUndefined();
  });
});
