# Brief 133: landmark models, Oradea, Baia Mare, Ploiești, Timișoara

Owner, 2026-12-24: "check for more content for the towns we already have"; "I would rather prioritize details". Oradea, Baia Mare and Ploiești have no landmark model today; Timișoara lacks its best known building.

## Buildings, in this order (candidates, from the live releases)
1. Oradea: Primăria with its tower, Palatul Vulturul Negru, Teatrul de Stat, Biserica cu Lună.
2. Timișoara: Catedrala Mitropolitană, then the National Theatre.
3. Baia Mare: Turnul Sf. Ștefan, then the cathedral.
4. Ploiești: Halele Centrale (domes), Palatul Culturii.

- **oradea**: Palatul Ullmann (1 parts, max 34 m, `way/423122934`); Sinagoga neologă Sion (1 parts, max 20 m, `way/423122948`); Biserica cu Lună (1 parts, max 20 m, `way/651522972`); Turnul Primăriei (1 parts, max 50 m, `way/1207602388`); Primăria Oradea (1 parts, max 38 m, `relation/6481078`); Teatrul de Stat Oradea (1 parts, max 30 m, `relation/7211172`); Palatul Vulturul Negru (1 parts, max 38 m, `relation/19826329`)
- **baia-mare**: Turnul Sf. Ștefan (1 parts, max 40 m, `way/443628297`); Catedrala Ortodoxă Episcopală "Sfânta Treime" (1 parts, max 17 m, `way/443642540`); Teatrul Municipal (1 parts, max 17 m, `way/463414607`)
- **ploiesti**: Halele Centrale (2 parts, max 27 m, `way/40666664`); Catedrala Sfântul Ioan Botezătorul (1 parts, max 18 m, `way/89249570`); Muzeul Județean de Artă Prahova "Ion Ionescu-Quintus" (1 parts, max 21 m, `way/113512088`); Muzeul Ceasului "Nicolae Simache" (1 parts, max 16 m, `way/917573151`); Palatul Administrativ (Casa Albă) (2 parts, max 27 m, `way/923756454`); Palatul Culturii (1 parts, max 27 m, `relation/12044068`)
- **timisoara**: Primăria Veche (1 parts, max 17 m, `way/188551146`); Vicariatul Sârbesc (1 parts, max 20 m, `way/193590681`); Catedrala Mitropolitană Ortodoxă (29 parts, max 80 m, `way/1575804464`); Sinagoga din Cetate (8 parts, max 30 m, `way/1473429764`); Palatul Dicasterial (8 parts, max 27 m, `way/1481985544`); Teatrul Național Timișoara (13 parts, max 34 m, `way/1481985555`); Catedrala Ortodoxă Sârbă (4 parts, max 36 m, `way/1485277039`)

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

Deliver: releases in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-133/release/<id>`, pictures in `work/brief-133/pics/`, report `docs/briefs/reports/133-landmarks.md` (evidence, triangles, honest verdict, faults).
