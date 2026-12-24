import { beforeEach, describe, expect, it, vi } from 'vitest';
import { keepPrefs, openingState, readPrefs } from '../src/prefs';

describe('view settings', () => {
  beforeEach(() => {
    const m = new Map<string, string>();
    vi.stubGlobal('localStorage', { getItem: (k: string) => m.get(k) ?? null, setItem: (k: string, v: string) => void m.set(k, v) });
  });
  it('opens the photo at 66 % and saturation 66 %, also over the layers of a scene', () => {
    expect(openingState('#t=x', undefined, true, {})).toMatchObject({ ortho: true, fx: { ortho: 66, orthoSat: 66 } });
    expect(openingState('#t=x', ['ortho:70', 'orthosat:35', 'relief:0'], true, {})).toMatchObject({ ortho: true, fx: { ortho: 66, orthoSat: 66, relief: 0 } });
    expect(openingState('#t=x', undefined, false, {}).ortho).toBeUndefined();
    expect(openingState('#t=x', undefined, false, {}).look).toBe('mesh');
    expect(openingState('#t=x', undefined, false, { look: 'normal' }).look).toBe('normal');
  });
  it('a link with l= wins over the settings, also when it is empty', () => {
    const p = { ortho: true, look: 'clay' as const };
    expect(openingState('#t=x&l=', undefined, true, p).ortho).toBeUndefined();
    expect(openingState('#t=x&l=', undefined, true, p).look).toBeUndefined();
    expect(openingState('#t=x&l=ortho:20', undefined, true, p).fx).toEqual({ ortho: 20 });
  });
  it('the settings go to the next town; a scene without a setting does not remove it', () => {
    keepPrefs({ ortho: false, look: 'mesh', fx: { ortho: 40, orthoSat: 10 } });
    keepPrefs({ look: 'clay', winter: true });
    expect(openingState('#t=y&b=20', undefined, true, readPrefs())).toMatchObject({ ortho: false, look: 'clay', winter: true, fx: { ortho: 40, orthoSat: 10 } });
  });
  it('broken storage gives the start values', () => {
    localStorage.setItem('ro3d-view', '{');
    expect(readPrefs()).toEqual({});
  });
});
