import { describe, expect, it } from 'vitest';
import { Vector3 } from 'three';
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

describe('area scene target', () => {
  it('puts the orbit target on the terrain under the view centre, also after a pan', () => {
    const slope = (x: number, _z: number): number => 1000 + 0.2 * x; // a hillside that rises to the east
    const cam = new TabletopCamera({ ...ext, minY: 0, maxY: 1500, groundAt: slope });
    cam.resize(1280, 800);
    for (const cx of [0, 100, -150, 300]) {
      cam.set({ cx, cz: 0, bearing: 30, tilt: 40 });
      const ndc = new Vector3(cx, slope(cx, 0), 0).project(cam.camera);
      expect(ndc.x).toBeCloseTo(0, 6); // the ground point under the centre stays at the middle of the screen
      expect(ndc.y).toBeCloseTo(0, 6);
    }
  });
  it('keeps a fixed height without the callback', () => {
    const cam = new TabletopCamera({ ...ext, targetY: 100 });
    cam.resize(1280, 800);
    cam.set({ cx: 50, cz: 0, bearing: 0, tilt: 40 });
    expect(new Vector3(50, 100, 0).project(cam.camera).y).toBeCloseTo(0, 6);
    expect(new Vector3(50, 120, 0).project(cam.camera).y).not.toBeCloseTo(0, 2);
  });
});

describe('a rectangular scene (v2.38)', () => {
  it('limits the view centre to the width in x and to the depth in z', () => {
    const cam = new TabletopCamera({ ...ext, panHalf: 31500, panHalfZ: 9500 });
    cam.set({ cx: 99999, cz: 99999 });
    expect([cam.view.cx, cam.view.cz]).toEqual([31500, 9500]);
    cam.set({ cx: -99999, cz: -99999 });
    expect([cam.view.cx, cam.view.cz]).toEqual([-31500, -9500]);
  });

  it('keeps one limit for both axes when panHalfZ is absent', () => {
    const cam = new TabletopCamera(ext);
    cam.set({ cx: 5000, cz: -5000 });
    expect([cam.view.cx, cam.view.cz]).toEqual([325, -325]);
  });
});
