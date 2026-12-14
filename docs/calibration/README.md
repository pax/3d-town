# Brașov floor-count sheet

This sheet has 40 buildings in Brașov. You count the floors of each building. The count shows how good our estimated heights are.

## What you need

- The file `brasov-floor-counts.csv`. Open it in a spreadsheet program.
- A phone with the viewer, or paper. The viewer link opens the building in the 3D town.
- About 2 hours of walking. The buildings are in three areas: the old town (16), Șchei (8) and the new centre (16).

## How to fill the sheet

1. Walk to the street in column `street_address`. A house number is in the name when OSM has one. Otherwise the name shows the nearest street.
2. Find the building. Use `lon`, `lat` or the `osm_link`. Use `viewer_link` to see which building the sheet means.
3. Stand on the public pavement. Look at the front of the building.
4. Count the floors above the ground. Count the ground floor. Do not count the basement.
5. Count a floor in the roof (attic) only when it has full-size windows or a normal wall. Do not count dormers on a low attic.
6. Write the number in `floors_full`. Use a whole number.
7. Write `yes` in `attic_yes_no` when the roof holds a living floor. Write `no` when it does not.
8. Write `yes` in `ground_floor_tall_yes_no` when the ground floor is clearly taller than the floors above it (for example a shop or an arcade). Write `no` when it is not.
9. Write a short remark in `note` when something is unclear. Examples: "two buildings in one outline", "new building", "building is hidden", "under repair".
10. Leave the row empty when you cannot see the building. Do not guess.
11. Do not change the other columns.

## Rules for hard cases

- A step down of the street: count from the pavement on the street side.
- A corner building: count from the street named in the sheet.
- Different heights in one outline: count the part that faces the street. Write the other part in `note`.
- A floor that is half under the ground: count it only when you see its windows from the street.

## How we use the result

1. The script `scripts/fit_calibration.py` reads the filled sheet.
2. It changes your floor count to a height. It uses 3 m for each floor, 1.5 m extra for a tall ground floor, and a roof allowance.
3. It compares this height with our estimated height. It reports the median error and the error by height class and by footprint size.
4. It suggests a correction rule only when at least 20 rows are filled and the rule clearly reduces the error.
5. The owner decides about the rule. The script does not change any town.

Run it with: `python3 scripts/fit_calibration.py docs/calibration/brasov-floor-counts.csv`

## Notes on the sheet

- The 40 buildings are ordinary buildings with an estimated height (EUBUCCO). There is no landmark in the list.
- Every building has a street front within 10 m, so you can see it from the street.
- The heights in the viewer panel are rounded to 0.5 m. The sheet shows the exact value.
- The viewer link needs the dev server at `http://localhost:5173/`. The `osm_link` works without it.
- The areas of the old town, Șchei and the new centre are approximate. They follow distance from Piața Sfatului in the scene, not official borders.
