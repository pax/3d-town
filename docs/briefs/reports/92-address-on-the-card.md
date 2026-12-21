# Report: brief 92, an address on every building card

Branch `brief-92`. Contract entry: v2.31 (v2.30 was taken on `main`).

## Address rules as built

One line under the title (`#card-addr`), from the first rule that gives a line:

1. OSM `addr[0]` of the record. No source note.
2. `Adresă` field of a layer feature joined to the building (or to any piece of a group). Identity joins (`osm`, `lmi`, `inside`) first, then `within`. Layer order in each class: `lmi`, `overture-places`, others. Text: `<address>, adresă din LMI` or `... din Overture Maps`; `within` adds ` (aproximativ)`. The layer switch does not matter (the line reads `layers.json` loaded after the first view). Both layers use the key `Adresă`; I read the files to check.
   - `validAddress` (in `layers.ts`): the part before the first comma ends in a house number (`12`, `12A`, `15-16`, `nr.26`) after a name of at least three letters. "Brașov", a street with no number, "52" alone and a postcode alone do not count.
3. `near_street` (new, pipeline): nearest named road centreline within 60 m of the representative point, for a record without `addr`. Card: `lângă <name>`. Classes `footway`, `path`, `steps`, `cycleway`, `track` never count; unnamed ways never count.
4. Pin card of a free point: the `Adresă` field under the title when it passes the rule of step 2; then it is not repeated in the field list.

## Counts (buildings in `buildings.json`; after-build, same rule order as the viewer)

| Rule | Brașov (5,710) | Viscri (447) |
|---|---|---|
| 1 OSM address | 1,456 | 71 |
| 2 identity join | 1 | 0 |
| 2 within | 275 | 6 |
| 3 near_street | 3,878 | 229 |
| none | 100 | 141 |

- Rule 2 buildings with a valid address, by layer: Brașov identity `lmi` 12 (11 of them have an OSM address already, so they fall under rule 1); within `lmi` 199, `overture-places` 621 (overlaps are counted once above). Viscri within `overture-places` 11.
- Viscri LMI addresses are only a number ("52"), so no identity address there. This is the rule working as designed.
- Viscri "none" is 141 of 447: no named street within 60 m (village streets are mostly unnamed in OSM, assumed from the count, not checked per way).

## `info.json` size

| | before | after |
|---|---|---|
| Brașov raw / gzip | 280,035 / 43,362 | 465,803 / 69,975 |
| Viscri raw / gzip | 10,346 / 1,464 | 20,084 / 2,256 |

Growth: about +66 % raw and +61 % gzip for Brașov, because 3,878 buildings get a record only for the street. It loads after the first view, so it is outside the first-view budget.

## Tests

- pytest: 611 passed, 31 skipped (full suite, run alone; 22 min because the overseer builds ran at the same time). New: `test_near_street_brief_92` (named wins over a nearer unnamed way; none within 60 m gives no record; an OSM address gets no `near_street`; same output for a reversed input).
- vitest: 94 passed (new: address rule, order of sources, group card takes `near_street`).
- e2e `TOWN=brasov pnpm e2e`: ALL PASSED, 204 PASS lines (new: OSM address has no note; layer address shows "adresă din LMI" with every layer off; street-only building shows "lângă ..."). I did not run the e2e on other towns.

## Byte checks

"Before" built from `main` source in a separate worktree (removed after), into `/Volumes/geana/NAS-devbox/3d-cities/work/brief-92/before/`; "after" into `.../after/`. Same pinned inputs.

- Brașov: 30 files; only `info.json` and `manifest.json` differ. Viscri: only the same two. Every `.glb`, `buildings.json` and `layers.json` is identical.
- `manifest.json` differs only in `built` and the `info` entry (sha256, bytes, gzip_bytes).
- Two-build determinism of `info.json` is covered by the unit test (the order of inputs does not matter); I did not build twice.

## Pictures

`/Volumes/geana/NAS-devbox/3d-cities/work/brief-92/shots/`: `osm`, `layer`, `within`, `street`, `pin` at 1280x800 (`-d`) and 390x844 (`-m`). I looked at layer-d, within-d, street-m and pin-m.
- Layer: "Piața Sfatului 3, adresă din LMI" under the title, readable. Within: "Str. Crişan 5, adresă din LMI (aproximativ)" wraps to two lines at 1280. Street: "lângă Aleea Tiberiu Brediceanu". Pin card: "Str. Sf. Ioan 7" under the title, no duplicate row.

## Decisions and assumptions

- Needed one change outside the brief's folders: `pipeline/pipeline/features.py` (new list `named_roads`, plus the set `NO_STREET`). Reason: road names are not kept anywhere else in the build. The change is additive; no existing output changed (byte check). Please check it.
- Contract number v2.31 (assumed next free).
- `STREET_M` = 60 m as the brief says. Not tuned.
- A building that is a layer-address case briefly shows "lângă ..." until `layers.json` loads, then the line changes (about the same time as `info.json`). Not fixed: a delay would hide the line instead.
- Known limit: a street name that ends in a number ("Strada 1 Decembrie") without a house number passes the address rule. Noted in the contract.
- Layer off still supplies the address: I saw no reason against it.
- Search unchanged. `sources.lock.json` and `town.yaml` untouched (`git status` clean after the builds).
