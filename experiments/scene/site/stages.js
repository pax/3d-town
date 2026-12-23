// One stage = one version of a monument, ready to draw into a part of the canvas. app.js owns the renderer, the camera and the page.
import * as T from 'three';
import { load } from '../biertan/scene-2.js';
import { surface } from './surface.js';
import { meshLines, lineMaterial } from '../monument-kit/edges.js';

export const LOOKS = [['', 'Normal'], ['mesh', 'Rețea'], ['clay', 'Lut']];
const PAPER = { sky: '#dfe6e4', sand: '#f0dfb8', paper: '#eedfbd', dark: '#2b211a' };
const rad = Math.PI / 180;
/** A point seen from the centre: azimuth from north, height angle, distance. */
export const polar = (az, el, d) => new T.Vector3(Math.sin(az * rad) * Math.cos(el * rad) * d, Math.sin(el * rad) * d, -Math.cos(az * rad) * Math.cos(el * rad) * d);

function base(v, { box = 150, near = 50, far = 700, bias = -0.0012, normalBias = 0.3, sun = 0xffeccc, power = 2.7, hemi = [0xe8f0f6, 0x8d8468, 1.65], el = 42, dist = 350 } = {}) {
  const S = new T.Scene(), L = new T.DirectionalLight(sun, power);
  L.castShadow = true;
  L.shadow.mapSize.set(4096, 4096);
  Object.assign(L.shadow.camera, { left: -box, right: box, top: box, bottom: -box, near, far });
  L.shadow.bias = bias;
  L.shadow.normalBias = normalBias;
  L.shadow.autoUpdate = false; // the shadow changes only with the sun and the model, not with the camera
  S.add(new T.HemisphereLight(...hemi), L);
  const st = { v, S, L, power, paper: PAPER[v.theme || 'sky'], near: 5, far: 6000, min: v.near || 40, max: 900, sun: null };
  st.setSun = (az, h = el) => { st.sun = az; L.position.copy(polar(az, h, dist)); L.shadow.needsUpdate = true; };
  st.changed = () => { L.shadow.needsUpdate = true; st.solids = null; };
  return st;
}

