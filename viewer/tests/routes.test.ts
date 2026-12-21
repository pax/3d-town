import { describe, expect, it } from 'vitest';
import { chooseLabels, profileIndexAt, profileSvg, routeProfile, distToSegment2, formatMetres, legendMarks, pisteLegend, markSymbol, markSvg, markText, pisteColour, routeRows, stepRoute, type LabelCandidate, type Route, type RouteLine } from '../src/routes';
import { decodeHash, encodeHash } from '../src/hash';
import { trackKindsIn, trackOpacity, type TrackRec } from '../src/routes';
import { depthBias } from '../src/trails';

describe('link keys l= and w=', () => {
  it('reads the layers that are off and the winter switch', () => {
    const h = decodeHash('#t=poiana-brasov&l=piste,lift&w=1');
    expect(h.layersOff).toEqual(['piste', 'lift']);
    expect(h.winter).toBe(true);
  });
  it('drops unknown layers and repeats; no key gives no field', () => {
    expect(decodeHash('#t=a&l=piste,piste,foo,').layersOff).toEqual(['piste']);
    const h = decodeHash('#t=a&w=0');
    expect(h.winter).toBeUndefined();
    expect(h.layersOff).toBeUndefined();
  });
  it('writes the keys only when they differ from the default, and round-trips a route', () => {
    const base = { town: 'p', bearing: 0, tilt: 40, zoom: 1, cx: 0, cz: 0, selected: null, overlay: 'none' as const };
    expect(encodeHash(base)).not.toMatch(/[&]l=|w=/);
    const s = encodeHash({ ...base, layersOff: ['hiking', 'bike'], winter: true, route: 'relation/5430801' });
    expect(s).toContain('l=hiking,bike');
    expect(s).toContain('w=1');
    expect(s).toContain('s=relation/5430801');
    const back = decodeHash(`#${s}`);
    expect(back.layersOff).toEqual(['hiking', 'bike']);
    expect(back.winter).toBe(true);
    expect(back.selectedOsm).toBe('relation/5430801');
  });
  it('a route wins over a building reference in the link', () => {
    const base = { town: 'p', bearing: 0, tilt: 40, zoom: 1, cx: 0, cz: 0, selected: 7, selectedOsm: 'way/1', overlay: 'none' as const };
    expect(encodeHash({ ...base, route: 'way/9' })).toContain('s=way/9');
  });
});

describe('route selection on a shared line', () => {
  const keys = ['relation/1', 'relation/2', 'way/3'];
  it('the first click gives the first route', () => {
    expect(stepRoute(keys, null)).toBe('relation/1');
  });
  it('a click on the same line steps to the next route and then round to the first', () => {
    expect(stepRoute(keys, 'relation/1')).toBe('relation/2');
    expect(stepRoute(keys, 'relation/2')).toBe('way/3');
    expect(stepRoute(keys, 'way/3')).toBe('relation/1');
  });
  it('a click on a line that does not carry the selection starts at the first route', () => {
    expect(stepRoute(keys, 'relation/99')).toBe('relation/1');
  });
  it('a line with one route keeps it; no route gives null', () => {
    expect(stepRoute(['relation/1'], 'relation/1')).toBe('relation/1');
    expect(stepRoute([], null)).toBeNull();
  });
});

describe('segment distance', () => {
  it('measures to the segment, not to the line', () => {
    expect(Math.sqrt(distToSegment2(5, 3, 0, 0, 10, 0))).toBeCloseTo(3);
    expect(Math.sqrt(distToSegment2(-4, 3, 0, 0, 10, 0))).toBeCloseTo(5);
    expect(distToSegment2(1, 1, 2, 2, 2, 2)).toBeCloseTo(2);
  });
});

