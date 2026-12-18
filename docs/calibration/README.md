# Brașov floor-count sheet

This sheet has 40 buildings in Brașov. You count the floors and look at the roof of each building. The count shows how good our estimated heights are.

Our height has two parts: the wall up to the eave, and the roof above the eave. The sheet records both parts, each one on its own.

## What you need

- The file `brasov-floor-counts.csv`. Open it in a spreadsheet program.
- A phone with a camera and a map program. Paper works as well.
- About 2 hours of walking. The buildings are in three areas: the old town (16), Șchei (8) and the new centre (16).

## Before you walk

1. The sheet has none of our numbers. Our predictions are in `predictions/` and in the release, not in the sheet. Do not open them before you finish the walk.
2. Do not open `viewer_link` before you fill the row. The viewer shows our height.
3. Print the whole sheet, or keep it on the phone.

## How to find a building

1. Walk to the street in `street_address`. A house number is in the name when OSM has one. Otherwise the name shows the nearest street.
2. On the street, tap `geo_link`. The phone opens its map program at the building. Use this link first.
3. If `geo_link` does not open, use `osm_link` in a browser, or type `lat` and `lon` into a map program.
4. Use `viewer_link` after you fill the row. It needs the dev server at `http://localhost:5173/`. Use it only to check that you had the right building.
5. Stand on the public pavement. Look at the front of the building.

## What you record (5 things)

1. `floors_full`: the number of floors up to the eave.
   - The eave is the line where the wall ends and the roof starts. The gutter is usually there.
   - Count the ground floor. Do not count the basement.
   - Do not count a floor that is inside the roof. Count it in `roof_floors`.
   - Write a whole number.
2. `ground_floor_tall_yes_no`: write `yes` when the ground floor is clearly taller than the floors above it (for example a shop or an arcade). Write `no` when it is not.
3. `roof_type`: write `flat`, `low` or `steep`.
   - `flat`: no visible slope, or a slope you hardly see from the street. A flat roof can have a low wall (parapet) around it.
   - `low`: a sloping roof under about 30 degrees. The slope is gentler than the corner of a square, which is 45 degrees. The roof looks like a small part of the front.
   - `steep`: a sloping roof over about 30 degrees. This includes a roof with a living floor inside it, and a mansard roof.
   - If you hesitate between `low` and `steep`, write `steep` and add the word "unsure" to `note`.
4. `roof_floors`: the number of living floors inside the roof. Write `0`, `1` or `2`.
   - Count a floor in the roof when you see dormers or roof windows for it. Count one floor for each row of such windows.
   - A roof without windows or dormers is `0`.
   - Write `0` for a flat roof.
5. `photo`: the file name of one photo of the facade. Take the photo from the pavement, with the whole building and the roof in the frame. Write the name of the file, for example `IMG_0412.jpg`.

Write a short remark in `note` when something is unclear. Examples: "two buildings in one outline", "new building", "building is hidden", "under repair", "unsure".

Do not change the other columns. Leave the row empty when you cannot see the building. Do not guess.

## Rules for hard cases

- A step down of the street: count from the pavement on the street side.
- A corner building: count from the street named in the sheet.
- Different heights in one outline: record the part that faces the street. Write the other part in `note`.
- A floor that is half under the ground: count it only when you see its windows from the street.
- A building with a roof terrace or a set-back top floor: count the set-back floor in `floors_full` when it has a normal wall. Write "set-back" in `note`.

## How we use the result

1. The script `scripts/fit_calibration.py` reads the filled sheet. It joins our predictions to the sheet by OSM reference (`osm_id`) from a release `buildings.json`. If a reference is missing or matches two records, the script stops and names the reference.
2. It changes your floor count to a wall height. It uses a storey of 3.0 m, and 1.5 m extra for a tall ground floor. It also shows the result for 2.8 m and 3.3 m. The result depends on the storey height. Old-town storeys can be higher than 3 m.
3. It compares this wall height with our eave (`eave_m` in the release). It reports the median error with a 95% interval, and the error by height class and by footprint size.
4. It compares your roof class with our roof class. It reports the share of roofs where we are wrong about flat or pitched.
5. It reports the total height error that follows. This number is only indicative. The sheet records a class of roof, not a roof height in metres.
6. It suggests a correction rule only for the eave. It needs at least 20 filled rows. The best rule must reduce the error by at least 0.5 m. The interval must exclude "no change". The error must have the same sign for a storey of 2.8 m and of 3.3 m. If one condition fails, the script says "No rule advised" and names the failed condition.
7. The owner decides about the rule. The script does not change any town.

Run it with: `python3 scripts/fit_calibration.py docs/calibration/brasov-floor-counts.csv --buildings <release>/buildings.json`

Without `--buildings` it reads `viewer/public/towns/brasov/buildings.json`. The result holds the sha256 of the predictions file and the date.

To test an older model on the same observations, give a snapshot: `--predictions docs/calibration/predictions/<name>.csv`. A snapshot holds the predictions of the 40 buildings (OSM reference, height, eave, roof class, pitch, height method). The file `predictions/legacy-2026-12-15.csv` is the model of the release of 2026-12-15, taken from the old sheet. Its release file no longer exists, so its name has no hash.

After each town rebuild, write a new snapshot: `python3 scripts/he21_sheet.py --snapshot <release>/buildings.json`. The file name is the first 12 characters of the sha256 of that `buildings.json`.

Test the script with: `python3 scripts/fit_calibration.py --selftest`. The sheet is blind: `he21_sheet.py` writes no prediction into it.

## What 40 rows can show

- A median offset of the eave to about ± 1 m.
- A gross slope: our height grows too fast or too slowly with the true height.
- The share of roofs where our flat or pitched shape is wrong.

## What 40 rows cannot show

- A rule for one district. Șchei has 8 rows only.
- A rule for buildings over 18 m. The sheet has none.
- The roof height in metres. The sheet records the class of the roof only.
- A difference between a wrong estimate and a storey that is higher than 3 m. The result for 2.8 m and 3.3 m shows how large this doubt is.

## Notes on the sheet

- The 40 buildings are ordinary buildings with an estimated height (EUBUCCO). There is no landmark in the list.
- Every building has a street front within 10 m, so you can see it from the street.
- The sheet has identity columns (up to `viewer_link`) and the columns for you (`floors_full` to `note`). It has no prediction. Do not add one.
- The snapshot and the release hold `height_m` (ridge), `eave_m` (wall) and the roof class. The script computes the roof rise as the difference.
- All 40 buildings match the release of 2026-12-18 by OSM reference (one record each).
- The areas of the old town, Șchei and the new centre are approximate. They follow distance from Piața Sfatului in the scene, not official borders.
