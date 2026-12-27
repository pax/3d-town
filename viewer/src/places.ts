// Which scenes belong to one place (owner, 2026-12-24): one card and one pin for each place; its parts are small links under the title of the map.

/** The first id is the place itself; the others are its parts. `m:` = monument (its own page). */
const GROUPS: string[][] = [
  ['brasov', 'm:tampa', 'm:cetatuia-brasov', 'poiana-brasov', 'brasov-mare', 'brasov-mtb'],
  ['constanta-port', 'constanta', 'm:cazino-constanta', 'mamaia', 'petromidia'],
  ['suceava', 'm:cetatea-suceava'],
  ['fagaras', 'm:cetatea-fagaras', 'fagaras-combinat', 'mandra', 'calbor', 'sona'],
  ['rasnov', 'm:cetatea-rasnov'],
  ['biertan', 'm:biertan'],
  ['prejmer', 'm:biserica-prejmer'],
  ['bucegi-sud', 'bucegi-nord'],
];

/** The harbour scene holds every building and every landmark of the small Constanța scene (checked 2026-12-24), so it is "Constanța" now. */
export const NAMES: Record<string, string> = { 'constanta-port': 'Constanța', constanta: 'Constanța — centru', 'bucegi-sud': 'Bucegi', 'bucegi-nord': 'Râșnov și Bran' };

/** Short names for the links under the title, where the place is already named. */
const SHORT: Record<string, string> = {
  'm:tampa': 'Tâmpa', 'm:cetatuia-brasov': 'Cetățuia', 'poiana-brasov': 'Poiana Brașov', 'brasov-mare': 'Trasee montane', 'brasov-mtb': 'MTB',
  constanta: 'Centru', 'm:cazino-constanta': 'Cazinoul', petromidia: 'Petromidia', 'm:cetatea-suceava': 'Cetatea de Scaun', 'm:cetatea-fagaras': 'Cetatea', 'fagaras-combinat': 'Combinatul', 'm:cetatea-rasnov': 'Cetatea',
  'miercurea-ciuc': 'Miercurea Ciuc', 'm:castelul-bran': 'Castelul Bran', 'm:biertan': 'Biserica', 'm:biserica-prejmer': 'Biserica',
};

/** Monuments without a town scene: longitude, latitude. The towns bring theirs from the manifest. */
export const MONUMENT_AT: Record<string, [number, number]> = {
  'm:castelul-bran': [25.3672, 45.5149], 'm:castelul-cantacuzino': [25.5429, 45.414], 'm:cetatea-rupea': [25.2124, 46.0374],
};

export const placeName = (id: string, name: string): string => NAMES[id] ?? name;
/** The name of a link under "în apropiere": the short name of a detailed scene ("Cetatea") says nothing there, so it is the full one. */
export const nearName = (id: string, name: string): string => (id === 'm:biertan' ? 'Biserica din Biertan' : id.startsWith('m:') && id !== 'm:tampa' ? name : shortName(id, name));
export const shortName = (id: string, name: string): string => SHORT[id] ?? placeName(id, name);

/** The wide scene of a place (brief 136). For the visitor it is the place itself; its link "Trasee montane" opens it at the view of its card. */
export const WIDE = 'brasov-mare';

/** The place that `id` is a part of, when that place is in the list; else null. */
export function headOf(id: string, has: (id: string) => boolean): string | null {
  const g = GROUPS.find((x) => x.includes(id));
  return g && g[0] !== id && has(g[0]!) ? g[0]! : null;
}

/** The parts of a place that are in the list. */
export const partsOf = (id: string, has: (id: string) => boolean): string[] => (GROUPS.find((x) => x[0] === id) ?? []).slice(1).filter(has);

type At = readonly [number, number];
/** Kilometres between two points (flat, good for short distances). */
export const km = (a: At, b: At): number => Math.hypot((a[0] - b[0]) * 111.3 * Math.cos((((a[1] + b[1]) / 2) * Math.PI) / 180), (a[1] - b[1]) * 111.2);

/** The links under the title: the rest of the same place (the place itself first), then up to `max` other places within `far` km, the nearest first. The detailed scenes (`m:`) of a near place follow it (owner, 2026-12-27).
 * A monument without a town comes on top of the `max` places when it is within `solo` km: it must not push a town out (brief 157). */
export function linksOf(id: string, all: readonly string[], at: (id: string) => At | undefined, max = 3, far = 70, solo = 25): { same: string[]; near: string[] } {
  const has = (x: string): boolean => all.includes(x);
  const head = headOf(id, has) ?? id;
  // the wide scene does not link to the small one (the same place), and it keeps its own link: that link moves the view
  const same = [head, ...partsOf(head, has)].filter((x) => x !== (id === WIDE ? head : id));
  const here = at(id) ?? at(head);
  let left = max;
  const near = here ? all.filter((x) => x !== head && !headOf(x, has) && at(x)).map((x) => [x, km(here, at(x)!)] as const).filter(([, d]) => d <= far).sort((a, b) => a[1] - b[1]).filter(([x, d]) => (x.startsWith('m:') ? d <= solo : left-- > 0)).flatMap(([x]) => [x, ...partsOf(x, has).filter((p) => p.startsWith('m:'))]) : [];
  return { same, near };
}

