import { describe, expect, it } from 'vitest';
import { matches } from '../src/atlas';
import { words } from '../src/search';

describe('place filter', () => {
  const m = (q: string, text: string): boolean => matches(words(q), text);
  it('reads without diacritics, at the start of words, and an empty query shows all', () => {
    expect(m('brasov', 'Brașov')).toBe(true);
    expect(m('BRAȘ', 'Brașov')).toBe(true);
    expect(m('port', 'Constanța cu Portul')).toBe(true);
    expect(m('asov', 'Brașov')).toBe(false);
    expect(m('cet fag', 'Cetatea Făgăraș')).toBe(true);
    expect(m('  ', 'Brașov')).toBe(true);
  });
});
