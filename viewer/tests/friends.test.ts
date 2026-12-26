import { describe, expect, it } from 'vitest';
import { classOf, countOf, outside, unpack } from '../src/friends-data';
import { decodeHash, encodeHash, readKey, withKey } from '../src/hash';
// @ts-expect-error: a plain Node script without types
import { pack } from '../scripts/friends-pack.mjs';

const data = { schema: 1, segments: [{ n: { run: 3, ride: 5 }, xyz: [0, 1, 2, 3, 4, 5] }] };
const keyBytes = new Uint8Array(32).map((_, i) => i * 7);
const key = btoa(String.fromCharCode(...keyBytes)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const packed = (scene = 'bucegi'): Uint8Array<ArrayBuffer> => new Uint8Array((pack as (j: string, k: Uint8Array, s: string) => Uint8Array)(JSON.stringify(data), keyBytes, scene));

describe('friends file', () => {
  it('packs and unpacks', async () => {
    expect(await unpack(packed(), key, 'bucegi')).toEqual(data.segments);
    expect(String.fromCharCode(...packed().subarray(0, 4))).toBe('F3DT');
  });
  it('refuses a wrong key, another scene and a broken file', async () => {
    await expect(unpack(packed(), `A${key.slice(1)}`.replace(/^AA/, 'BA'), 'bucegi')).rejects.toThrow();
    await expect(unpack(packed(), 'short', 'bucegi')).rejects.toThrow();
    await expect(unpack(packed(), key, 'mamaia')).rejects.toThrow();
    const bad = packed();
    bad[bad.length - 3]! ^= 1;
    await expect(unpack(bad, key, 'bucegi')).rejects.toThrow();
    await expect(unpack(packed().slice(0, 20), key, 'bucegi')).rejects.toThrow();
    await expect(unpack(new TextEncoder().encode('<!doctype html><html></html>                  '), key, 'bucegi')).rejects.toThrow();
  });
  it('counts over the types that are on', () => {
    expect(countOf({ run: 3, ride: 5 }, new Set(['run', 'ride', 'ski']))).toBe(8);
    expect(countOf({ run: 3, ride: 5 }, new Set(['ski']))).toBe(0);
    expect([0, 1, 2, 3, 6, 13, 31, 500].map(classOf)).toEqual([-1, 0, 0, 1, 2, 3, 4, 4]);
  });
});

describe('lines of a joined scene (brief 152)', () => {
  const cut = (xyz: number[]): number[][] => outside([{ n: { run: 2 }, xyz }], [-10, -10, 10, 10]).map((s) => s.xyz);
  it('stops at the box of the open scene, with the height of the cut step', () => {
    expect(cut([0, 0, -30, 0, 20, 10])).toEqual([[0, 0, -30, 0, 10, -10]]); // goes in and stays
    expect(cut([0, 5, 0, 30, 5, 0])).toEqual([[10, 5, 0, 30, 5, 0]]); // comes out
    expect(cut([-30, 0, 0, 30, 6, 0])).toEqual([[-30, 0, 0, -10, 2, 0], [10, 4, 0, 30, 6, 0]]); // crosses in one step
  });
  it('keeps a line outside as it is, drops a line inside, and splits a line that leaves and returns', () => {
    const out = [20, 1, 0, 30, 2, 0, 40, 3, 0];
    expect(cut(out)).toEqual([out]);
    expect(cut([0, 0, 0, 5, 0, 5])).toEqual([]);
    expect(cut([20, 0, 0, 0, 0, 0, 0, 0, 20])).toEqual([[20, 0, 0, 10, 0, 0], [0, 0, 10, 0, 0, 20]]);
  });
});

describe('friends key in the link', () => {
  it('goes round trip and stays out of the view state', () => {
    const view = encodeHash({ town: 'bucegi', bearing: 10, tilt: 45, zoom: 1, cx: 0, cz: 0, selected: null, overlay: 'none', route: null });
    const link = `#${withKey(view, key)}`;
    expect(readKey(link)).toBe(key);
    expect(withKey(link.slice(1), key)).toBe(link.slice(1));
    expect(decodeHash(link)).toEqual(decodeHash(view));
  });
  it('is absent from a copied link', () => {
    const view = encodeHash({ town: 'bucegi', bearing: 10, tilt: 45, zoom: 1, cx: 0, cz: 0, selected: null, overlay: 'none', route: null });
    expect(view).not.toContain('h=');
    expect(withKey(`${view}&h=${key}`, null)).toBe(view);
    expect(withKey('', key)).toBe(`h=${key}`);
    expect(readKey('#t=bucegi&h=a%20b')).toBeNull();
  });
});