describe('label priority', () => {
  const c = (id: string, kind: LabelCandidate['kind'], x: number, ele?: number): LabelCandidate => ({ id, kind, x, y: 100, w: 80, h: 18, ...(ele !== undefined ? { ele } : {}) });
  it('a peak wins over a hut, a hut over the rest, where labels overlap', () => {
    const out = chooseLabels([c('spring', 'spring', 100), c('hut', 'hut', 110), c('peak', 'peak', 120, 1500)]);
    expect(out.map((o) => o.id)).toEqual(['peak']);
    expect(chooseLabels([c('spring', 'spring', 100), c('hut', 'hut', 110)]).map((o) => o.id)).toEqual(['hut']);
  });
  it('a higher peak wins over a lower one', () => {
    expect(chooseLabels([c('low', 'peak', 100, 1100), c('high', 'peak', 110, 1800)]).map((o) => o.id)).toEqual(['high']);
  });
  it('labels that do not overlap all stay', () => {
    expect(chooseLabels([c('a', 'peak', 0), c('b', 'hut', 200), c('c', 'spring', 400)]).map((o) => o.id)).toEqual(['a', 'b', 'c']);
  });
  it('keeps a margin around the text: boxes that nearly touch do not both show', () => {
    const near = (id: string, x: number): LabelCandidate => ({ id, kind: 'hut', x, y: 100, w: 80, h: 18 });
    expect(chooseLabels([near('a', 0), near('b', 83)]).map((o) => o.id)).toEqual(['a']);      // 3 px of free space is the minimum: 80 + 3 px = overlap with margin
    expect(chooseLabels([near('a', 0), near('b', 87)]).map((o) => o.id)).toEqual(['a', 'b']);
  });
  it('a label does not cover the marker dot of a label that is placed', () => {
    const a: LabelCandidate = { id: 'a', kind: 'peak', x: 0, y: 100, w: 60, h: 18, ele: 1800 };      // marker at y 111
    const b: LabelCandidate = { id: 'b', kind: 'hut', x: 0, y: 120, w: 60, h: 18 };                  // its text covers y 111 to 129
    expect(chooseLabels([a, b]).map((o) => o.id)).toEqual(['a']);
  });
  it('a hidden label shows again when there is room', () => {
    const a: LabelCandidate = { id: 'a', kind: 'peak', x: 0, y: 100, w: 80, h: 18, ele: 1800 };
    const b: LabelCandidate = { id: 'b', kind: 'hut', x: 40, y: 100, w: 80, h: 18 };
    expect(chooseLabels([a, b]).map((o) => o.id)).toEqual(['a']);
    expect(chooseLabels([a, { ...b, x: 140 }]).map((o) => o.id)).toEqual(['a', 'b']);      // the view zooms in: they move apart
  });
  it('at most the maximum, the highest priority first', () => {
    const many = Array.from({ length: 40 }, (_, i) => c(`p${i}`, i < 30 ? 'peak' : 'hut', i * 100, 1000 + i));
    const out = chooseLabels(many, 24);
    expect(out).toHaveLength(24);
    expect(out.every((o) => o.kind === 'peak')).toBe(true);
  });
});

describe('mark symbol', () => {
  it('maps the OSMC shapes of the release', () => {
    expect(markSymbol({ colour: 'red', shape: 'cross' }).shape).toBe('cross');
    expect(markSymbol({ colour: 'blue', shape: 'stripe' }).shape).toBe('stripe');
    expect(markSymbol({ colour: 'blue', shape: 'bar' }).shape).toBe('stripe');
    expect(markSymbol({ colour: 'yellow', shape: 'triangle' }).shape).toBe('triangle');
    expect(markSymbol({ colour: 'blue', shape: 'dot' }).shape).toBe('dot');
    expect(markSymbol({ colour: 'orange', shape: 'circle' })).toEqual({ shape: 'circle', colour: '#f07f13' });
  });
  it('a route without a mark has no symbol; an unknown shape becomes a dot; an unknown colour gets the neutral colour', () => {
    expect(markSymbol(undefined).shape).toBe('none');
    expect(markSymbol({ colour: 'red', shape: 'wolfshook' }).shape).toBe('dot');
    expect(markSymbol({ colour: 'pink', shape: 'dot' }).colour).toBe('#6b4e9b');
    expect(markText(undefined)).toBe('fără marcaj');
    expect(markText({ colour: 'red', shape: 'cross' })).toBe('cruce, roșu');
  });
  it('draws an SVG with the colour of the table only', () => {
    const svg = markSvg(markSymbol({ colour: 'red"><script>', shape: 'cross' }));
    expect(svg).not.toContain('script');
    expect(svg).toContain('<svg');
  });
});

describe('route card and colours', () => {
  it('colours a piste by the European code', () => {
    expect(pisteColour('easy')).toBe(pisteColour('novice'));
    expect(pisteColour('advanced')).toBe(pisteColour('freeride'));
    expect(new Set([pisteColour('easy'), pisteColour('intermediate'), pisteColour('advanced'), pisteColour(null)]).size).toBe(4);
  });
  it('shows the full length only when it differs, and heights without a thousands separator', () => {
    const hike: Route = { kind: 'hiking', len_m: 6435, len_full_m: 6435, min_m: 1015, max_m: 1779, climb_m: 806, descent_m: 44, lines: [1] };
    const rows = Object.fromEntries(routeRows(hike).map((r) => [r.label, r.value]));
    expect(rows['Lungime']).toBe('6,44 km');
    expect(rows['Punctul cel mai înalt']).toBe('1779 m');
    expect(rows['Urcare']).toBe('806 m');
    const part = Object.fromEntries(routeRows({ ...hike, len_m: 2540, len_full_m: 4136 }).map((r) => [r.label, r.value]));
    expect(part['Lungime']).toBe('2,54 km în zonă, 4,14 km în total');
    expect(formatMetres(1234.4)).toBe('1234 m');
  });
  it('a lift shows its kind and rise, a piste its difficulty', () => {
    const lift = Object.fromEntries(routeRows({ kind: 'lift', lift: 'gondola', len_m: 2069, rise_m: 654, lines: [1] }).map((r) => [r.label, r.value]));
    expect(lift['Tip']).toBe('telegondolă');
    expect(lift['Diferență de nivel']).toBe('654 m');
    expect(lift['Punctul cel mai jos']).toBeUndefined();
    const piste = Object.fromEntries(routeRows({ kind: 'piste', difficulty: 'advanced', len_m: 3960, min_m: 972, max_m: 1705, lines: [1] }).map((r) => [r.label, r.value]));
    expect(piste['Dificultate']).toBe('dificilă');
  });
  it('the legend lists each mark once, only for the layers that are on', () => {
    const routes: Record<string, Route> = {
      a: { kind: 'hiking', mark: { colour: 'red', shape: 'cross' }, len_m: 1, lines: [] },
      b: { kind: 'hiking', mark: { colour: 'red', shape: 'cross' }, len_m: 1, lines: [] },
      c: { kind: 'hiking', mark: { colour: 'blue', shape: 'dot' }, len_m: 1, lines: [] },
      d: { kind: 'piste', difficulty: 'easy', len_m: 1, lines: [] },
    };
    expect(legendMarks(routes, () => true)).toHaveLength(2);
    expect(legendMarks(routes, (r) => r.kind !== 'hiking')).toHaveLength(0);
    expect(legendMarks(routes, (_r, key) => key === 'c').map((k) => k.symbol.shape)).toEqual(['dot']);      // only the routes in the view
    expect(pisteLegend(routes, () => true)).toHaveLength(1);
    expect(pisteLegend(routes, (_r, key) => key !== 'd')).toHaveLength(0);
  });
});

