// The special projects (monuments): their own page at scene/. The viewer only lists them. `scene/index.json` comes from experiments/scene/build.mjs.
export interface Project { id: string; name: string; place: string; thumb: string; versions: number }

/** Keep only entries that are safe to show and to link. */
export function readProjects(raw: unknown): Project[] {
  return (Array.isArray(raw) ? raw : []).filter((p): p is Project => typeof p?.id === 'string' && /^[a-z0-9-]+$/.test(p.id) && typeof p.name === 'string' && typeof p.thumb === 'string' && /^thumbs\/[a-z0-9-]+\.webp$/.test(p.thumb));
}

/** `townsRoot` is the address of towns/. No list (a copy of the viewer without the projects): an empty array. */
export async function loadProjects(townsRoot: string): Promise<{ root: string; list: Project[] }> {
  const root = townsRoot.replace(/towns\/$/, 'scene/');
  try {
    const res = await fetch(`${root}index.json`);
    return { root, list: res.ok ? readProjects(await res.json()) : [] };
  } catch {
    return { root, list: [] };
  }
}
