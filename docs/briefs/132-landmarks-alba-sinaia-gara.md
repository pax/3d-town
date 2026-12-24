# Brief 132: landmark models, Alba Iulia, Sinaia and the station of Constanța

Owner, 2026-12-24: "check for more content for the towns we already have"; "I would rather prioritize details"; "Constanta till the train station". These towns have no landmark model today, and their miniatures on the country map are rough.

## Buildings, in this order (candidates, from the live releases)
1. Sinaia: Castelul Peleș, then Pelișor, Cazinoul, the monastery (Biserica nouă).
2. Alba Iulia: Catedrala Sfântul Mihail and Catedrala Reîntregirii with its bell tower and colonnade, then Batthyaneum, then one gate of the citadel.
3. Constanța: Gara Constanța (28.636 E, 44.170 N). `constanta-port` holds the ground, but no building has that name: find the station building in the pinned OSM extract, check whether it is missing or unnamed, and model it with the platform roofs.

- **alba-iulia**: Poarta I (1 parts, max 6 m, `way/216873176`); Poarta III (1 parts, max 7 m, `way/216878111`); Catedrala Sfântul Mihail (21 parts, max 53 m, `way/1450183838`); Poarta II (1 parts, max 5 m, `way/217519730`); Poarta IV (1 parts, max 11 m, `way/217573594`); Catedrala Reîntregirii Neamului (16 parts, max 40 m, `way/1447903060`); Palatul Princiar (6 parts, max 12 m, `way/1450458258`); Biblioteca Națională a României Filiala Batthyaneum (1 parts, max 28 m, `relation/2873197`)
- **sinaia**: Biserica nouă - Sfânta Treime (33 parts, max 20 m, `way/1453074384`); Castelul Pelișor (1 parts, max 20 m, `way/242580048`); Cazinoul Sinaia (1 parts, max 25 m, `way/243027350`); Chiliile Mănăstirii Sinaia (31 parts, max 22 m, `way/1451657947`); Castelul Peleș (21 parts, max 24 m, `way/1453992523`)

## How
Read brief and report 123 and `docs/specs/landmarks-ten-places.md` first: the `composed` model, the evidence rules, the limits and the checks of brief 123 hold here too. In short:
- Roof shape, towers, domes and colours first, windows second; 600 to 2,500 triangles for each model. Recognisable from above at 45 degrees, and as a miniature 90 px wide on the country map (`viewer/scripts/atlas-icons.mjs`).
- Evidence: OSM outline and tags, published heights, free photos from Wikimedia Commons (at most 80 requests and 40 MB; note author and licence), pictures of the owner in `tmp/images/<town>/` (read only). Without photos from two sides leave the building out and say so. Do not invent a facade.
- All old parts of the building go away; nothing stands twice; no other building changes its height.
- Own spec section, own test file, own outline file. Leave `pipeline/pipeline/landmarks.py` alone unless a piece is missing in `composed`.
- Start from the live releases (`viewer/public/towns/<id>` links): each new release keeps the photo layer and all colours of brief 129. Compare the buildings that you did not touch: same heights.
- A sheet for each building (photos above, model below), looked at and corrected. pytest in parts, two builds of one town with the same bytes, e2e for each town.
- No Google imagery, no `geoportal.ancpi.ro`. No names, addresses or project name in a request. No photo in git. No push, no upload. Do not edit the backlog or the activity log: propose lines.
- Another agent works at the same time: own worktree, at most 2 heavy processes with `nice`, large files on the external volume only.

Deliver: releases in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-132/release/<id>`, pictures in `work/brief-132/pics/`, report `docs/briefs/reports/132-landmarks.md` (evidence, triangles, honest verdict, faults).
