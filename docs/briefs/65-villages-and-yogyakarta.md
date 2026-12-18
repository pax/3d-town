# Brief 65 — Feasibility: Saxon villages of Transylvania, and Yogyakarta (research, no build)

**For:** Opus (research). **Output:** one report with measured numbers. No change to the pipeline, the towns or the specs. Check the mount of the data disk before each use.

Owner, 2026-12-18: "I'd like to see about the Siebenburgen villages, Viscri, Biertan etc." and "I'd also like to see about Yogyakarta, Indonesia - would that encumber us or is that feasible?"

Read first: `CLAUDE.md`, `docs/data-sources.md` (sources, licences, the readiness method of §2 and its matrix script), `docs/guides/` (the worldwide reproduction guide of brief 40: what a foreign town needs), `docs/specs/aerial-extractor.md` §1 to §3, `docs/height-sources.md`, the Luxembourg test town (`towns/luxembourg/`) as the one foreign case.

## Part A — Saxon villages with fortified churches

Candidates: the seven UNESCO villages (Biertan, Viscri, Prejmer, Saschiz, Câlnic, Valea Viilor, Dârjiu) plus up to eight others worth a look (for example Mălâncrav, Copșa Mare, Richiș, Alma Vii, Cincșor, Hărman, Cisnădioara, Meșendorf). For each, measure with the pinned sources and the readiness script (no new downloads beyond a missing EUBUCCO region; say which):

1. OSM buildings in a 1 km window around the church; how complete the footprints look against the 0.5 m orthophoto (fetch one small window per village through the pipeline's `aerial-fetch` or the readiness tooling; a few MB each); tagged heights and levels; the EUBUCCO match and its geometry source (OSM or Microsoft).
2. What a village needs that a town does not: a village is one or two streets of gable-end houses on long plots with barns behind, a fortified church on a mound, orchards and hills. Which of our stages fit (deep-plot roofs, yard green, trees, forest, terrain at 30 m) and which fail (default heights for barns, the church and its ring wall as plain blocks, a 30 m terrain under a church mound). What window size and tile shape suit a linear village.
3. The fortified church: is one parametric model family enough (ring wall with towers, hall church with a west tower, a defence storey), with parameters per village? What sources exist for the measures (INP scans on Commons, plans on Wikimedia, the UNESCO nomination file)? Which villages have a scan.
4. Rank the villages by readiness and by how recognisable the result would be without a church model. Recommend the first two or three and the order of work.

## Part B — Yogyakarta, Indonesia

1. **Footprints.** OSM building coverage in the centre (the Kraton, Malioboro, Taman Sari; say which window, 1.5 km): count, completeness against any open imagery you may legally view, tagged heights and levels. Size and source of the OSM extract (Geofabrik Indonesia or the Java extract; state the bytes; do not download more than 2 GB without saying why).
2. **Heights.** EUBUCCO does not cover Indonesia. Evaluate with licence and accuracy claims: 3D-GloBFP (a folder with that name exists in the pinned sources: say what it holds), GlobalBuildingAtlas, Microsoft building heights, GHSL built-up height; Google Open Buildings 2.5D is Google-derived: state its licence, and treat it as excluded under the project rule unless the owner decides otherwise. What does the height priority chain need to accept a non-EUBUCCO estimate (which code and contract fields name EUBUCCO)?
3. **Terrain.** GEDTM30 and Copernicus DEM coverage; is the terrain flat enough that it does not matter.
4. **Aerial.** Is there an open orthophoto at 0.5 m or finer with terms that allow derivation (the Indonesian geospatial agency BIG, OpenAerialMap, drone mosaics)? Without one the town has palette roofs, no trees from the photo, no yard green: say what the scene would look like.
5. **Fit of our rules.** The roof class rules, the palette, the window shader and the default heights assume Central European buildings. What would be wrong for a Javanese city (kampung houses with tile hip roofs, joglo and limasan roofs, the Kraton pavilions, low dense fabric, tropical trees)? What is a config change and what is new code?
6. **Does it encumber us?** Estimate the work to a first bare scene (hours of agent work, downloads in GB), what in the pipeline must become region-neutral (Romanian text in the viewer, attribution strings, the `eubucco_region` key, the local projection), and what it would cost to keep a second country working over time (tests, sources lock, the two-builds check). Give a recommendation: do now, do after a specific refactor, or do not.

## Rules

Measure where you can; label each claim measured, published (with the URL) or assumed. Web: official dataset pages, Geofabrik, Wikimedia; a few dozen requests; generic client name; no project or personal data. No Google imagery or street-level imagery services. Downloads: at most 2 GB in total without a stated reason, into `/Volumes/geana/NAS-devbox/3d-cities/work/feas-65/` (not into `sources/`, nothing is pinned in this brief). Do not edit code, specs, backlog or log. Start no detached process; stop only programs that you started, by process id. No push, no upload.

## Output

`docs/briefs/reports/65-villages-and-yogyakarta.md` (write the file): Part A table and ranking; Part B findings and the recommendation; a short list of decisions for the owner in plain words; what you did not check.
