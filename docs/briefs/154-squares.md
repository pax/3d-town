# Brief 154: squares that are not blank

General rules: `docs/briefs/00-place-rules.md`. Worktree and branch `brief-154`; output in `work/brief-154/`. Contract number v2.67 if you need one.

**Problem.** Pedestrian areas and plazas are drawn as one flat beige surface. It lies over the ground photo, and the detected trees stay off it. Main squares look empty: Bârlad (Piața Victoriei, a garden in reality), Baia Mare (Piața Libertății and the tower square), Buzău (Piața Dacia), Miercurea Ciuc, and others.

**Do:**
1. **Viewer, all towns at once:** where the ground photo is on, a plaza shows the photo too, mixed with its own colour, by the same strength and saturation settings as the ground round it. Take the texture position from the world position, as the terrain does; no new file, no rebuild. Keep the edge of the plaza readable. The looks Rețea and Lut, the photo switched off, and towns without a photo stay as they are. Cars, tents and shadows in the photo are acceptable; the leaned image of a tall building on the square is not: look for it and report where it happens.
2. **Pipeline:** let detected tree crowns stand on a plaza when the detection is good (use the score that exists; do not lower a limit). No tree on a carriageway, on a building or on a monument. Give the rule a `town.yaml` key only if it is wrong for a town.
3. Rebuild **Bârlad** and **Buzău** and compare: only trees on plazas may change. Then check two old cores without a rebuild, in the viewer: Brașov (Piața Sfatului) and Sibiu (Piața Mare). If the photo makes these squares worse, find a limit that is simple to explain, or stop and report.

**Pictures:** before and after for Bârlad, Baia Mare, Buzău, Miercurea Ciuc, Brașov, Sibiu, Cluj, Timișoara: the opening view and one close view of the main square each. Look at them yourself.
**Measure:** frame time and first view bytes in Brașov, before and after.
**Checks:** as in the shared rules; e2e on `fixture`, `barlad`, `brasov`.
