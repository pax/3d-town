// Step 2 of the friends layer (brief 108, scene contract v2.44): compress and encrypt the plain files of `python -m pipeline friends`.
//   node scripts/friends-pack.mjs --plain <private folder> --key <private key file> [--out public/friends] [--new-key]
// Output for each scene: <out>/<id>.bin = "F3DT", version 1, 12 random bytes (IV), AES-256-GCM of the gzip JSON with the tag.
// The scene id is additional authenticated data. The key is one line of base64url in the key file (mode 600). This script never prints it.
import { createCipheriv, randomBytes } from 'node:crypto';
import { chmodSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';
import { gzipSync } from 'node:zlib';

export const SCENES = ['brasov-mtb', 'poiana-brasov', 'mamaia', 'piatra-craiului', 'bucegi', 'bucegi-sud', 'bucegi-nord', 'fagaras-mountains'];

/** The encrypted file of one scene. `key`: 32 bytes. */
export function pack(json, key, scene) {
  const iv = randomBytes(12);
  const c = createCipheriv('aes-256-gcm', key, iv);
  c.setAAD(Buffer.from(scene, 'utf8'));
  return Buffer.concat([Buffer.from('F3DT'), Buffer.from([1]), iv, c.update(gzipSync(json, { level: 9 })), c.final(), c.getAuthTag()]);
}

const inGit = (p) => {
  for (let d = resolve(p); ; d = dirname(d)) {
    if (existsSync(join(d, '.git'))) return true;
    if (d === dirname(d)) return false;
  }
};

/** Read the key of `file`, or make a new one when it is missing or `fresh` is set. */
export function keyOf(file, fresh = false) {
  if (inGit(file)) throw new Error(`${file} is inside a git repository. Keep the key outside the repository.`);
  if (fresh || !existsSync(file)) {
    mkdirSync(dirname(resolve(file)), { recursive: true });
    writeFileSync(file, `${randomBytes(32).toString('base64url')}\n`, { mode: 0o600 });
    chmodSync(file, 0o600); // the mode of an existing file does not change on write
  }
  const key = Buffer.from(readFileSync(file, 'utf8').trim(), 'base64url');
  if (key.length !== 32) throw new Error(`${file}: not a key of 32 bytes`);
  return key;
}

/** Pack every plain file of `plain` into `out`. A .bin of a scene without a plain file is removed: it could hold an old key. */
export function packFolder(plain, keyFile, out, fresh = false) {
  if (inGit(plain)) throw new Error(`${plain} is inside a git repository. Keep the plain files outside the repository.`);
  const names = readdirSync(plain).filter((n) => n.endsWith('.json')).sort();
  if (!names.length) throw new Error(`${plain}: no plain file`);
  const files = names.map((n) => {
    const scene = n.slice(0, -5);
    if (!SCENES.includes(scene)) throw new Error(`${n}: not a scene of the friends layer (${SCENES.join(', ')})`);
    const json = readFileSync(join(plain, n));
    const data = JSON.parse(json.toString('utf8'));
    if (data.schema !== 1 || !Array.isArray(data.segments)) throw new Error(`${n}: not a plain friends file`);
    return { scene, json };
  });
  const key = keyOf(keyFile, fresh);
  mkdirSync(out, { recursive: true });
  for (const n of readdirSync(out)) if (n.endsWith('.bin')) rmSync(join(out, n));
  return files.map(({ scene, json }) => {
    const bin = pack(json, key, scene);
    writeFileSync(join(out, `${scene}.bin`), bin);
    return { scene, bytes: bin.length };
  });
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  const { values: a } = parseArgs({ options: { plain: { type: 'string' }, key: { type: 'string' }, out: { type: 'string' }, 'new-key': { type: 'boolean' } } });
  if (!a.plain || !a.key) {
    console.error('Usage: node scripts/friends-pack.mjs --plain <folder> --key <file> [--out <folder>] [--new-key]');
    process.exit(2);
  }
  const out = a.out ?? join(dirname(fileURLToPath(import.meta.url)), '..', 'public', 'friends');
  for (const f of packFolder(a.plain, a.key, out, a['new-key'])) console.log(`${f.scene}.bin ${f.bytes} bytes`);
  console.log(`key file: ${a.key}`);
}
