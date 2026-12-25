# Brief 150: faults of the new towns

Owner, 2026-12-25: "go with details and new places". **Branch:** `brief-150` from `ux-2512f`. Rules: `00-place-rules.md`. Read reports 145 and 149 (sections about faults).

1. **Roof override.** `roof_shape: hip|gable` in the overrides has no effect on an outline that the flat rule takes (`roofs.py`). Make a reviewed override win over the flat rule. Towns without such an override give the same bytes: prove it on two towns.
2. **Curtea de Argeș:** the Palatul Episcopal and the Seminary beside the monastery are flat blocks of 20 to 23 m. Find storeys and roof form (photos on Commons, OSM, LMI) and set reviewed values with the source.
3. **Arad:** models of the Red Church (Lutheran) and of Catedrala Sfânta Treime; photos of two sides each. Check the block beside the town hall (`way/222802647`, 28.8 m). Give the fortress its ditch and rampart only if the terrain source or OSM shows them; do not invent. The scene is at 11.63 of 12 MB gzip: say what you save to make room.
4. **Bistrița:** the arcades of Șirul Sugălete as a light model of the ground floor, only on the outlines that belong to it.
5. New Commons budget for each town: 20 requests, 20 MB.

Rebuild Arad, Curtea de Argeș and Bistrița. Report: `docs/briefs/reports/150-new-town-faults.md`.
