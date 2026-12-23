// node edges.mjs (Node 22.13 or newer): writes viewer/src/mesh-lines.ts without its types to site/edges.js for the monument pages. Run it after a change of that file.
import { stripTypeScriptTypes } from 'module'; import fs from 'fs'; import { fileURLToPath } from 'url';
const at = p => fileURLToPath(new URL(p, import.meta.url)), js = stripTypeScriptTypes(fs.readFileSync(at('../../viewer/src/mesh-lines.ts'), 'utf8')).replace(/[ \t]+$/gm, '');
fs.writeFileSync(at('site/edges.js'), '// From viewer/src/mesh-lines.ts by edges.mjs. Do not edit.\n' + js);
