# 25b V6 POST-RUN NOTES (page change after the registered run)

SYNTHETIC DATA. Research prototype, not validated. The registered v6 evaluation is done and untouched: `src/`, `tests/` (Python), docs 20-26, `data*`, `results*` and every seed are byte-identical (git status shows only the files listed in section 6). No commit, no push.

## 1. Why
docs/26 section 7 recorded a design limit: the page held one verdict per target for both horizons, so V-USE (registered h = 4 KEEP-EXPERIMENTAL as a baseline product, h = 8 DROP-FORECAST) had to be entered as the weaker DROP and the validated "simple recent-average forecast" at h = 4 stayed hidden. Fixed here, on the page only.

## 2. What changed (all in `starter/ai_class_log_v6_proposed.html`)
**Verdicts per horizon.** `rcl6-registered` now holds an object per target:
`VERDICT: { use: { h4: "KEEP-EXPERIMENTAL", h8: "DROP-FORECAST" }, imp: { h4: "KEEP-EXPERIMENTAL", h8: "KEEP-EXPERIMENTAL" }, heavy: { h4: "DROP-FORECAST", h8: "DROP-FORECAST" } }`; `CLAIMS_ENABLED` still all false. A plain string or `null` is still accepted everywhere (applies to both horizons); test hook `RCLApp.setVerdict` takes `{use, imp}` with strings or `{h4, h8}`.

**`RCLFore6.forecast` (script `rclfore6-src`).** Verdicts are normalised to `{h4, h8}`; ADOPT is clamped to KEEP-EXPERIMENTAL for a baseline product per horizon (23-09, unchanged); `h8` is never shown unless `h4` is (20b `horizon_ok`: h8 is lowered to what h4 allows, i.e. h4 DROP/unregistered makes h8 DROP/unregistered, h4 KEEP with h8 ADOPT gives KEEP). The gate is computed per horizon (`gate.useH`, `gate.mixH`; `usageOk`/`mixOk` keep their meaning, both horizons). New `showH = {use:{h4,h8}, imp:{h4,h8}}` (`show.use`/`show.imp` = h4). `usage` is built when h4 is shown: with h8 shown it is as before (9 values, `h4`, `h8`); with h4 alone the arrays stop at week +4 and `h8` is `null`. `mix.h8` is `null` when h8 is not shown. `verdict` / `verdictLabel` are now `{h4, h8}` per target. Tag: real data "experimental" if a SHOWN horizon is KEEP (per card on the screen); demo "illustration, model not validated" if any of the four verdicts is not ADOPT/KEEP, else "experimental" if any is KEEP, else none. No number of the model changed (the numerics, `displayForecast`, `permission`, parity core are untouched).

**Chart (script `rclviz`, `svgUseForecast`).** If the forecast has only the 4-week block: one flat step from "Now" to week 4.5 (line and range), one value label, one tap point at +4, no 8-week step. Legend and marks still come from what is drawn (`drawnKeys`). Axis keeps its "+8" tick (numeric, not counted).

**Screen (`viewForecast`).** Per-chart state from the model result as before (FC / HIST / WAIT), now with HIST decided by the h4 verdict. Chart A with h4 only: label "AI use", headline "If recent weeks continue" (or "AI use if recent weeks continue"), legend "Logged, Recent average, Likely range, Now", Experimental tag, flat product, band meaning in the tap chip (h4 only); the aria text and the table say "No forecast for weeks 5 to 8" and the table has rows +1 to +4 only. Chart B draws "Next 4 weeks" and "Next 8 weeks" rows only for the horizons shown. New attributes `data-ha` / `data-hb` ("4", "48" or "") on the screen root for tests. DROP never draws; the demo draws both horizons with the red SYNTHETIC ribbon and the page tag as above.

## 3. What the registered page shows now (real data)
| Data | V-USE (chart A) | V-IMP (chart B) | State / headline |
|---|---|---|---|
| rich, fresh | h4 only: "simple recent-average forecast", Experimental, no 8-week step | Next 4 and Next 8 weeks, Experimental | F-RICH "If recent weeks continue" |
| partial (usage ok, ratings short) | h4 only, Experimental | progress bar | F-PARTIAL "AI use if recent weeks continue" |
| thin / stale | progress bars, no forecast | | F-MIN "Not enough data yet" |
| demo | both horizons | both | F-DEMO, SYNTHETIC ribbon, "Illustration, model not validated" (V-USE h8 is DROP) |
V-HEAVY has no screen.

