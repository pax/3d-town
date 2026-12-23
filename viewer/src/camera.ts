import { MathUtils, OrthographicCamera, Vector3 } from 'three';
import { TILT_MAX, TILT_MIN, ZOOM_MAX, ZOOM_MIN_DEFAULT, wrapDeg } from './hash';

export interface CameraView {
  bearing: number;
  tilt: number;
  zoom: number;
  cx: number;
  cz: number;
}

/** A ground box: x0, z0, x1, z1. */
export type Box = [number, number, number, number];

export interface SceneExtent {
  /** Brief 117: boxes of joined neighbours. The view centre may also reach these. */
  extra?: Box[];
  /** Half-size of the area the view centre may reach (metres): in x, and in z too unless `panHalfZ` is set (a rectangular scene, v2.38). */
  panHalf: number;
  panHalfZ?: number;
  /** Size in metres that sets the zoom 1.0 framing: the scene side, or the tile side of a tiled scene. */
  sizeM: number;
  /** The lowest zoom. Default 0.5; a tiled scene sets a lower one so that the whole scene fits. */
  zoomMin?: number;
  /** Height of the point the camera looks at. Default: the middle of minY and maxY. A scene with high hills sets the height of the town. */
  targetY?: number;
  /** Height of the ground under a point (scene x, z). When set, the camera target follows the terrain under the view centre (an area scene: the relief is 1,000 m). */
  groundAt?: (x: number, z: number) => number;
  /** Lowest and highest scene y. */
  minY: number;
  maxY: number;
  /** Radius of the scene bounding sphere. */
  radius: number;
}

const rad = MathUtils.degToRad;

/** Half of the short screen side, as a fraction of `size_m`, in portrait at zoom 1. */
export const PORTRAIT_FIT = 0.52;

/** Glide speed cap in pixels per millisecond: with tau = 120 ms the glide travels at most 300 px. */
const MAX_FLING_SPEED = 2.5;

/**
 * Orthographic tabletop camera. The view is `bearing` (0 = looking north, north up on screen),
 * `tilt` (degrees above the horizon), `zoom` and a ground centre (cx, cz).
 * The camera sits far outside the scene on a sphere, so it can never enter the ground.
 */
export class TabletopCamera {
  readonly camera = new OrthographicCamera(-1, 1, 1, -1, 1, 5000);
  view: CameraView = { bearing: 0, tilt: 50, zoom: 1, cx: 0, cz: 0 };
  width = 1;
  height = 1;
  onChange: () => void = () => {};
  private anim = 0;
  private fling = 0;

  constructor(private ext: SceneExtent) {
    this.apply();
  }

  /** Ground distance covered by one screen pixel across the screen width/height axes. */
  private halfExtents(): { halfW: number; halfH: number } {
    const aspect = this.width / this.height;
    // Landscape: the short side (height) spans 1.2 x size_m, and tilt stretches the ground depth.
    // Portrait: the short side (width) spans 1.04 x size_m at zoom 1, so the detailed square fills the screen width.
    const fit = aspect >= 1 ? 0.6 : PORTRAIT_FIT;
    const halfShort = (fit * this.ext.sizeM) / this.view.zoom;
    return aspect >= 1 ? { halfW: halfShort * aspect, halfH: halfShort } : { halfW: halfShort, halfH: halfShort / aspect };
  }

  /** Metres of ground along the screen-right axis for one pixel. */
  metresPerPixel(): number {
    return (2 * this.halfExtents().halfH) / this.height;
  }

  resize(w: number, h: number): void {
    this.width = Math.max(1, w);
    this.height = Math.max(1, h);
    this.apply();
  }

  private clamp(v: CameraView): CameraView {
    const p = this.ext.panHalf;
    const pz = this.ext.panHalfZ ?? p;
    let cx = MathUtils.clamp(v.cx, -p, p);
    let cz = MathUtils.clamp(v.cz, -pz, pz);
    for (const [x0, z0, x1, z1] of this.ext.extra ?? []) {
      const x = MathUtils.clamp(v.cx, x0, x1);
      const z = MathUtils.clamp(v.cz, z0, z1);
      if (Math.hypot(x - v.cx, z - v.cz) < Math.hypot(cx - v.cx, cz - v.cz)) [cx, cz] = [x, z];
    }
    return {
      bearing: wrapDeg(v.bearing),
      tilt: MathUtils.clamp(v.tilt, TILT_MIN, TILT_MAX),
      zoom: MathUtils.clamp(v.zoom, this.ext.zoomMin ?? ZOOM_MIN_DEFAULT, ZOOM_MAX),
      cx,
      cz,
    };
  }

  set(v: Partial<CameraView>): void {
    this.view = this.clamp({ ...this.view, ...v });
    this.apply();
    this.onChange();
  }

  private apply(): void {
    const { bearing, tilt, zoom, cx, cz } = this.view;
    const { halfW, halfH } = this.halfExtents();
    const cam = this.camera;
    cam.left = -halfW;
    cam.right = halfW;
    cam.top = halfH;
    cam.bottom = -halfH;
    const e = this.ext;
    const ty = e.groundAt ? e.groundAt(cx, cz) : (e.targetY ?? (e.minY + e.maxY) / 2);
    // The camera must be above the highest point at the lowest tilt, and outside the scene sphere.
    const lowestSin = Math.sin(rad(TILT_MIN));
    const dist = Math.max(e.radius * 2.5, (e.maxY - ty + 30) / lowestSin);
    const b = rad(bearing);
    const t = rad(tilt);
    const fwd = new Vector3(Math.sin(b), 0, -Math.cos(b)); // ground direction the camera looks toward
    const pos = new Vector3(cx, ty, cz).addScaledVector(fwd, -dist * Math.cos(t));
    pos.y += dist * Math.sin(t);
    cam.position.copy(pos);
    cam.up.set(0, 1, 0);
    cam.lookAt(cx, ty, cz);
    cam.near = 1;
    cam.far = dist + e.radius * 2 + 100;
    cam.zoom = 1; // zoom is folded into the frustum size above
    void zoom;
    cam.updateProjectionMatrix();
    cam.updateMatrixWorld(true);
  }

