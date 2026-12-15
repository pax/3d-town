# Brief 30 — Landmark specs for the new towns, only where the evidence is adequate

**For:** Opus. **Output:** `docs/specs/landmarks-new-towns.md` (commit it on your branch). **No code. Do not push.**

## Why

Cluj-Napoca, Constanța, Iași, Timișoara and Ploiești build without landmark models, so their best-known buildings are plain blocks. The owner's direction (2026-12-16): no new towns; advance the look; **work first where adequate data exists**. So this brief starts with an evidence survey and specifies only what the evidence supports.

## Read first

`CLAUDE.md`, `docs/specs/landmarks.md` (the model vocabulary, §17 to §24) and `docs/specs/landmarks-sighisoara.md` (the format to follow), `docs/briefs/reports/23-five-towns-bare.md` (ten candidates for each town, with OSM ids), `docs/briefs/reports/19-height-checks.md` (how scans were used and how they can mislead), `towns/sighisoara/overrides/landmarks.yaml` (what a Sonnet agent can build from a spec), contract v2.7 in `docs/specs/scene-contract.md` (a landmark `outline` may be a group id).

## Part 1 — Evidence survey (table in the spec)

For each of the 50 candidates, and for Bastionul Graft and Cetățuia in Brașov: the OSM outline and its parts (count, tagged heights, roof tags; read them from the releases in `viewer/public/towns/<id>/buildings.json` and, where needed, from the pinned OSM extract), published dimensions with their source, Wikimedia Commons photos or drawings that allow proportions (file names, licences), a heritage scan (INP on Sketchfab or Commons; do not download from Sketchfab, only note that one exists), and a rating: **adequate** (a height from a source or a scan, plus photos from two sides), **partial**, **poor**. No Google sources, no street-level imagery services.

## Part 2 — Specs

Write full specs, in the Sighișoara format, for the candidates rated adequate, at most twelve, in this order of preference: the one building that makes each town recognisable (Sfântul Mihail in Cluj; the Casino in Constanța; the Metropolitan Cathedral or the Palace of Culture in Iași, if it lies inside the scene; the Dom or the Orthodox Cathedral in Timișoara, whichever is in the scene; the Palace of Culture in Ploiești), then the second landmark of each town, then Graft and Cetățuia. For each: parts, parameters, heights with source and uncertainty, colours, a triangle budget, the OSM outline id (or group id), `expect` values, what is assumed. Use only the existing model vocabulary; if a landmark needs a new primitive (a dome on a drum, an onion spire), specify the primitive once, in general form.

For the candidates rated partial or poor: one line each on what is missing and where it could come from.

Check for each chosen landmark that it lies inside its scene (centres and sizes are in `towns/<id>/town.yaml`); if the best landmark of a town lies outside (the Palace of Culture in Iași is the known doubt), say by how far and propose a scene shift or size, without changing any file.

## Rules

- Write temp files only under `/Volumes/geana/NAS-devbox/3d-cities/work/specs-30/`. Read-only on code and on town files.
- Separate what a source states, what you measured on a photo (with the method and ± value), and what you assume.
- Short plain sentences. End your final message with: the survey counts by rating, the list of specified landmarks with top heights and sources, new primitives needed, scene shifts proposed, and what you did not check.
