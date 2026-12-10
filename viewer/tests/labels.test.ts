import { describe, expect, it } from 'vitest';
import { ROOFS, roofLabel } from '../src/labels';

describe('roofLabel', () => {
  it('maps every contract value to a Romanian label', () => {
    for (const k of ['skeleton', 'skeleton_cut', 'skeleton_single', 'gabled_fallback', 'flat', 'landmark', 'gabled', 'hipped', 'pyramidal', 'skillion', 'mansard']) {
      expect(roofLabel(k)).toBe(ROOFS[k]);
      expect(roofLabel(k)).not.toBe(k);
    }
  });
  it('shows unknown values as written and handles missing values', () => {
    expect(roofLabel('butterfly')).toBe('butterfly');
    expect(roofLabel('constructor')).toBe('constructor');
    expect(roofLabel(undefined)).toBeNull();
  });
});
