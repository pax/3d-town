# Report 159: Yogyakarta, second push (2026-12-29)

Branch `brief-159` (parts A and B merged). Release: `work/brief-159/release-2/yogyakarta`. Uploaded on 2026-12-29.

## 1. New in the scene

- **Fifteen models** (25 in all; before: 10). Titik Nol: BNI, the old Javasche Bank, Kantor Pos Besar. South: Pasar Prawirotaman. North: Gramedia Sudirman, Grha Sabha Pramana, Masjid Kampus UGM with its minaret. Kraton: Gapura Agung of Taman Sari, four corner bastions, Plengkung Gading and Plengkung Wijilan. The east gate of Taman Sari shows its carved gable. Evidence for each number: `docs/specs/landmarks-ten-places.md` sections 35.2 and 35.3.
- **The wall of the Kraton:** 3,991 m, white, 3.5 m high. OSM maps it as nine long thin buildings, and the old scene drew them as sheds.
- **Heights:** OSM tags of 12 m and more are about twice the real height in this city. A new check (contract v2.69) rejects 216 of 308. In the release 233 records have another height; 15 of them are the new models.
- **Alun-Alun Kidul** is sand with two banyans. Before: a lawn with a grove.
- **Names:** Titik Nol, Pasar Beringharjo, Masjid Kampus UGM, Plengkung Gading.

## 2. Heights of the models against Open Buildings

The highest pixel of the 2.5D raster (1 m) inside or near the outline is an independent check.

| Building | Model | Raster | Judgement |
|---|---:|---:|---|
| Minaret of the campus mosque | 70 m | 69.5 m | agree. OSM says 60 m, press claims of up to 99 m have no source |
| Masjid Kampus UGM | 26 m | 24.9 m | agree |
| Pasar Prawirotaman | 22 m | 23.0 m | agree |
| Gramedia Sudirman | 19.2 m | 19.0 m | agree |
| BNI, tower | 20 m | 13.0 m | the walls agree (12.5 m); the narrow tower does not show in the raster |
| Grha Sabha Pramana | 35.8 m | 23.2 m | **disagree.** Camera fits on two photos give the ridge at 33 to 36 m (aerial) and 34 m (ground; 29 to 42 m over the tried cameras). Both use the plan from Google Earth. The model follows the photos |

## 3. Sketchfab

The models that the owner captured for Gramedia, Tugu, Vredeburg (diorama) and Monjali have no download and no licence. We used the screenshots for proportions only. Many others are CC BY, for example the Javasche Bank and about twenty buildings of Vredeburg (aviena.lovi1902), BNI, Grha Sabha Pramana, Masjid Gedhe and Gereja Kidul Loji. The download needs a login, so none was downloaded. No mesh of another author is in the scene.

## 4. Assumed, or weak

- Bastions and gates of the Kraton: no ground photo. Plain white blocks; parapets and passages are assumed, turrets are left out.
- Rear and side walls of most models. Gramedia: every height comes from a picture of another person's model, and then from the raster.
- Grha Sabha Pramana: about ±15 %.
- Google Earth views of the owner gave plan proportions (Grha Sabha Pramana, bastions) and the sand of Alun-Alun Kidul. A town cannot add a credit line for this yet (known gap, Bârlad).
- Monumen Jogja Kembali stands about 1 km north of the scene, so it is not in it.

## 5. Checks

- **First view: 4.27 MB** (limit 4.5; before this work 4.46). With the new models it was 4.70. Two changes: the far view draws buildings from 140 m² (was 130), and it leaves out triangles of a model under 2 m² without an edge of 5 m (`overview_landmark_skip`). The tiles keep the whole models. `overview.glb`: 3.02 MB gzip.
- Browser checks: `yogyakarta` 202, `fixture-tiled` 228, `fixture` 175, 0 failed. An earlier run failed on the size limit and on missing links to the other towns in this worktree. Vitest 292, `tsc` clean.
- pytest on the merged code: 1,355 passed, 31 skipped. `build.py` changed after that run (the far view setting), so the 18 test files that use it ran again: 209 passed.
- Two builds with the same inputs gave the same bytes, except the build time in `manifest.json`. This was before the far view setting.
- Pictures of 12 views: no page errors, no floating parts seen.
- Not checked: a real phone, the frame time.

Requests: about 40 to Wikimedia Commons (13 photos, several answers 429), about 40 to the Sketchfab API and its thumbnails. No download of source data.