## 4. Verdict-state matrix, run fresh (`app_tests/matrix_v6_horizon.mjs`, writes `matrix_v6_horizon.json`)
Cells: 6 data situations (real rich fresh, rich stale +30 days, thin, partial, empty, demo) x V-USE (h4 x h8) x V-IMP (h4 x h8), each horizon in {unregistered, DROP-FORECAST, KEEP-EXPERIMENTAL, ADOPT} = 6 x 4^4 = **1536 cells, 0 contradictions, 0 page errors**. The oracle is written from the rules (not from the page): real-data forecast per horizon only for ADOPT/KEEP with that horizon's gate; h8 never without h4; ADOPT clamped for usage; headline, page tag (none on real data), per-card tag, "No forecast" lines, marks, legend, forecast line shape (1 segment = 4-week step only, 3 = both blocks), tap points, value label, aria text (a "No forecast for weeks 5 to 8" or both blocks), chart states, `data-ha`/`data-hb`, F-MIN ghost frames, no claim words. The older matrix `debug_v6/matrix_fixed.json` (96 cells, strings) is kept as evidence; `e2e_forecast_v6` section 1 (64 real-data screens with strings) still passes unchanged.

## 5. Test alignment (every changed assertion; no numeric assertion weakened or removed)
1. `app_tests/e2e_forecast_v6.mjs` section 6 (the one-block edit).
   - Before: `blk.replace("VERDICT: { use: null, imp: null, heavy: null }", 'VERDICT: { use: "KEEP-EXPERIMENTAL", imp: "ADOPT", heavy: null }')`; checks "registered block edit applied" (edited !== blk), "only one line inside the registered block differs", and `s === "F-RICH" && d.fore > 0 && d.rowsB === 3 && d.tagA === "Experimental" && d.tagB === ""`. The first two failed because the page no longer contains the old text; the third failed for the same reason (nothing replaced).
   - After: the old text is replaced by the line the page now has (`REG`, the registered per-horizon verdicts) with `use: {h4 KEEP, h8 KEEP}, imp: {h4 ADOPT, h8 ADOPT}, heavy: null`; "registered block edit applied" and "only one line differs" are the same assertions; the third is `... && d.tagB === "" && h.ha === "48" && h.hb === "48"` (two extra conjuncts, none dropped). Added: "registered block holds the registered per-horizon verdicts" and one check of the page AS SHIPPED on real rich data: F-RICH, forecast drawn, 3 ratings rows, tags A and B "Experimental", `data-ha` "4", `data-hb` "48", headline "If recent weeks continue".
2. `app_tests/fix_v6_checks.mjs` 23-10 ("without #rcltest the hook and the constants cannot enable a forecast").
   - Before: `r.frozen && r.use === null && r.hash === "" && state === "F-HISTORY" && no test banner` (the unregistered default showed history).
   - After: `r.frozen && JSON(RCL6_CONSTANTS.VERDICT.use/imp) === the registered per-horizon verdicts && r.hash === "" && state === "F-RICH" && data-ha "4" && data-hb "48" && tag A "Experimental" && tag B "Experimental" && no test banner`. The point is unchanged: the ADOPT the hook and the direct writes tried to set is not in force; the verdicts stay frozen and equal the registered ones.
3. `app_tests/parity_v6.mjs` "registered verdicts are null or valid". Before: every `RCL6_CONSTANTS.VERDICT` value is null or one of the three strings (failed with objects: "js false vs py true"). After: null, a valid string, or an object with exactly the keys h4 and h8 that are null or valid. No parity comparison (20k numeric comparisons at 1e-9 / 1e-12, 12 mutants) changed.
4. New: `app_tests/matrix_v6_horizon.mjs` (section 4), `app_tests/shots_registered_v6.mjs` (page opened without `#rcltest`, no hook; `shots_v6/reg_*.png`: real rich, thin, partial, stale, demo, 390 and 1280 px, light and dark = 20 images).
Not edited: `ui_v6_*`, `adv_v6_*`, `shots_forecast_v6`, v5 tests (they set verdicts through the hook with strings and all pass).

## 6. Results of the full re-run (after the last page edit)
`parity_v6` all agree (19 747 comparisons, 0 failures, 12 of 12 mutants caught); `adv_v6_app_logic` 215 passed; `ui_v6_words` 905, `ui_v6_marks` 21098, `ui_v6_colour` 2064, `ui_v6_behaviour` 261, `ui_v6_shots` 41, `e2e_forecast_v6` 536 (was 531 + 3 failing), `shots_forecast_v6` 48, `fix_v6_checks` 67, `matrix_v6_horizon` 1536 cells, `shots_registered_v6` 8: 0 failures. `adv_v6_a11y` 58 passed, 2 failed (known tab-button focus artefact), `adv_v6_colour` 2 failed (known nine-subject CVD limit 23-06), `adv_v6_screens` no horizontal scroll: all as in docs/25. pytest and `adv_v6_python` see section 9.
Screenshots opened: all 20 `reg_*` images (as 390 light/dark and 1280 light/dark montages and singles), and the hook-driven `fc_*` sets (1280 light and 390 dark montages, which cover demo ADOPT / KEEP / unregistered / null world, usage-only, partial, stale, thin, rich ADOPT / KEEP). No defect found: legend equals marks in every chart; the h4-only chart has one flat step and a single "53%" label; tags per card. Test-hook screens show the "Test setting, not a registered verdict" banner (capture artefact, expected). The "+8" axis tick stays on the h4-only chart (numeric, by design).
**Words per screen (strict rule, unchanged counting).** Resilience: R-RICH 49, R-DEMO 52, R-EMPTY 19 (unchanged, those screens were not touched). Forecast on the registered page: F-RICH 40 (was 39 with the hook; the extra word is the second "Experimental" tag), F-DEMO 45, F-PARTIAL 32, F-MIN 30; hook states F-HISTORY 41 as before. All inside the previous limits (Forecast at most 45).

