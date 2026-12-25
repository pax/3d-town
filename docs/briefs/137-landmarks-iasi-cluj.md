# Brief 137: landmark models, Iași and Cluj-Napoca

Owner, 2026-12-24: "check for more content for the towns we already have"; "I would rather prioritize details". Largest gaps between named monuments and models.

## Buildings, in this order (heights from the live releases, not surveyed)
1. Cluj (`cluj`): Teatrul Național and Opera `way/202370085`; Palatul Bánffy `relation/15427149`; Palatul de Justiție `relation/3660933`; Universitatea Babeș-Bolyai `relation/2721807`; the two mirrored Palatele Statusului Catolic `relation/15427153` (Strada Iuliu Maniu); the Franciscan church (find it).
2. Iași (`iasi`): Catedrala Mitropolitană `way/211027135` (four corner towers); the church of Trei Ierarhi (check what the release has); Teatrul Național "Vasile Alecsandri" (find it); Universitatea "Al. I. Cuza", Corp A (find it); Gara Iași `way/42729820`; Palatul Braunstein `way/210851179`.

## How
As in brief 132 ("How", all rules and limits) with the spec `docs/specs/landmarks-ten-places.md`: own section at the end (number: 33), own test file, own outline file. New photo budget: 80 Wikimedia Commons requests and 40 MB. Pictures of the owner in `tmp/images/` of the main checkout: read only.
- Floors: GEDTM30 has false rises under large buildings. Set the floor at the front-side ground, as brief 133 did.
- Start from the live releases (links in `viewer/public/towns/` of the main checkout; Iași has the Palace of Culture and Turnul Goliei, Cluj the Orthodox cathedral and Sfântul Mihail).
- After each town: `thumb.webp` may stay the live one. Do not edit the backlog or the activity log: propose lines.
- First view limit 3 MB: read it before and after.

Deliver: releases in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-137/release/<id>`, sheets in `work/brief-137/pics/`, report `docs/briefs/reports/137-landmarks.md`. No push, no upload.
