// Brief 80, contract v2.21: addresses and OSM details of a building (`info.json`) on the building card.
// Every text goes in with `textContent`. A link comes only from the rules in `safeLink`.
import type { Building, Group, Manifest } from './types';

export interface InfoAddr { street: string; housenumber: string; postcode?: string; city?: string; from: string }
export interface InfoPoi { osm: string; name?: string; kind?: string; addr?: string; website?: string; opening_hours?: string }
export interface InfoRecord { addr?: InfoAddr[]; near_street?: string; tags?: Record<string, string>; pois?: InfoPoi[] }
export type InfoMap = Map<number, InfoRecord>;

/** Romanian labels of the allowlisted tag keys (v2.21), in display order. */
export const TAG_LABELS: [string, string][] = [
  ['name:ro', 'Nume (ro)'], ['name:hu', 'Nume (hu)'], ['name:de', 'Nume (de)'], ['old_name', 'Nume vechi'], ['alt_name', 'Nume alternativ'],
  ['official_name', 'Nume oficial'], ['building', 'Tip clădire'], ['amenity', 'Facilitate'], ['shop', 'Magazin'], ['tourism', 'Turism'],
  ['historic', 'Istoric'], ['heritage', 'Patrimoniu'], ['ref:RO:LMI', 'Cod LMI'], ['wikidata', 'Wikidata'], ['wikipedia', 'Wikipedia'],
  ['website', 'Site web'], ['start_date', 'Data construirii'], ['architect', 'Arhitect'], ['building:architecture', 'Stil arhitectural'],
  ['opening_hours', 'Program'], ['description', 'Descriere'], ['inscription', 'Inscripție'],
];

/** Romanian labels of the most common POI kinds (72% of the 4,612 POIs of the 14 releases, 2026-12-19). Others keep the OSM tag. */
const POI_KINDS: Record<string, string> = {
  'amenity=restaurant': 'restaurant', 'amenity=cafe': 'cafenea', 'shop=clothes': 'magazin de haine', 'amenity=pharmacy': 'farmacie',
  'amenity=bank': 'bancă', 'amenity=fast_food': 'fast-food', 'shop=convenience': 'magazin alimentar', 'shop=bakery': 'brutărie',
  'tourism=hotel': 'hotel', 'amenity=bar': 'bar', 'office=company': 'birou de firmă', 'amenity=pub': 'pub', 'shop=hairdresser': 'frizerie',
  'shop=books': 'librărie', 'tourism=guest_house': 'pensiune', 'office=government': 'instituție publică', 'tourism=museum': 'muzeu',
  'shop=shoes': 'magazin de încălțăminte', 'shop=travel_agency': 'agenție de turism', 'shop=optician': 'optică', 'amenity=dentist': 'stomatolog',
  'shop=jewelry': 'bijuterii', 'amenity=atm': 'bancomat', 'shop=mobile_phone': 'telefoane mobile', 'shop=gift': 'cadouri',
  'amenity=bureau_de_change': 'casă de schimb', 'amenity=doctors': 'cabinet medical', 'shop=supermarket': 'supermarket', 'amenity=clinic': 'clinică',
  'tourism=information': 'informații turistice', 'shop=florist': 'florărie', 'office=lawyer': 'avocat', 'historic=memorial': 'memorial',
  'shop=confectionery': 'cofetărie', 'tourism=hostel': 'hostel', 'entrance=yes': 'intrare', 'amenity=place_of_worship': 'lăcaș de cult',
  'shop=beauty': 'salon de înfrumusețare', 'amenity=library': 'bibliotecă', 'office=insurance': 'asigurări', 'amenity=ice_cream': 'înghețată',
  'amenity=school': 'școală', 'shop=copyshop': 'copiator', 'amenity=toilets': 'toaletă', 'office=notary': 'notar',
};
export const poiKind = (kind: string | undefined): string | undefined => (kind ? (POI_KINDS[kind] ?? kind) : undefined);

/** The URL for a tag value, or null. Only http(s) values, and wikidata and wikipedia built from the value. */
export function safeLink(key: string, value: string): string | null {
  if (key === 'website') return /^https?:\/\/[^\s]+$/i.test(value) ? value : null;
  if (key === 'wikidata') return /^Q\d+$/.test(value) ? `https://www.wikidata.org/wiki/${value}` : null;
  if (key === 'wikipedia') {
    const m = /^([a-z]{2,3}(?:-[a-z]+)?):(.+)$/.exec(value);
    return m ? `https://${m[1]}.wikipedia.org/wiki/${encodeURIComponent(m[2]!.replace(/ /g, '_'))}` : null;
  }
  return null;
}

export function osmLink(osm: string | null | undefined): string | null {
  return osm && /^(node|way|relation)\/\d+$/.test(osm) ? `https://www.openstreetmap.org/${osm}` : null;
}

export const formatAddr = (a: InfoAddr): string =>
  `${a.street} ${a.housenumber}${a.postcode || a.city ? `, ${[a.postcode, a.city].filter(Boolean).join(' ')}` : ''}`;

/** The text of the one address line (brief 92): the OSM address, else the address of a joined layer feature with its source, else the street nearby. */
export function addressLine(rec: InfoRecord | null, layerAddr: { text: string; source: string; approx: boolean } | null): string | null {
  const first = rec?.addr?.[0];
  if (first) return formatAddr(first);
  if (layerAddr) return `${layerAddr.text}, adresă din ${layerAddr.source}${layerAddr.approx ? ' (aproximativ)' : ''}`;
  return rec?.near_street ? `lângă ${rec.near_street}` : null;
}

