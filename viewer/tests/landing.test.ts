import { describe, expect, it } from 'vitest';
import { factsLine } from '../src/landing';

describe('factsLine', () => {
  it('shows stats.selections when present, else stats.buildings', () => {
    expect(factsLine({ size_m: 500, stats: { buildings: 1077, selections: 310 } })).toContain('310 clădiri');
    expect(factsLine({ size_m: 500, stats: { buildings: 1077 } })).toContain('1.077 clădiri');
  });
});
