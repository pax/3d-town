# Historical photos: placing a photo on the 3D scene

For a person who knows the town. You set where the photographer stood (the camera point) and what the photo shows (the subject). Each can be set alone. The catalogue workbook stays the source of truth: this tool only makes a file that the pipeline and the catalogue team can read.

## The loop

1. **Open the tool.** Start the viewer and add `?place=photos` before the `#` of the address, for example `http://localhost:5173/?place=photos#t=brasov`. A panel "Plasarea fotografiilor" shows on the left. Positions that the demo invented do not show: they count as missing.
2. **Choose a photo** in the list. Filter the list: all, without camera point, without subject. Search by code or title.
3. **Place it.**
   - The first click on the map sets the camera point (where the photographer stood).
   - The second click sets the subject. Click the building that the photo shows: the tool stores its OSM reference. Tick "clădirea nu mai există" first for a lost building: the tool then stores the point only.
   - To set only one of them: after the first click press Escape to skip the other. To set only the subject, press "Alege pe hartă" in the block "2. Subiect". "Șterge" clears one point and keeps the other. "Pune din nou" replaces a point.
   - With a camera point and no subject, you can type the direction in degrees from north.
   - The cone shows what the photographer saw. The thin line joins the camera point to the subject.
4. **Work is saved** in this browser, for each town. A reload loses nothing. Another browser or computer starts empty: load the CSV there.
5. **Export.** Press "Exportă CSV". The browser saves `photo-cameras.csv` (UTF-8 with BOM, separator `;`, decimal point). It holds every photo with a camera point or a subject. Press "Încarcă CSV" to load such a file again.
6. **See the result in the viewer.** Save the file as `towns/<town>/overrides/photo-cameras.csv`. Then run in `pipeline/`:
   `uv run python -m pipeline photos ../towns/<town>/town.yaml`
   Reload the viewer (without `?place=photos`), turn on "Fotografii istorice" and look at the cones.
7. **Send the CSV to the catalogue team.** Their next JSON export comes in through `photos-pin`. A value of the catalogue always wins over a value of this file; the `photos` command lists the local values that it replaced.

## Rules and limits

- Columns: `Cod inventariere`, `Lat (punct fotografiere)`, `Lng (punct fotografiere)`, `Direcție (grade)`, `Lat (subiect)`, `Lng (subiect)`, `OSM (subiect)`. The first four are the headers of the catalogue workbook.
- Coordinates are WGS84. The direction is from true north. With both points the tool writes the direction between them.
- The pipeline reads the direction as a direction on the scene grid. At Brașov the grid is turned 0.42 degrees from true north: the cone differs from the line by 0.3 m at 40 m. This is below the accuracy of a bearing from a photo.
- A building subject becomes the centre of the building in the release, not the point that you clicked.
- A click on a roof stores the point of the roof, not the ground below it.