describe('depth bias', () => {
  it('grows with the screen scale and stops at 40 m', () => {
    expect(depthBias(0)).toBe(6);
    expect(depthBias(0.5)).toBeLessThan(depthBias(5));
    expect(depthBias(100)).toBe(40);
  });
});

describe('elevation profile', () => {
  const line = (xyz: number[]): RouteLine => ({ kind: 'hiking', osm: 'way/1', xyz, len_m: 0, routes: [] });
  const lines = { '0': line([0, -10, 0, 100, 0, 0]), '1': line([200, 30, 0, 100, 0, 0]) };      // line 1 is stored from east to west
  const route = (chain?: [number, number][]): Route => ({ kind: 'hiking', len_m: 200, lines: [0, 1], ...(chain ? { chain } : {}) });
  it('has none without a chain', () => {
    expect(routeProfile(route(), lines, 1000)).toBeNull();
  });
  it('follows the chain order and direction and drops the joint vertex', () => {
    const p = routeProfile(route([[0, 0], [1, 1]]), lines, 1000)!;
    expect(p.dist).toEqual([0, 100, 200]);
    expect(p.ele).toEqual([990, 1000, 1030]);
    expect([p.min, p.max]).toEqual([990, 1030]);
    expect(p.pts[2]).toEqual([200, 30, 0]);
  });
  it('finds the vertex nearest to a position on the profile', () => {
    const p = routeProfile(route([[0, 0], [1, 1]]), lines, 1000)!;
    expect([profileIndexAt(p, 0), profileIndexAt(p, 0.2), profileIndexAt(p, 0.4), profileIndexAt(p, 1), profileIndexAt(p, 2)]).toEqual([0, 0, 1, 2, 2]);
  });
  it('draws the minimum and the maximum and the length', () => {
    const svg = profileSvg(routeProfile(route([[0, 0], [1, 1]]), lines, 1000)!);
    expect(svg).toContain('990 m');
    expect(svg).toContain('1030 m');
    expect(svg).toContain('200 m');
    expect(svg.startsWith('<svg')).toBe(true);
  });
});

describe('own tracks layer (link key k=1, filter by kind)', () => {
  const base = { town: 'p', bearing: 0, tilt: 40, zoom: 1, cx: 0, cz: 0, selected: null, overlay: 'none' as const };
  it('reads k=1 and writes it only when the layer is on', () => {
    expect(decodeHash('#t=a&k=1').tracks).toBe(true);
    expect(decodeHash('#t=a&k=0').tracks).toBeUndefined();
    expect(decodeHash('#t=a').tracks).toBeUndefined();
    expect(encodeHash(base)).not.toContain('k=');
    expect(encodeHash({ ...base, tracks: true })).toContain('k=1');
    expect(decodeHash(`#${encodeHash({ ...base, tracks: true, winter: true })}`)).toMatchObject({ tracks: true, winter: true });
  });
  it('draws few activities stronger and many lighter, within 0.1 and 0.5', () => {
    expect(trackOpacity(1)).toBe(0.5);
    expect(trackOpacity(5)).toBeCloseTo(0.49, 2);
    expect(trackOpacity(200)).toBe(0.1);
    expect(trackOpacity(0)).toBe(0.5);
    expect(trackOpacity(25)).toBeGreaterThan(trackOpacity(100));
  });
  it('lists the kinds that occur, in filter order, with their counts', () => {
    const t = (kind: TrackRec['kind']): TrackRec => ({ kind, year: 2025, xyz: [0, 0, 0, 1, 0, 0] });
    expect(trackKindsIn([t('run'), t('ride'), t('run'), t('other')]).map((k) => [k.key, k.n])).toEqual([['ride', 1], ['run', 2], ['other', 1]]);
    expect(trackKindsIn([])).toEqual([]);
  });
});
