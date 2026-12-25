# Brief 138: landmark models, Sibiu, Târgu Mureș, Galați, Brăila

Owner, 2026-12-24: "check for more content for the towns we already have"; "I would rather prioritize details". Largest gaps between named monuments and models.

## Buildings, in this order (heights from the live releases, not surveyed)
1. Sibiu (`sibiu`): Catedrala Ortodoxă "Sfânta Treime" `way/1590487776` (two towers, dome); Biserica Romano-Catolică "Sfânta Treime" `way/1590629440` on Piața Mare; Palatul Brukenthal `way/1590966163`; Turnul Pielarilor `way/1590729134` and the wall towers beside it on Strada Cetății.
2. Târgu Mureș (`targu-mures`): Palatul Prefecturii (the old town hall, tower 60 m) `way/251499908`; Catedrala Înălțarea Domnului `way/237604527`; Biserica din Cetate `way/242755809`; the citadel gate bastion `way/87791975`; Sinagoga Mare `way/31530630`.
3. Then, only with photos from two sides: Galați, the bishopric or `way/525299227`; Brăila, the water tower or Biserica Sfinții Arhangheli (find them).

## How
As in brief 132 ("How", all rules and limits) with the spec `docs/specs/landmarks-ten-places.md`: own section at the end (number: 34), own test file, own outline file. New photo budget: 80 Wikimedia Commons requests and 40 MB. Pictures of the owner in `tmp/images/` of the main checkout: read only.
- Floors: GEDTM30 has false rises under large buildings. Set the floor at the front-side ground, as brief 133 did.
- Start from the live releases (links in `viewer/public/towns/` of the main checkout; Sibiu has the Lutheran cathedral and Turnul Sfatului, Târgu Mureș the Palace of Culture).
- After each town: `thumb.webp` may stay the live one. Do not edit the backlog or the activity log: propose lines.
- First view limit 3 MB: read it before and after.

Deliver: releases in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-138/release/<id>`, sheets in `work/brief-138/pics/`, report `docs/briefs/reports/138-landmarks.md`. No push, no upload.