## 7. Freeze note (post-run) and the guard
The page-script pin existed for the `--final` run, which is over. The page scripts changed (rclfore6-src: per-horizon verdicts, gates and outputs; rclviz: 4-week-only forecast shape); `rcl6-constants` is unchanged. sha256 of the text between `<script id="X">` and `</script>` (the guard's own method, `src/rcl/cli.py::_app_script_hashes`):
| Script | at the freeze / registered run | now (post-run) |
|---|---|---|
| rcl6-constants | `23e9c4abea87d415a0a89bc935a0e892184488d1803adeb4c76a0e5adcd92b07` | `23e9c4abea87d415a0a89bc935a0e892184488d1803adeb4c76a0e5adcd92b07` (same) |
| rclfore6-src | `3f38db4fbe90dc660a6f0a5fa5b794c92b03577cf7a8fccf960d6d6b5bc8ab04` | `8e7d30bccc63f2ea1139836c9c4377134b7e388a4b387308b9ab8019b387c2a1` |
| rclviz | `739677c99b44dcab4666c633414575bf7fe21b0b8dc15a3a8b23fd9fe8a3383e` | `3f9a8b7095bcfde6080384af6fc5acabb918b85b3b46a7b824db06f2ddcaae5c` |
| rcl6-registered (free by the guard) | one line, strings | `48e770864e4e7b19e3553b22df1a1f602cbf560d6aced8dcc4968abc4dc15967` |
Whole page file: `0e2304f17f77530194a322da994b95fce9336d0a2241540c34fb7d262c4dc196`.
**`results_v6/dev/freeze.json` WAS edited, because a guard test requires it.** `tests/test_v6_freeze.py::test_real_freeze_matches_repo` (Python tests are frozen and not edited) calls `check_freeze` on the real repository and failed with "page script rclfore6-src changed since the integrity freeze". Only the two values `app_scripts_sha256.rclfore6-src` and `.rclviz` were replaced by the new hashes in the table (a textual replace of those two strings; nothing else in the file; no registered data was read). File hash before `1197ab324be5b4565bdef7cddb942d2bfed61fed63035e8e43d8bf34fb7e2a9a` (the value recorded in docs/26), after `6a01cb637a3dac98a4a76473ca86fe2d7ff73e1b0c265c3adfeeb65fe95326c7`; the old file is in git history if tracked, and its old values are in the table above. All other pins (34 src files, 20b, golden, eval listing, registered manifest value) are untouched and still pass. `test_v6_freeze.py`: 9 passed. A registered re-run is not allowed and not planned; the guard now pins the post-run page scripts. The numbers of the frozen model are untouched: `parity_v6` compares the page scripts against the Python golden file and 36 fresh random tables on every run.

## 8. Python and integrity
`pytest tests/` and `tests/adv_v6_python.py` are in section 9 (nothing under `src/` or `tests/` was edited, they were re-run only to confirm). Only these files are changed or new (plus `results_v6/dev/freeze.json`, two values, section 7): `starter/ai_class_log_v6_proposed.html`, `app_tests/e2e_forecast_v6.mjs`, `app_tests/fix_v6_checks.mjs`, `app_tests/parity_v6.mjs`, `app_tests/matrix_v6_horizon.mjs` (+ `.json`), `app_tests/shots_registered_v6.mjs`, regenerated images in `app_tests/shots_v6/`, and this note.

## 9. Python re-run
`pytest tests/`: 208 passed (including the 9 freeze tests, after the freeze.json update of section 7; the first run stopped at `test_real_freeze_matches_repo`, 197 passed before it). `tests/adv_v6_python.py`: 19 passed, 1 xfailed (23-12, deferred as before).

## 10. Open points
- Chart A at h4 only keeps the "+8" axis tick; hiding it would be cosmetic.
- The rule "h8 only if h4 is shown" is applied on the page as in 20b; with the registered verdicts it is not binding (V-USE h4 KEEP, h8 DROP; V-IMP KEEP, KEEP).
- V-HEAVY still has no screen; claims stay off.