function sky(S) {
  S.fog = new T.Fog('#d5dfe0', 700, 2600);
  S.add(new T.Mesh(new T.SphereGeometry(2800, 32, 16), new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, fog: false,
    vertexShader: 'varying vec3 d;void main(){d=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: 'varying vec3 d;void main(){float h=normalize(d).y;vec3 c=mix(vec3(.835,.875,.878),vec3(.52,.69,.82),smoothstep(0.,.45,h));gl_FragColor=vec4(c,1.);}' })));
}

async function gltf(url, progress) {
  const [{ GLTFLoader }, { MeshoptDecoder }] = await Promise.all([import('../biertan/vendor/GLTFLoader.js'), import('../monument-kit/meshopt_decoder.module.js')]);
  return new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(url, progress);
}

const paintAll = (meshes, m) => { for (const x of meshes) if (!x.userData.own) x.material = m; };

const KINDS = {
  async plain(v, { progress }) {
    const st = base(v, { box: v.shadow });
    sky(st.S);
    paintAll(await load(st.S, { glb: v.glb, treesUrl: v.trees, progress }), surface());
    return st;
  },
  // the first Biertan model: plain colours, no surfaces and no landscape
  async first(v, { progress }) {
    const st = base(v, { box: 115, far: 500, bias: -0.0004, normalBias: 0.12, sun: 0xfff0d8, power: 2.6, hemi: [0xfff4e0, 0x8a7a5a, 1.7], dist: 250 });
    st.far = 3000;
    flat((await gltf(v.glb, progress)).scene, st.S);
    return st;
  },
  // a scan brings its own photo texture; it takes no light
  async scan(v, { progress }) {
    const st = base(v), g = await gltf(v.scan, progress);
    sky(st.S);
    g.scene.traverse((o) => { if (o.isMesh) { o.material.side = T.DoubleSide; o.castShadow = o.receiveShadow = true; if (o.material.map) o.material.map.anisotropy = 8; } });
    if (v.scale) g.scene.scale.setScalar(v.scale);
    st.S.add(g.scene);
    return st;
  },
  async 'cetatuia-scan'(v, { R, progress, redraw, small }) {
    const st = base(v, { box: 110 }), at = '../cetatuia-brasov/', mat = surface();
    st.min = 30;
    sky(st.S);
    const [own, { scan }] = await Promise.all([import('../cetatuia-brasov/scene.js'), import('../cetatuia-brasov/scan.js')]);
    const [m, s] = await Promise.all([own.load(st.S, { glb: at + 'around-2.glb', trees: at + 'trees-2.json', leaf: small ? 75 : 130 }), scan(R, { mobile: small, progress: (n) => progress({ loaded: n }), change: redraw })]);
    paintAll(m, mat);
    st.S.add(s);
    let light;
    st.extra = { name: 'Model ușor', caption: 'Modelul ușor pentru scena orașului: 9.000 de triunghiuri, potrivit pe scanare.', on: false, async toggle() {
      if (!light) {
        light = new T.Group();
        paintAll(await own.load(light, { glb: at + 'cetatuia-light.glb', trees: false, hide: ['flag', 'flag_cloth'] }), mat);
        st.S.add(light);
        light.visible = false;
      }
      this.on = light.visible = !light.visible;
      s.visible = !this.on;
      st.changed();
    } };
    return st;
  },
  drawn: (v, o) => penStage(v, o, './drawn.js', { box: 110, far: 500, el: 38, dist: 250 }, (S) => load(S, { glb: '../biertan/biertan-2.glb', trees: false, hide: ['village', 'landscape', 'roads'], progress: o.progress })),
  'drawn-1': (v, o) => penStage(v, o, './drawn-1.js', { box: 110, far: 500, bias: -0.0004, normalBias: 0.12, el: 38, dist: 250 }, async (S) => flat((await gltf('../biertan/biertan.glb', o.progress)).scene, S)),
  painted: (v, o) => penStage(v, o, './painted.js', { el: 36 }, (S) => load(S, { glb: '../biertan/biertan-2.glb', treesUrl: '../biertan/trees-2.json', life: true, progress: o.progress })),
};

function flat(scene, S) {
  const out = [];
  scene.traverse((m) => {
    if (!m.isMesh) return;
    m.geometry = m.geometry.index ? m.geometry.toNonIndexed() : m.geometry;
    m.geometry.computeVertexNormals();
    m.material = new T.MeshLambertMaterial({ vertexColors: true });
    m.castShadow = m.name != 'ground';
    m.receiveShadow = true;
    out.push(m);
  });
  S.add(scene);
  return out;
}

/** A drawn version: the colours, then the contours, then the sheet of paper that joins them. */
async function penStage(v, { R }, file, light, fill) {
  const st = base(v, { ...light, sun: 0xffffff, power: 1 }), { pen } = await import(file), p = pen(), U = p.U, meshes = await fill(st.S);
  Object.assign(st, { near: 20, far: U.f.value, max: 800, wide: 1.3, meshes, pen: p });
  p.paint.customProgramCacheKey = () => 'pen ' + v.kind; // the pens differ only in their texts: without a key three.js takes them for one program
  paintAll(meshes, p.paint);
  st.drawPen = (C, target, rect, lines) => {
    const pr = R.getPixelRatio(), w = Math.round(rect.w * pr), h = Math.round(rect.h * pr);
    if (p.A.width != w || p.A.height != h) { p.A.setSize(w, h); p.B.setSize(w, h); }
    U.r.value.set(w, h);
    U.pr.value = pr;
    U.sc.value = Math.min(1, Math.max(0.4, rect.h / (2 * Math.tan(C.fov * Math.PI / 360) * C.position.distanceTo(target)) / 6.5)); // the pen follows the scale: full width from 6.5 px a metre
    if (U.iP) { U.iP.value = C.projectionMatrixInverse; U.iV.value = C.matrixWorld; }
    R.setClearColor(0, 0);
    paintAll(meshes, p.paint);
    R.setRenderTarget(p.A);
    R.render(st.S, C);
    for (const l of lines) l.visible = false;
    paintAll(meshes, p.idm);
    R.setRenderTarget(p.B);
    R.render(st.S, C);
    paintAll(meshes, p.paint);
    R.setRenderTarget(null);
    R.render(p.QS, p.QC);
  };
  return st;
}

// ---- looks: the same model with its triangles drawn, or in one pale tone
const line = lineMaterial(), fine = lineMaterial(undefined, 0.55, [1.2, 8]), clays = new Map();
function clay(own, water) { // cut-out leaves keep their shape
  const key = own.alphaTest ? own : water;
  let m = clays.get(key);
  if (!m) {
    m = new T.MeshLambertMaterial({ side: T.DoubleSide, flatShading: !own.alphaTest, map: own.alphaTest ? own.map : null, alphaTest: own.alphaTest });
    const c = new T.Color(water ? '#bccbd0' : '#e6dfd2').toArray().map((x) => x.toFixed(4));
    m.onBeforeCompile = (s) => { s.fragmentShader = s.fragmentShader.replace('#include <alphatest_fragment>', `#include <alphatest_fragment>\ndiffuseColor.rgb=vec3(${c});`); };
    m.customProgramCacheKey = () => 'clay' + water;
    clays.set(key, m);
  }
  return m;
}
const solids = (st) => {
  if (!st.solids) {
    st.solids = [];
    st.S.traverse((o) => { if (o.isMesh && o.name != 'mesh-lines' && (!o.material.isShaderMaterial || st.pen)) { o.userData.plain ||= o.material; st.solids.push(o); } });
  }
  return st.solids;
};
const paneHeight = { px: 1 };
/** Make the lines of a stage, once, one mesh at a time, so that the page stays alive. */
export async function makeLines(st, redraw) {
  for (const o of [...solids(st)]) {
    if (o.isInstancedMesh || o.userData.lines || st.gone) continue;
    await new Promise((r) => setTimeout(r));
    if (st.gone || o.userData.lines) continue;
    st.S.updateMatrixWorld(true);
    const l = meshLines(o, o.geometry.attributes.position.count > 1e5 && o.geometry.index ? fine : line, { crease: false, scale: new T.Vector3().setFromMatrixColumn(o.matrixWorld, 0).length(), weld: 0.002 });
    const own = l.onBeforeRender; // the lines measure the canvas; here a pane can be a part of it
    l.onBeforeRender = (r, s, c) => own({ domElement: { height: paneHeight.px }, getPixelRatio: () => r.getPixelRatio() }, s, c);
    l.visible = false;
    o.userData.lines = l;
    o.add(l);
    redraw();
  }
  st.lined = true;
}

/** Draw a stage into `rect` (CSS pixels, y from the bottom of the canvas). */
export function drawStage(R, st, look, C, target, rect) {
  C.near = st.near;
  C.far = st.far;
  C.aspect = rect.w / rect.h;
  C.updateProjectionMatrix();
  C.updateMatrixWorld();
  paneHeight.px = rect.h * R.getPixelRatio();
  R.setViewport(rect.x, rect.y, rect.w, rect.h);
  R.setScissor(rect.x, rect.y, rect.w, rect.h);
  R.setScissorTest(true);
  const lines = [];
  for (const o of solids(st)) {
    const l = o.userData.lines;
    if (l) { l.visible = !!look; lines.push(l); }
    if (look == 'clay') o.material = clay(o.userData.plain, /^(sea|water|river)$/.test(o.name));
    else o.material = o.userData.plain;
  }
  st.L.intensity = look == 'clay' ? 2.7 : st.power;
  if (st.pen && look != 'clay') return st.drawPen(C, target, rect, lines);
  R.setClearColor(st.paper, 1);
  R.setRenderTarget(null);
  R.render(st.S, C);
}

export async function makeStage(v, o) {
  const st = await KINDS[v.kind](v, o);
  st.wide ||= 1.25;
  st.setSun(v.presets[0][1].sun, v.presets[0][1].sh);
  if (st.pen) o.R.setRenderTarget(st.pen.A); // the programs depend on the target
  const wait = o.R.compileAsync(st.S, o.C);
  o.R.setRenderTarget(null);
  await wait;
  return st;
}

export function freeStage(st) {
  st.gone = true;
  st.S.traverse((o) => {
    o.geometry?.dispose();
    const m = o.userData.plain || o.material;
    if (!m || o.name == 'mesh-lines') return;
    clays.get(m)?.dispose();
    clays.delete(m);
    m.map?.dispose();
    m.dispose();
  });
  st.L.shadow.dispose();
  if (st.pen) for (const x of [st.pen.A, st.pen.B, st.pen.paint, st.pen.idm, st.pen.quad.geometry, st.pen.quad.material]) x.dispose();
}
