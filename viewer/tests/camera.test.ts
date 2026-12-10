import { describe, expect, it } from 'vitest';
import { TabletopCamera } from '../src/camera';

const ext = { panHalf: 325, sizeM: 500, minY: 0, maxY: 40, radius: 400 };

describe('portrait framing', () => {
  it('fits the detailed square to the shorter side (width) at zoom 1', () => {
    const cam = new TabletopCamera(ext);
    cam.resize(390, 844);
    expect((cam.camera.right - cam.camera.left) / ext.sizeM).toBeCloseTo(1.04, 2);
  });
  it('keeps the landscape framing', () => {
    const cam = new TabletopCamera(ext);
    cam.resize(1280, 800);
    expect((cam.camera.top - cam.camera.bottom) / ext.sizeM).toBeCloseTo(1.2, 2);
  });
});
