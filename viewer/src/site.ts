// Contract v2.72: `site.json` (what one site shows) and the extra layer files `extra/<set>/<town>.json`.
import type { LayerDef, LayerFeature } from './layers';

export interface Site {
  id?: string;
  /** Layer ids of a release that this site does not show. `photos` hides the historical photos. Not access control. */
  hide: ReadonlySet<string>;
  extra: { set: string; towns: string[] }[];
}

export interface ExtraFile { built: string; layers: LayerDef[] }

export const PUBLIC_SITE: Site = { hide: new Set(), extra: [] };

const SLUG = /^[a-z0-9][a-z0-9-]*$/;
const isObject = (x: unknown): x is Record<string, unknown> => typeof x === 'object' && x !== null && !Array.isArray(x);
const isSlug = (x: unknown): x is string => typeof x === 'string' && SLUG.test(x);
const list = (x: unknown): unknown[] => {
  if (x === undefined) return [];
  if (!Array.isArray(x)) throw new Error('a list is expected');
  return x;
};
const slugs = (x: unknown): string[] => list(x).map((v) => {
  if (!isSlug(v)) throw new Error(`not an id: ${JSON.stringify(v)}`);
  return v;
});

/** The `site.json` of this site. Throws on a file that is not valid; an unknown key is ignored. */
export function parseSite(json: unknown): Site {
  if (!isObject(json) || json.schema !== 1) throw new Error('schema 1 is expected');
  if (json.id !== undefined && !isSlug(json.id)) throw new Error('"id" is not an id');
  const layers = json.layers ?? {};
  if (!isObject(layers)) throw new Error('"layers" is not an object');
  const extra = list(layers.extra).map((e) => {
    if (!isObject(e) || !isSlug(e.set) || e.towns === undefined) throw new Error('an "extra" entry needs "set" and "towns"');
    return { set: e.set, towns: slugs(e.towns) };
  });
  return { ...(json.id !== undefined ? { id: json.id as string } : {}), hide: new Set(slugs(layers.hide)), extra };
}

const getJson = async (url: string): Promise<unknown> => {
  const r = await fetch(url, { cache: 'no-cache' });      // the file changes without a new release, on any web server
  if (!r.ok) throw new Error(String(r.status));
  return r.json();
};

/** Never rejects: a missing or invalid file gives the public behaviour and one console warning. */
export const loadSite = (url: string): Promise<Site> =>
  getJson(url).then(parseSite).catch((e) => {
    console.warn('site.json:', e);
    return PUBLIC_SITE;
  });

/** The addresses of the extra files of `town`, in the order of `site.json`. */
export const extraUrls = (site: Site, root: string, town: string): string[] =>
  site.extra.filter((e) => e.towns.includes(town)).map((e) => `${root}extra/${e.set}/${town}.json`);

const isFeature = (f: unknown, polygon: boolean): boolean =>
  isObject(f) && typeof f.id === 'string' && typeof f.title === 'string' && isObject(f.fields) && (polygon || (Array.isArray(f.xz) && f.xz.length === 2 && typeof f.y === 'number'));

/** An extra layer file of `town`. Throws when a part that the viewer reads is missing: a bad file must not stop the other layers. */
export function parseExtra(json: unknown, town: string): ExtraFile {
  if (!isObject(json) || json.schema !== 1 || json.town !== town || typeof json.built !== 'string' || !Array.isArray(json.layers)) throw new Error(`not an extra layer file of ${town}`);
  for (const l of json.layers) {
    if (!isObject(l) || !isSlug(l.id) || ['title', 'licence', 'credit'].some((k) => typeof l[k] !== 'string') || !Array.isArray(l.features)
      || !l.features.every((f) => isFeature(f, l.geometry === 'polygon'))) throw new Error(`a layer of the file is not complete`);
  }
  return { built: json.built, layers: json.layers as unknown as LayerDef[] };
}

/** Load the extra files. A file that fails is left out, with a console warning. */
export async function loadExtras(urls: string[], town: string): Promise<ExtraFile[]> {
  const got = await Promise.all(urls.map((u) => getJson(u).then((j) => parseExtra(j, town)).catch((e) => {
    console.warn(`${u}:`, e);
    return null;
  })));
  return got.filter((x): x is ExtraFile => x !== null);
}

/** A feature of a file that belongs to another build of the release: no join, a free pin at its source point. */
function unjoined(f: LayerFeature): LayerFeature {
  const { fid: _fid, join: _join, src_xz, ...rest } = f;
  return { ...rest, ...(src_xz ? { xz: src_xz } : {}) };
}

/**
 * The layers that the viewer shows. `colour` is the place in the colour list: a release layer keeps its place also when a layer before it
 * is hidden. An extra layer comes after the others; with the id of a release layer it takes that place. `hide` applies to the release only.
 */
export function mergeLayers(release: LayerDef[], hide: ReadonlySet<string>, extras: ExtraFile[], built: string): { layers: { def: LayerDef; colour: number }[]; added: LayerDef[]; stale: boolean } {
  const all = release.map((def, colour) => ({ def, colour, own: true }));
  let next = release.length;
  let stale = false;
  for (const file of extras) {
    const old = file.built !== built;
    stale ||= old;
    for (const raw of file.layers) {
      const def = { ...raw, count: raw.features.length, ...(old ? { features: raw.features.map(unjoined) } : {}) };
      const at = all.findIndex((x) => x.def.id === def.id);
      if (at < 0) all.push({ def, colour: next++, own: false });
      else all[at] = { def, colour: all[at]!.colour, own: false };
    }
  }
  const shown = all.filter((x) => !(x.own && hide.has(x.def.id)));
  return { layers: shown.map(({ def, colour }) => ({ def, colour })), added: shown.filter((x) => !x.own).map((x) => x.def), stale };
}
