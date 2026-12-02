# 36 V7 FIX ROUND 2 (forecast chart explains itself)

Input: doc 35 (independent verification, conditional go). Scope of this round: the Forecast "AI use" chart, verifier items D7 and the section 2 note "Does the screen explain the flatness in few words? Not on the chart", and a re-check that the Trend view follows the data. Edited: `starter/ai_class_log_v7_proposed.html` (Forecast view only), `app_tests/v7_T3_words_shots.mjs` (expected word counts), new `app_tests/v7_fix2_caption.mjs`, screenshots in `app_tests/shots_v7_fix2/`. No model, number or registered product changed.

## Change

| Where | Before | After |
|---|---|---|
| Legend, average view | Recent average | 6-week average |
| Legend, Trend view | Trend | 12-week trend |
| Chart subtitle | Share of lessons each week | % of lessons, weekly (pays for the line below) |
| New line under the chart, average view | (none; only the (i) sheet explained it) | "Held flat." and, when the 12-week trend's weeks 1 to 4 value is 10 points or more away from the average, "Held flat; ignores the rise." or "Held flat; ignores the fall." |

The rise/fall cue uses the same LinTrend12 fit the Trend view draws, so the words and the Trend view never disagree. Screen-reader text, the table and the (i) sheet are unchanged (they already named the 6-week window).

## Trend view follows the data (re-checked)

`v7_fix2_caption.mjs`, demo seed 7, 40 weeks, 390 light and 1280 dark, weeks 1 to 4 median:

| Classrooms | Rising: average / trend | Flat | Falling |
|---|---|---|---|
| 1 | 62.5 / 87.5 | 31.3 / 37.5 | 37.5 / 18.8 |
| 20 | 56.5 / 81.9 | 33.1 / 33.9 | 34.2 / 13.6 |
| 200 | 56.3 / 80.3 | 32.7 / 32.9 | 34.3 / 14.7 |

Rising: trend above the average; falling: below; flat: within 1 point (20 and 200 classrooms). `v7_fix_trend.mjs` (seeds 1 to 20, sizes 1/5/20/100): 0 wrong slope signs.

## Word budget (doc 31 section 4.2, T3 counter)

F-RICH 45 (was 45), F-RICH-trend 44 (45), F-DEMO 52 (49), F-DEMO-trend 49 (50), F-MIN-demo 47 (48). F-DEMO in a rising or falling demo is 2 over 50, the same as the R-DEMO 52 accepted in doc 31 R1; in a flat demo it is 48. Accepted because the cue is the one thing the verifier found missing.

## Tests

v7_fix2_caption 92/0 (new), v7_T3_words_shots 394/0, v7_smoke 109/0, v7_fix_trend 52/0, v7_fix_misc 52/0, v7_T1_A_log_forecast 711/0. v7_T3_trendcolour 12/2: the same two colour-blind contrast failures on the unchanged file (pre-existing, not touched here).

## Part 2: double taps (D1 MAJOR, D2)

Cause: every two-tap button (Delete, Remove class, Remove rule change, Restore backup, Clear all data) armed on tap 1 and acted on tap 2 with no minimum gap, so the two clicks of a double tap were tap 1 and tap 2.

Fix (`secondTap`, `TAP_GAP` = 600 ms, next to `armConfirm`): tap 2 counts only 600 ms or more after tap 1; a faster one is ignored and the button stays armed ("Tap again..."), so a deliberate second tap still works. Clear all now keeps what it removed (data, demo, demo form, source) for the 6 s of an Undo toast; Undo writes it back to storage (survives a reload). D2: a tap on "Clear demo data" within 600 ms of Undo is dropped, so a double tap on Undo restores the demo once.

New `app_tests/v7_fix2_taps.mjs` (real double clicks): 16/0 on the new file; on the old file it fails at the first check (a double tap on Clear all wiped 20 entries). Twelve older suites tapped twice with no pause, which is now a double tap: each such pair got a 650 ms wait between the taps (no assertion changed), and `v7_smoke` waits 650 ms after Undo before Clear demo. All green: T1_A 711, T1_B 947, T1_D 1263, T2_A 1575, T2_B 552, T2_E 2182, T2_H 644, T3_commands 1613, T3_edge 1348, smoke 109, fix_misc 52, fix_trend 52, T3_words 394, fix2_caption 92. `v7_V_5_edge` / `v7_V_6_taps` are print-only probes whose own checks compare "20 entr" with "20 entries" and so never pass; their printed output shows the double taps now remove nothing.

## Not in this round

Delete still has no Undo (two deliberate taps are needed). D4, D5, D6, D8 (ratings panel has no trend cue), D9, D10 from doc 35 are open.
