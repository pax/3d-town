import { afterEach, describe, expect, it, vi } from 'vitest';
import type { LayerDef, LayerFeature } from '../src/layers';
import { extraUrls, loadExtras, loadSite, mergeLayers, parseExtra, parseSite, PUBLIC_SITE, type ExtraFile } from '../src/site';

const f = (id: string, extra: Partial<LayerFeature> = {}): LayerFeature => ({ id, title: id, kind: 'k', coord_quality: 'exact', fields: {}, xz: [1, 2], y: 3, ...extra });
const layer = (id: string, features: LayerFeature[] = [f(`${id}-1`)]): LayerDef => ({ id, title: id, licence: 'l', credit: 'c', separable: true, count: features.length, features });
const answer = (body: string, status = 200) => vi.stubGlobal('fetch', vi.fn(async () => new Response(body, { status })));
const ids = (r: ReturnType<typeof mergeLayers>) => r.layers.map((x) => [x.def.id, x.colour]);

afterEach(() => vi.unstubAllGlobals());

describe('site.json', () => {
  it('reads the public file', () => {
    expect(parseSite({ schema: 1, id: 'public' })).toEqual({ id: 'public', hide: new Set(), extra: [] });
  });
  it('reads hide and extra, and ignores an unknown key', () => {
    const s = parseSite({ schema: 1, theme: 'x', layers: { hide: ['photos'], extra: [{ set: 'lan', towns: ['brasov'], note: 'n' }], other: 1 } });
    expect([...s.hide]).toEqual(['photos']);
    expect(s.extra).toEqual([{ set: 'lan', towns: ['brasov'] }]);
    expect(extraUrls(s, './', 'brasov')).toEqual(['./extra/lan/brasov.json']);
    expect(extraUrls(s, './', 'iasi')).toEqual([]);
  });
  it('gives the public behaviour and one warning for a missing, broken or foreign file', async () => {
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => {});
    for (const [body, status] of [['', 404], ['<!doctype html>', 200], ['{"schema": 2, "layers": {"hide": ["lmi"]}}', 200], ['{"schema": 1, "layers": {"hide": "lmi"}}', 200],
      ['{"schema": 1, "layers": {"extra": [{"set": "../x", "towns": ["brasov"]}]}}', 200]] as const) {
      answer(body, status);
      warn.mockClear();
      expect(await loadSite('./site.json')).toBe(PUBLIC_SITE);
      expect(warn).toHaveBeenCalledTimes(1);
    }
    warn.mockRestore();
  });
});

describe('the layers of a site', () => {
  const release = [layer('a'), layer('b'), layer('c')];
  const extra = (layers: LayerDef[], built = 't1'): ExtraFile => ({ built, layers });
  it('hides a release layer and keeps the colours of the others', () => {
    expect(ids(mergeLayers(release, new Set(['b', 'photos']), [], 't1'))).toEqual([['a', 0], ['c', 2]]);
    expect(ids(mergeLayers(release, new Set(), [], 't1'))).toEqual([['a', 0], ['b', 1], ['c', 2]]);
  });
  it('adds an extra layer after the others', () => {
    const r = mergeLayers(release, new Set(), [extra([layer('x')])], 't1');
    expect(ids(r)).toEqual([['a', 0], ['b', 1], ['c', 2], ['x', 3]]);
    expect(r.added.map((l) => l.id)).toEqual(['x']);
  });
  it('replaces a layer in its place, also a hidden one', () => {
    const r = mergeLayers(release, new Set(['b']), [extra([layer('b', [f('new'), f('new2')])])], 't1');
    expect(ids(r)).toEqual([['a', 0], ['b', 1], ['c', 2]]);
    expect(r.layers[1]!.def.features.map((x) => x.id)).toEqual(['new', 'new2']);
    expect(r.layers[1]!.def.count).toBe(2);
  });
  it('takes the joins away from the features of another build', () => {
    const joined = f('j', { fid: 7, join: 'within', xz: [10, 10], src_xz: [11, 12] });
    const fresh = mergeLayers(release, new Set(), [extra([layer('x', [joined])])], 't1');
    expect(fresh.stale).toBe(false);
    expect(fresh.layers[3]!.def.features[0]).toEqual(joined);
    const old = mergeLayers(release, new Set(), [extra([layer('x', [joined])], 't0')], 't1');
    expect(old.stale).toBe(true);
    const got = old.layers[3]!.def.features[0]!;
    expect(got.fid).toBeUndefined();
    expect(got.join).toBeUndefined();
    expect(got.xz).toEqual([11, 12]);
  });
});

describe('extra files', () => {
  const file = (town: string) => JSON.stringify({ schema: 1, town, built: 't1', layers: [layer('x')] });
  it('refuses a file of another town or with a feature without a position', () => {
    expect(parseExtra(JSON.parse(file('brasov')), 'brasov').layers).toHaveLength(1);
    expect(() => parseExtra(JSON.parse(file('iasi')), 'brasov')).toThrow();
    expect(() => parseExtra({ schema: 1, town: 'brasov', built: 't1', layers: [layer('x', [{ id: 'q' } as LayerFeature])] }, 'brasov')).toThrow();
  });
  it('leaves out a failed file and keeps the others', async () => {
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => {});
    vi.stubGlobal('fetch', vi.fn(async (u: string) => (u === 'bad' ? new Response('', { status: 404 }) : new Response(file('brasov')))));
    expect(await loadExtras(['bad', 'good'], 'brasov')).toHaveLength(1);
    expect(warn).toHaveBeenCalledTimes(1);
    warn.mockRestore();
  });
});
