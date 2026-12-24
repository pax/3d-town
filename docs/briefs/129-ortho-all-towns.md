# Brief 129: the orthophoto ground layer in all existing towns, with the general rebuild

Owner, 2026-12-24: "Why aren't [we] turning this on for all views?" **Base:** `main`. **Branch:** `brief-129`. Local only.
Read: contract v2.35, v2.39, v2.40; `docs/specs/aerial-extractor.md`; the project audit of 2026-12-24, item 5 (backlog and `docs/reviews/2026-12-24-project-audit.md`).

## Scope
Town scenes on `main` with a pinned photo and without `ground_photo`: alba-iulia, braila, brasov, calbor, cluj, craiova, fagaras, galati, herculane, hunedoara, iasi, mandra, miercurea-ciuc, onesti, oradea, ploiesti, radauti, rasnov, sfantu-gheorghe, sibiu, sighisoara, sona, targu-mures, timisoara, viscri.
Not in scope: area scenes, constanta, fagaras-combinat, luxembourg, and the new towns of briefs 125, 126 and 128 (their agents do it).

## Tasks
1. **Audit item 5 first, as its own commit.** In `build.py`, fit the aerial shift from outlines that a landmark edit does not change (before the landmark replacement), then apply the field to the finished buildings. Test: vary one landmark; the shift field and the unrelated roofs stay the same. If this is not a small change, stop and report before the rebuild.
2. Add `ground_photo: true, ground_grade: neutral` to `aerial` in each town of the scope. The layer stays **off at opening** (no `default_layers`): the first view must not grow.
3. Rebuild all towns of the scope into `/Volumes/geana/NAS-devbox/3d-cities/work/brief-129/release/`, from one clean commit. At most two builds at once, `nice -n 10`. Begin with sibiu and onesti, look at them, then do the others.
4. Compare each release with the one linked in the main checkout: building count, heights, shapes, roof colours, trees. Only the roof colours that task 1 explains may change, and the code changes since the old build. List each other difference with its cause. A change of a height or a building count stops the town.

## Checks
pytest (all, in parts); two builds of one town with the same bytes; e2e on six towns (among them onesti, herculane, brasov, oradea); the first view of each town in bytes, with no growth from the photo. One picture for each town with `l=ortho:70`, on one or more contact sheets: look at each one for the fit of the buildings, the colour and haze. Name the towns where the photo looks bad.

## Limits
No download, no viewer change, no contract change (stop and ask if one is necessary), no push, no upload, no change in the main checkout. No edit of the backlog or the log.

## Deliver
Report `docs/briefs/reports/129-ortho-all-towns.md`: table by town (ortho bytes, release bytes, first view, changed roofs, verdict on the photo), checks, limits, proposed backlog and log lines.