  /** Move the view centre by a screen-space drag (pixels). The ground follows the finger. */
  panByPixels(dx: number, dy: number): void {
    const mpp = this.metresPerPixel();
    const b = rad(this.view.bearing);
    const right = [Math.cos(b), Math.sin(b)];
    const fwd = [Math.sin(b), -Math.cos(b)];
    const fy = (dy * mpp) / Math.sin(rad(this.view.tilt));
    this.set({
      cx: this.view.cx - right[0]! * dx * mpp + fwd[0]! * fy,
      cz: this.view.cz - right[1]! * dx * mpp + fwd[1]! * fy,
    });
  }

  /** Rotate by a screen-space drag (pixels): horizontal changes the bearing, vertical the tilt. */
  rotateByPixels(dx: number, dy: number): void {
    this.set({ bearing: this.view.bearing + dx * 0.35, tilt: this.view.tilt + dy * 0.25 });
  }

  /**
   * Glide on after a drag ends. `vx` and `vy` are in pixels per millisecond. The speed decays with time constant
   * `tau` (ms), so the glide is short. The loop runs only while the speed is above `minSpeed`, then it stops.
   */
  startInertia(mode: 'pan' | 'rotate', vx: number, vy: number, tau = 120, minSpeed = 0.03): void {
    cancelAnimationFrame(this.fling);
    const speed = Math.hypot(vx, vy);
    if (speed > MAX_FLING_SPEED) {
      vx *= MAX_FLING_SPEED / speed;
      vy *= MAX_FLING_SPEED / speed;
    }
    if (Math.hypot(vx, vy) < minSpeed) return;
    let last = performance.now();
    const step = (now: number): void => {
      const dt = Math.min(50, now - last);
      last = now;
      const decay = Math.exp(-dt / tau);
      // Integral of v * exp(-t / tau) over dt: moves exactly as far as continuous damping would.
      const dist = tau * (1 - decay);
      if (mode === 'pan') this.panByPixels(vx * dist, vy * dist);
      else this.rotateByPixels(vx * dist, vy * dist);
      vx *= decay;
      vy *= decay;
      this.fling = Math.hypot(vx, vy) >= minSpeed ? requestAnimationFrame(step) : 0;
    };
    this.fling = requestAnimationFrame(step);
  }

  /** Move by a screen-direction step in metres (keyboard). `fwd` and `right` are -1, 0 or 1. */
  panByMetres(right: number, fwd: number): void {
    const b = rad(this.view.bearing);
    this.set({
      cx: this.view.cx + Math.cos(b) * right + Math.sin(b) * fwd,
      cz: this.view.cz + Math.sin(b) * right - Math.cos(b) * fwd,
    });
  }

  /** Ground point (x, z) under a screen position given as pixels from the top-left. */
  groundAt(px: number, py: number): [number, number] {
    const mpp = this.metresPerPixel();
    const dx = px - this.width / 2;
    const dy = py - this.height / 2;
    const b = rad(this.view.bearing);
    const fy = (-dy * mpp) / Math.sin(rad(this.view.tilt));
    return [
      this.view.cx + Math.cos(b) * dx * mpp + Math.sin(b) * fy,
      this.view.cz + Math.sin(b) * dx * mpp - Math.cos(b) * fy,
    ];
  }

  /** Zoom by a factor and keep the ground point under (px, py) fixed on screen. */
  zoomAt(factor: number, px = this.width / 2, py = this.height / 2): void {
    const before = this.groundAt(px, py);
    const zoom = MathUtils.clamp(this.view.zoom * factor, this.ext.zoomMin ?? ZOOM_MIN_DEFAULT, ZOOM_MAX);
    this.view = { ...this.view, zoom };
    this.apply();
    const after = this.groundAt(px, py);
    this.set({ cx: this.view.cx + before[0] - after[0], cz: this.view.cz + before[1] - after[1] });
  }

  /** Ease to a view in `ms` milliseconds. The bearing takes the short way round. */
  animateTo(target: Partial<CameraView>, ms = 450): void {
    this.stopAnimation();
    const from = { ...this.view };
    const to = this.clamp({ ...from, ...target });
    let dBearing = ((to.bearing - from.bearing + 540) % 360) - 180;
    if (target.bearing === undefined) dBearing = 0;
    const t0 = performance.now();
    const step = (now: number): void => {
      const k = Math.min(1, (now - t0) / ms);
      const e = k < 0.5 ? 2 * k * k : 1 - (-2 * k + 2) ** 2 / 2;
      this.set({
        bearing: from.bearing + dBearing * e,
        tilt: from.tilt + (to.tilt - from.tilt) * e,
        zoom: from.zoom * (to.zoom / from.zoom) ** e,
        cx: from.cx + (to.cx - from.cx) * e,
        cz: from.cz + (to.cz - from.cz) * e,
      });
      this.anim = k < 1 ? requestAnimationFrame(step) : 0;
    };
    this.anim = requestAnimationFrame(step);
  }

  stopAnimation(): void {
    cancelAnimationFrame(this.anim);
    cancelAnimationFrame(this.fling);
    this.anim = 0;
    this.fling = 0;
  }

  /** An animation or a glide is running: the next frame will move the view. */
  get moving(): boolean {
    return this.anim !== 0 || this.fling !== 0;
  }
}
