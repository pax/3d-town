# Brief 135: Yogyakarta, the first place outside Europe

Owner, 2026-12-24: "I'd then try Yogyakarta, Indonesia, from south of Prawirotaman to North of UGM." Order: after the landmark briefs 132 and 133 and the wider Bucegi (134).

## Known
- Extent, to be set exactly from OSM: about 7.8245 S to 7.7600 S (7.1 km), centred near 110.370 E. Proposal: 3 x 7 km (odd multiples of 1 km), which takes in Prawirotaman, the Kraton, Taman Sari, Malioboro, Tugu, Kotabaru and the UGM campus. State what each edge cuts.
- The pipeline takes another projection, another OSM extract and no EUBUCCO (contract v2.12, brief 42; proven with Luxembourg only). Projection: EPSG:32749 (UTM 49S). Not verified until now: a town outside Europe, the southern hemisphere.
- Inputs (2026-12-24): OSM Java extract of Geofabrik 901 MB; Copernicus GLO-30 tile S08 E110 46 MB; heights from Google Open Buildings 2.5D Temporal (CC BY 4.0 or ODbL; 2016 to 2023; effective resolution 4 m).
- No orthophoto with an open licence is known. The scene starts without a photo layer.

## Do
1. Spike, 1 km around the Kraton: OSM completeness, share of buildings with levels or height, what the 2.5D heights give against buildings of known height. Report before the full build.
2. Full scene, names in Indonesian, UI in Romanian as everywhere. Roofs: Javanese houses have hipped and gabled tile roofs (limasan, joglo, kampung); the rules for Romanian towns must be checked against that.
3. Landmarks later, with their own evidence: Tugu, the Kraton pavilions, Taman Sari, Vredeburg, Gedung Agung, UGM Balairung.
4. Country map: the place is not in Romania. Propose where its card and pin go.

## Spike, measured 2026-12-24 (overseer)
- Downloaded: `sources/java-latest.osm.pbf` (901 MB), the GLO-30 tile S08 E110 (46 MB), and a 1 m window of Open Buildings 2.5D Temporal 2023 (105 MB, `sources/open-buildings-temporal/`; tile `2e7a4_2023_06_30/tile_bAO5xbjXosg.tif`, EPSG:32749, which covers the whole extent; its overviews are listed in reverse order). Scripts: `work/brief-135/obw.py`, `obm.py`.
- OSM: 125,162 buildings in 4.4 x 8.2 km; 3 % have `building:levels`, 3.5 % `height`. The box of 3 x 7 km around 110.370 E, 7.7922 S holds **75,567 buildings** (66,857 over 30 m2). The largest scene today has 23,795.
- Heights: 99.3 % of the outlines get a value (75th percentile of the pixels inside). Median 5.4 m, 99 % below 11.5 m.
- Against `building:levels` (3.2 m each + 1 m assumed, n 3,594): median error 1.5 m, correlation 0.67, high buildings agree (23 m tagged, 28 m Google). Against `height` tags (n 4,099): median error 2.1 m, correlation 0.48; Google is lower above 10 m. Whether the tags or Google are right is not known.
- So: levels tag first, then Google, provenance "Open Buildings 2.5D, estimate". The real problem is the number of buildings: first view, `buildings.json` and memory. Plan the budget first (merge the smallest context buildings in the far view, tiles of 500 m).

## Limits
Google data may be fetched from this Mac (owner, 2026-12-24: "I don't mind getting things from Google, forget about that rule"). Name the size before another large download. Attribution and provenance as for every estimate.
