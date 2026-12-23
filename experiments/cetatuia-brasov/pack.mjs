// Reduces and compresses the placed scan: node pack.mjs <work folder> [triangles]. Writes site/scan.bin: a JSON head, then the meshopt streams.
// Position 16 bit in the box of the scan (2 mm), normal 8 bit octahedral, texture coordinate 16 bit, distance to the edge 8 bit.
import fs from 'fs';
const L = '/Users/pax/xdev/l/3d-town/viewer/node_modules/.pnpm/meshoptimizer@1.1.1/node_modules/meshoptimizer/';
const { MeshoptSimplifier: S } = await import(L + 'meshopt_simplifier.js'), { MeshoptEncoder: E } = await import(L + 'meshopt_encoder.js'); await S.ready; await E.ready;
const W = process.argv[2], want = +(process.argv[3] || 700000), rd = (f, T) => { const b = fs.readFileSync(W + '/d.' + f); return new T(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)); };
const P = rd('pos', Float32Array), U = rd('uv', Float32Array), N = rd('nor', Float32Array), R = rd('rim', Float32Array), I = rd('idx', Uint32Array), n = P.length / 3;
const A = new Float32Array(n * 5); for (let i = 0; i < n; i++) A.set([N[i * 3], N[i * 3 + 1], N[i * 3 + 2], U[i * 2], U[i * 2 + 1]], i * 5);
const [J, err] = S.simplifyWithAttributes(I, P, 3, A, 5, [.12, .12, .12, 6, 6], null, want * 3, 1, ['Permissive'].slice(1)); console.log('triangles', I.length / 3, '->', J.length / 3, 'error m', (err * S.getScale(P, 3)).toFixed(3));
const [map, m] = E.reorderMesh(J, true, true), lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (const i of J) void i;
const old = new Int32Array(m).fill(-1); for (let i = 0; i < n; i++) if (map[i] !== 0xffffffff) old[map[i]] = i;
for (let j = 0; j < m; j++) for (let k = 0; k < 3; k++) { const x = P[old[j] * 3 + k]; lo[k] = Math.min(lo[k], x); hi[k] = Math.max(hi[k], x); }
const s = Math.max(...hi.map((h, k) => h - lo[k])) / 65535, pos = new Uint16Array(m * 4), uv = new Uint16Array(m * 2), nr = new Int8Array(m * 4);
for (let j = 0; j < m; j++) { const i = old[j]; for (let k = 0; k < 3; k++) pos[j * 4 + k] = Math.round((P[i * 3 + k] - lo[k]) / s); uv[j * 2] = Math.round(U[i * 2] * 65535); uv[j * 2 + 1] = Math.round(U[i * 2 + 1] * 65535); for (let k = 0; k < 3; k++) nr[j * 4 + k] = Math.round(N[i * 3 + k] * 127); nr[j * 4 + 3] = Math.round(Math.min(R[i], 12) / 12 * 127); }
const b = a => new Uint8Array(a.buffer), streams = [E.encodeVertexBuffer(b(pos), m, 8), E.encodeVertexBuffer(b(uv), m, 4), E.encodeVertexBuffer(b(nr), m, 4), E.encodeIndexBuffer(b(J), J.length, 4)];
let head = JSON.stringify({ points: m, indices: J.length, lo, scale: s, bytes: streams.map(x => x.length) }); head += ' '.repeat((4 - head.length % 4) % 4); const h = Buffer.alloc(4); h.writeUInt32LE(head.length);
fs.writeFileSync(new URL('site/scan.bin', import.meta.url), Buffer.concat([h, Buffer.from(head), ...streams])); console.log('points', m, 'MB', (fs.statSync(new URL('site/scan.bin', import.meta.url)).size / 1e6).toFixed(2), streams.map(x => x.length));
