# 36 V7 FIX LOG 2 (fixer, round 2 after docs/35)

Edited: `starter/ai_class_log_v7_proposed.html`, `app_tests/` and this note. Not touched: v6/v5/v2/original, src/, tests/, docs 13-35, data, results. The forecast core (`rclfore6-src`, `trendBlock`) is unchanged. No commit, no push. Temporary test copies (`v7_r2_tmp_*`) were deleted; browsers closed.

## Fixes
| Id | Change | Evidence |
|---|---|---|
| D1 MAJOR | Every two-tap button (Clear all, Remove class, Delete entry, Remove rule change, Restore) ignores a second tap within 450 ms of arming (`tooSoon`), keeps the 4 s timeout, shows an armed look (`.btn.armed`: tinted fill, heavy outline, bold) and announces "Tap again to confirm. This cancels after 4 seconds." / "Cancelled. Nothing was changed." in a polite live region `#armLive`. | `v7_R2_checks` (double tap arms only, deliberate tap acts, timeout announces), `v7_V_6_taps` T1/T2 now pass |
| D2 | A Clear-demo tap within 700 ms of an Undo is ignored (the second tap of a double tap lands on that button once the toast is gone); Undo itself already consumed its state. | R2 checks: demo restored once, no second toast |
| D4 | `usable(sd)`: real entries dated after the device date are left out of Resilience and Forecast ("Now", gate, windows), as Insights does; both screens show the Insights line "1 entry is dated after today and not counted here. Check the date on this device, or edit the entry." Demo and canned fixtures are never future; the `setToday` test hook keeps the old clock-behind rule. | R2: forecast numbers identical before/after a Dec 20 entry, note shown |
| D5 | Progress bars name the window: "N more lessons in the last 8 weeks", "N more ratings in the last 12 weeks", "N more weeks". | R2, fix_misc F7 |
| D6 | A save that follows "Edit" on an earlier day returns the Log to today, toast "Saved X (Nov 11). Back on today." (Undo still opens that day). Manual date browsing is unchanged. | R2, V_5 probe |
| D7 | The drawn "Recent average" line, its tooltip, label, table and aria are the registered point forecast: the mean of the predictive (`mean` of `displayForecast`, Python `pred.mean()`; Beta(1,1) + last 6 weeks), clamped inside the band. Band and `data-fc4/8` (q10, q50, q90) are untouched; new `data-line4/8`. Real 20-session story: line 78.6% = (10+1)/(12+2) by hand (median was 87.5%). | R2 oracle; parity_v6 on a temp copy: same 40 intended R3 differences as round 1, all numerics match, mutations caught |
| D8 | Trend view on: one line "Trend view: AI use only" above the ratings legend. | R2 |
| Caption | Sub-title "Share of lessons each week" replaced by "Flat on purpose: last 6 weeks repeated" (default view); in Trend view the sub-title is dropped and the D8 line takes its words. | R2, screenshots |
| D9 | Left as is (R-RICH is 50). | - |
| Complaint 4 | Seed-level school factors in `genDemoStart`, drawn from `hash32(seed,"school")` only: overall AI level (logit shift +-1.0), growth strength (1.0-1.3 of the lo-to-hi drift), heavy share (x0.55-1.5 on "most"), how well lessons go (+-.16 on helped/in the way), subject mix (per-subject logit shift, sd .35, clipped +-.6). For rising/falling the total shift is floored at -0.6 so a low-level school still shows the world's direction. They do not depend on classrooms or weeks, so classes 1..k of a bigger demo are unchanged (prefix stability kept, T1_D passes). Determinism kept. The default demo (seed 7050) looks different from round 1. | below |

## Complaint 4, measured (`v7_R2_seedspread.mjs`, real Resilience screen, rising, 40 weeks, seeds 1-30)
Headline "AI in N of 10 lessons" across seeds: 4..8 for every size 1, 5, 20, 100, 400 (spread 4 lessons of ten, 5 distinct values). "Helped" of the All bar: 14-77 / 20-65 / 21-62 / 25-61 / 26-60 points. Subject bars: a subject's bar differs by 25-55 points across seeds (N >= 5). Trend view slopes with the world for all 30 seeds at 5 and 100 classrooms (rising up, falling down). Same seed: classrooms 20 vs 400, 12 vs 40 weeks, rising vs falling and seed 7 vs 8 all change the numbers (e.g. All effect bar 49 / 46 / 41 / 47 / 43% helped). Worlds (`v7_fix_worlds`): rising >= +0.15 and falling <= -0.15 in 500 of 500 (seeds 1-50, five sizes); flat unchanged in kind (not asserted for N = 1).

## Expectations changed (before -> after), none numeric-weakened
- Two-tap sequences in smoke, T1_D, T2_E/H, T3 commands/edge, fix_misc, V_5: an added 500 ms wait before the second tap (D1); smoke waits 750 ms between Undo and Clear demo (D2).
- fix_misc F7 singular regex allows " in the last N weeks". V_6: counts by buttons (was text match "Remove class", and "20 entries" vs a captured "20 entr"). V_5: same capture bug fixed; "Delete: Undo returns it" now states that a delete has no Undo (documented in docs/35).
- T3 words: R-EMPTY 19 -> 23, F-RICH 45 -> 46, F-PARTIAL 30 -> 38, F-MIN 30 -> 38, F-DEMO 49 -> 50 (window words, caption). Others unchanged.

## Results (final file)
v7_smoke 109/0; T1 A, B, C, D, D2, E exit 0; T2 A, B, CD, E, F, G, H exit 0; T3 commands, edge, forms, words, perf (64/0) exit 0; trendcolour 12/2 (the same two informational fails); V_1-V_8 run, V_5/V_6 notes all ok; fix_misc, fix_trend, fix_worlds (500/500) exit 0; new R2 checks 28/0, R2 seedspread 0 fails. On temporary copies: a11y 58/2 (same two v6 focus artefacts), colour 32/2 (same two nine-subject distances), ui_v6_colour 2100/0, ui_v6_marks 19992/0, parity_v6 as above.

## True word counts (counter of the T3 suite = docs/25, same at 390 and 1280)
R-RICH 50, R-EMPTY 23, F-RICH 46, F-RICH trend 45, F-PARTIAL 38, F-MIN 38, R-DEMO 48, F-DEMO 50, F-DEMO trend 50, tiny demo Resilience 41 / Forecast 48. Verifier's token counter (V_8): real 20 sessions Resilience 69, Forecast 67, Trend 65.

## Screenshots
28 new captures (empty states, real and demo Resilience/Forecast, Trend view, future-date note, armed Clear all, three seeds, 390 light and 1280 dark) and the suites' regenerated shots were viewed; no clipping, overlap or legend mismatch. The seeds 3 / 11 / 25 read 4 / 7 / 6 of 10 with different subject orders.

## Not fixed
D9 title; Delete still has no Undo; the Recent average band cannot narrow with more data (registered cap).
