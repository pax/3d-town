import { describe, expect, it } from 'vitest';
import { classOf, countOf, unpack } from '../src/friends-data';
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
