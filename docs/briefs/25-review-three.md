# Brief 25 — Third independent review: Sighișoara, the scan corrections, nine towns

**For:** Opus. **Read-only on code.** **Output:** `docs/reviews/2026-12-15-opus-review-three.md` (do not commit).

## Scope

Work merged since the review of 2026-12-11: briefs 16, 18, 20, 21, 23 (reports in `docs/briefs/reports/`; brief 20 has no agent report: its agent died, and only the activity log entry and the diff `733f377..7a2a05b` describe it).

## Questions

1. **Brief 20 has had no review at all.** Read its diff. Is the unlit layer correct in both release shapes (schema 1 towns have no sign today: what happens if one gets an unlit part)? Is the wall-polygon rule in `features.py` safe for all towns (what else in the nine towns' data matches `barrier=city_wall` with a building tag)? Do the new landmark values in `towns/brasov/overrides/landmarks.yaml` match `docs/specs/landmarks.md` §23 and the evidence in `docs/evidence/landmark-scan-check.json`?
2. **Sighișoara.** Compare the twelve landmark models with `docs/specs/landmarks-sighisoara.md` and with Wikimedia Commons photos. Open the shots in `/Volumes/geana/NAS-devbox/3d-cities/work/sighisoara-18/shots/`. Rank the five faults a visitor would notice first. Is the citadel hill convincing with 30 m terrain?
3. **Fixes of review two** (`docs/reviews/2026-12-11-opus-review-wide.md`): did M1 to M5 and L1 to L12 land as claimed in report 16? Did anything regress?
4. **The height evidence** (reports 19 and 21): are the conclusions supported? The overseer first told the owner "EUBUCCO is probably too high" and then withdrew it. Is the current statement ("compressed, not shifted; no rule") the right reading? Is the calibration sheet a sound design (sample choice, the fit script, what 40 rows can show)?
5. **Tests.** 29 pipeline tests skip on `main`. Why, and does any skip hide a real check? Which merged behaviour has no test?
6. **The five bare towns** (report 23, shots in `/Volumes/geana/NAS-devbox/3d-cities/work/towns-23/shots/`): the report did not open all shots. Open them. What did it miss? Is `docs/briefs/24-engine-sea-rail-bridges.md` the right next engine work, in the right order, and is any rule in it wrong or underspecified?
7. **Process.** Parallel agents share one Python environment and one `SOURCES.json`; `pipeline/sources.lock.json` picked up pins from several agents. Is the lock file consistent with the volume? What is the smallest change that makes parallel work safe?

## Rules

- Do not modify code, specs, backlog or activity log. Other agents work in `.claude/worktrees/`; leave them alone.
- You may run read-only scripts and tests. Export `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline`, `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache` and `PYTHONPATH=/Users/pax/xdev/l/3d-town/pipeline` first; never run `uv add`, `uv remove` or `uv lock`; do not run a build that writes into the repository. Temp files only under `/Volumes/geana/NAS-devbox/3d-cities/work/review-25/`.
- Commons and Wikipedia are allowed as evidence; no Google sources.
- Each finding: severity (high, medium, low), file and line, what is wrong, how you verified it (ran / read / inferred), the fix in one or two sentences. Separate verified facts from suspicions. Short plain sentences.
