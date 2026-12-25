# Brief 144: Biertan, Prejmer, Saschiz

Owner, 2026-12-24: "we should eventually cover the Siebenburgen villages with fortified churches"; 2026-12-25: "go with details and new places". **Branch:** `brief-144`. Rules: `00-place-rules.md`.

**Known** (report 65, 1 km around the church): Biertan 450 buildings, 96 % height-ready, 8 % of the EUBUCCO area missing in OSM; Prejmer 938, 99 %, 12.3 %; Saschiz 293, 92 %, 12.7 %. Rear barns are missing in OSM. Viscri is the example of a village (`towns/viscri/`, `docs/specs/landmarks-viscri.md`, model `fortified_church`).

**Tasks**, one village after the other, each finished before the next:
1. **Biertan** (`biertan`), 1.5 km. The church exists as our own model (`experiments/biertan/build.py`, `build2.py`): make a light mesh for the town from it, as was done for Făgăraș (`experiments/cetatea-fagaras/town.py`, `mesh-landmarks.md`): hall church, keep and towers, three rings of walls, on the hill. The terrain is 30 m: check that the church stands on its hill and that no wall floats.
2. **Prejmer** (`prejmer`), 1.5 km. The church with its round ring wall and the four-storey granaries inside. A scan is on the disk (`sources/sketchfab-scans/`, CC BY 4.0, credit its author in the release): derive a light mesh or the measures from it.
3. **Saschiz** (`saschiz`), 1.5 km. The church and the separate clock tower, whose roof resembles the one of Sighișoara. The ruin on the hill only if it lies in the window and OSM has its walls.
4. Test for each village if `eubucco_fill` with the rear barns helps or draws slabs: decide from pictures.

Report: `docs/briefs/reports/144-three-villages.md`.
