# 32 V7 BUILD NOTES (coder)

SYNTHETIC DATA research prototype. File: `starter/ai_class_log_v7_proposed.html` (copy of v6; v6, v5, v2, original, src/, tests/, docs 13-31 untouched). Smoke test: `app_tests/v7_smoke.mjs` (screens in `app_tests/shots_v7/`).

## What changed
- One accessor `DS.active()` ({id, synth, entries, events, classes, ver, params, total}) read by all six tabs; `DS.mine()` only for Log form, Setup classes/events/export/backup, Clear all. A static check in the smoke test confirms no view function reads `D.entries/classes/events`, `V6.demo` or `SB`.
- `DS.ver` bumped by `bump()` (every `writeStore`, demo generate/clear, source switch, class filter, Trend toggle, test hooks, storage event); ONE memo `DER` keyed on ver, source, class, trend, mins, today, verdict, TODAY (`derived(name, fn)`) holds lesson model, Resilience stats, forecast (incl. trend), History order, researcher analysis. `#app[data-src][data-ver]`.
- Unified generator `genDemoV7` (classrooms 1-400, weeks 12-60, seed 0-4294967295, world rising/flat/falling), per-class and per-week streams (`hash32(seed,tag,...)` into `sbRng`), anchored to the last completed week, break weeks when W>=24, prefix-stable, no retries. Old sandbox generator, fixed 100-classroom panel and v6 demo button removed. `#demoStats` + `#demoForm` + "For researchers" details (old planted-vs-recovered tables, computed from the active demo, lazy).
- Source switch "My data | Demo" on every tab, ribbon `.synbanner` iff demo, count chip "N lessons" on Resilience/Forecast. Log read-only in demo (card with stats, "Back to my data", "Demo settings"; write functions and click commands return in demo). History: total line, 200 per page + "Show 200 more", Demo tags, no Edit/Delete. Insights: demo footer. Setup: my-data sections disabled in demo with the note; Clear all stays enabled.
- Clear demo data: 1 tap + 6 s Undo (regenerates from stored params incl. anchor). Clear all: 2 taps, live count line, clears real data, kept corrupt copies, demo, fixture, class filter, trend, UI state, caches; v5 key left as an empty document, v1/v2 keys untouched.
- Forecast Trend view (chart A only): `linFit`/`linAlphaFrom` factored out of `linBinary` in `rclfore6-src` (v7 file only), `trendBlock` adds q10/q50/q90 from the baseline's own capped concentration; weekly line, per-block range rectangle, tag "Not tested", info-sheet lines 1-8 with the design numbers, h4 only on real data, h4+h8 in demo, ratings chart unchanged (`data-trend-effect="none"`), no claims. Toggle shown only when chart A is FC and >= 8 of the last 12 weeks are logged.
- Demo gating (R3): `shownH` and `displayForecast` in the v7 copy of `rclfore6-src` now apply the data-volume gate to synthetic data too (`synthetic` = ribbon, no verdict check).
- DOM contract hooks as in docs/31 2.10 (data-total/rows, data-sessions/range, data-lessons-total/window, data-logged-weeks/lessons, data-view, data-fc4/fc8, #demoStats data-*). `window.RCLApp` now exists only with `#rcltest` (v6 defined it always).

## Deviations from the design (with reasons)
1. Classrooms up to 400 (lead decision), label "Classrooms (1 to 400)"; 400 x 60 = about 102 000 sessions, forecast render about 0.35 s after generation.
2. "By grade" on Resilience kept as a screen-reader-only heading (`.sr`), not removed, so structure survives; visible words cut as designed.
3. Demo rating: v6 `RATE` table plus a mild tilt (0.35 x mean planted purpose delta, capped 0.25) so planted weak purposes remain recoverable in the researcher panel; not in the design.
4. Flags/notes/chips use a simplified per-class bookkeeping (3 % concern, 5 % good) instead of the old sandbox's episode model.
5. `fixEntries("rich")` still uses the legacy v6 demo generator (kept, test-only) so the registered view can be compared with v6 numbers.
6. Design test I12 forbids the word "will"; the design's own range sentence contains "will probably". Copy kept as designed; the smoke test checks rise/fall/increase/decrease/predicts instead.
7. F-MIN header has no class menu (v6 behaviour, keeps 30 words).
8. attachPol skipped when there are no rule changes (same table, faster).
9. Parity: `parity_v6` run against the v7 file (scratch copy of the command, suite untouched): all numerics match (19 386 comparisons); the only 40 failures are the intended R3 change (`synthetic=true` display no longer bypasses the gate, the Python reference does).

## True word counts (strict counter of docs/25; identical at 390 and 1280)
R-RICH 50, R-EMPTY 19, F-RICH 45, F-RICH trend 45, F-PARTIAL 30, F-MIN 30, R-DEMO 48 (6 classes, 40 weeks, seed 7050; design 52, lower because only 1 subject shows "Need"), F-DEMO 49, F-DEMO trend 50, R-EMPTY (demo too small, 1 class 12 weeks) 37, F-MIN (demo too small) 41. F-PARTIAL (30) is below the design's 37 because the fixture's chart A shows no trend toggle there; F-HISTORY not measured. Demo-too-small counts exceed the design (23/38) because the demo still draws a few sections; not budget-critical (<50).

## Smoke test status
`node app_tests/v7_smoke.mjs`: 109 passed, 0 failed (totals agree across tabs, seed/size/weeks/world change numbers, rising/flat/falling Trend slopes (rising +0.17/+0.29, falling -0.11/-0.19, flat +0.04 for 20 classes seed 3), clear demo/undo/clear all, add/delete real session, validation, prefix and determinism, storage untouched by demo, no console errors, no network, 390 and 1280 px, light and dark).

## Known gaps
Thresholds of 3.4 not calibrated over seeds 1-20 (only seed 3 and 7050 checked); colour-blind simulation of the new `--trend` colour (purple) not run through the v6 colour suites (they target the v6 file); a11y suites and the other v6 UI suites not re-baselined for v7; two-browser-tab, localStorage-blocked and midnight edge cases of 5.5 not automated; History at 100 000 rows only checked for speed via the forecast path; "Make demo data" with 400 classrooms blocks the UI for about 1-2 s.
