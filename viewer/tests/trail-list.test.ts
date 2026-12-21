import { describe, expect, it } from 'vitest';
import { sourceUrl, type Route } from '../src/routes';
import { trailRows } from '../src/trail-list';

const t = (name: string, o: Partial<Route> = {}): Route => ({ kind: 'bike', name, len_m: 100, lines: [], ...o });
const routes: Record<string, Route> = {
  a: t('Țimăn', { difficulty: 'intermediate', len_m: 300, climb_m: 5 }),
  b: t('Crucuri', { difficulty: 'advanced', len_m: 200 }),
  c: t('Iepure', { len_m: 50, climb_m: 90 }),
  d: { kind: 'hiking', name: 'Marcaj', len_m: 1, lines: [] },
};
const keys = (...a: Parameters<typeof trailRows> extends [unknown, ...infer R] ? R : never): string => trailRows(routes, ...a).map((x) => x.key).join('');

describe('trail table', () => {
  it('lists bike trails only and sorts by name', () => expect(keys('', 'name', 1)).toBe('bca'));
  it('sorts numbers both ways, with a missing value last', () => {
    expect(keys('', 'len_m', -1)).toBe('abc');
    expect(keys('', 'climb_m', 1)).toBe('acb');
    expect(keys('', 'climb_m', -1)).toBe('cab');
  });
  it('keeps only the trails in view when a set is given', () => expect(trailRows(routes, '', 'name', 1, new Set(['a', 'd'])).map((x) => x.key)).toEqual(['a']));
  it('sorts by grade, not by the letters of the grade', () => expect(keys('', 'difficulty', 1)).toBe('abc'));
  it('filters by name without accents and by grade', () => {
    expect(keys('timan', 'name', 1)).toBe('a');
    expect(keys('dificila', 'name', 1)).toBe('b');
  });
  it('accepts only a Trailforks trail address', () => {
    expect(sourceUrl(t('x', { url: 'https://www.trailforks.com/trails/im-n/' }))).toBe('https://www.trailforks.com/trails/im-n/');
    expect(sourceUrl(t('x', { url: 'https://www.trailforks.com/goto/trail/170564' }))).toBe('https://www.trailforks.com/goto/trail/170564');
    expect(sourceUrl(t('x', { url: 'javascript:alert(1)' }))).toBeNull();
  });
});