/** The record that a card shows. A group card takes the record of the main piece; the other pieces add their addresses and POIs. */
export function recordFor(info: InfoMap, fid: number, group: Group | undefined): InfoRecord | null {
  if (!group) return info.get(fid) ?? null;
  const first = group.main ?? group.top;
  const fids = [first, ...group.fids.filter((f) => f !== first)];
  const out: InfoRecord = {};
  const seen = new Set<string>();
  for (const f of fids) {
    const r = info.get(f);
    if (!r) continue;
    if (r.tags && !out.tags) out.tags = r.tags;
    if (r.near_street && !out.near_street) out.near_street = r.near_street;
    for (const a of r.addr ?? []) {
      const k = `${a.street}|${a.housenumber}`;
      if (!seen.has(k)) (out.addr ??= []).push(a), seen.add(k);
    }
    for (const p of r.pois ?? []) (out.pois ??= []).push(p);
  }
  return out.addr || out.tags || out.pois || out.near_street ? out : null;
}

function el<K extends keyof HTMLElementTagNameMap>(tag: K, text?: string): HTMLElementTagNameMap[K] {
  const e = document.createElement(tag);
  if (text !== undefined) e.textContent = text;
  return e;
}

function anchor(href: string, text: string): HTMLAnchorElement {
  const a = el('a', text);
  a.href = href;
  a.target = '_blank';
  a.rel = 'noopener noreferrer';
  return a;
}

/** The "Date OSM" section: a `<details>` element, or null when there is nothing to show. */
export function buildSection(rec: InfoRecord | null, osm: string | null | undefined): HTMLDetailsElement | null {
  const link = osmLink(osm);
  const rows: [string, Node][] = [];
  for (const a of (rec?.addr ?? []).slice(1)) rows.push(['Adresă', el('span', formatAddr(a))]);
  for (const [key, label] of TAG_LABELS) {
    const v = rec?.tags?.[key];
    if (v === undefined) continue;
    const href = safeLink(key, v);
    rows.push([label, href ? anchor(href, v) : el('span', v)]);
  }
  for (const p of rec?.pois ?? []) {
    const span = el('span', [p.name ?? '(fără nume)', poiKind(p.kind)].filter(Boolean).join(' · '));
    const extra = [p.addr, p.opening_hours].filter(Boolean).join(' · ');
    if (extra) span.append(el('small', extra));
    const href = p.website ? safeLink('website', p.website) : null;
    if (href) span.append(anchor(href, p.website!));
    rows.push(['Punct de interes', span]);
  }
  if (!rows.length && !link) return null;
  const d = el('details');
  d.id = 'card-osm';
  d.append(el('summary', 'Date OSM'));
  const dl = el('dl');
  for (const [label, node] of rows) {
    const dd = el('dd');
    dd.append(node);
    dl.append(el('dt', label), dd);
  }
  d.append(dl);
  if (link) {
    const p = el('p');
    p.append(anchor(link, 'Vezi pe OpenStreetMap'));
    d.append(p);
  }
  return d;
}

/** Owns the info of one release and its parts of the card. `current()` names the card that is open now. */
export function createInfoCard(card: HTMLElement, base: string, manifest: Manifest, current: () => { fid: number | null; group: string | null },
                               buildings: Map<number, Building>, groups: Map<string, Group>,
                               layerAddr: (fids: number[]) => { text: string; source: string; approx: boolean } | null = () => null) {
  let info: InfoMap | null = null;
  let loading: Promise<void> | null = null;
  const addrLine = el('p');
  addrLine.id = 'card-addr';
  addrLine.hidden = true;
  card.querySelector('#card-title')?.after(addrLine);

  function show(): void {
    card.querySelector('#card-osm')?.remove();
    addrLine.hidden = true;
    const { fid, group } = current();
    if (fid === null) return;
    const g = group ? groups.get(group) : undefined;
    const rec = info ? recordFor(info, fid, g) : null;
    const line = addressLine(rec, layerAddr(g ? g.fids : [fid]));      // layers.json may be here before info.json, or the reverse
    if (line) {
      addrLine.textContent = line;
      addrLine.hidden = false;
    }
    if (!info) return;
    const section = buildSection(rec, group ?? buildings.get(fid)?.osm);
    if (section) {
      const layersPart = card.querySelector('#card-layers'); // brief 81: the layers section comes after the OSM section
      if (layersPart) layersPart.before(section);
      else card.append(section);
    }
  }

  /** Load `info.json` once. A release without it, or a failed load, leaves the card as it was. */
  function load(): Promise<void> {
    const f = manifest.files.info;
    if (!f || info) return Promise.resolve();
    loading ??= fetch(`${base}/${f.path}?v=${encodeURIComponent(manifest.built)}`)
      .then((r) => (r.ok ? (r.json() as Promise<{ info: Record<string, InfoRecord> }>) : Promise.reject(new Error(String(r.status)))))
      .then((j) => {
        info = new Map(Object.entries(j.info).map(([k, v]) => [Number(k), v]));
        show();
      })
      .catch((e) => console.warn('info.json:', e));
    return loading;
  }
  return { show, load, map: (): InfoMap | null => info };
}
