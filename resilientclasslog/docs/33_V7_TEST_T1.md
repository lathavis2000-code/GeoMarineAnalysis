# 33 V7 TEST T1 (tester 1 of 3): Log + Forecast, Log + Resilience, Forecast + Resilience, Demo mode, screens

SYNTHETIC DATA research prototype. App under test (read only): `starter/ai_class_log_v7_proposed.html`. Nothing else was edited. New files: `app_tests/v7_T1_lib.mjs` (helpers and independent oracles), `v7_T1_A_log_forecast.mjs`, `v7_T1_B_log_resilience.mjs`, `v7_T1_C_cross.mjs`, `v7_T1_D_demo.mjs`, `v7_T1_D2_worlds.mjs`, `v7_T1_E_screens.mjs`, screenshots in `app_tests/shots_v7_T1/`. Headless chromium, Playwright 1.63, fake clock, no network, all browsers closed.

Method: real interactions (clicks, typing, tab switches). Real data was logged through the Log UI (classes added in Setup; AI use, intensity, understanding, flags); the "date control" is the device clock (the Log has no date picker), moved with Playwright's clock plus the `focus` event the app listens to. Every expected number is recomputed in the test from the sessions that were logged (or from the demo entries the page holds), never read from the page's own model. Hooks (`#rcltest`) were used only for speed (demo generate at seed sweeps, `loadMine` fixtures) and every demo setting was also run through the Setup form.

## Results summary

| Suite | Checks passed | Failed | Notes |
|---|---|---|---|
| A Log+Forecast (rising, rising-extreme, falling, flat, sparse) | 708 | 3 (one defect, D1) | |
| B Log+Resilience (46-step ramp, 12-week run, add/edit/delete) | 939 | 8 (one defect, D2) | whole screen recomputed after every saved session |
| C Forecast+Resilience same source (real UI, 4 real fixtures, 6 demos) | 74 | 0 | |
| D Demo (seed 10x4 sizes, 5 sizes, 6 week counts, 3 worlds x 20 seeds, determinism, forms, clear) | 1262 | 1 (calibration, D4) | + D2 worlds script (information) |
| E Screens (17 states x 390/1280 x light/dark) | 288 | 0 | |

## Defects (numbered)

**D1 (major). Trend view band is far narrower than the registered band when the fitted line saturates; q50 can read 0% or 100%.**
Repro (A, real data via Log UI, 12 weeks of 4 lessons, student-AI count per week rising 0..3 of 4): Forecast, Trend view on. Page `data-fc4` equals my hand LinTrend12 (so the code does what the design says), but: trend weekly values 88, 92, 95, 96 %, q50 0.94, band width 0.188 against Recent average band width 0.375. With the last weeks at 4 of 4: trend 96 to 99 %, q50 1.000, band width 0.063 against 0.313. Falling 3,3,3,2,...,0,0,0: trend q50 0.000, width 0.063 against 0.313. Expected (design I12, 3.3): block-1 trend band width >= 0.9 x registered width; "honest predictive band". Actual: 0.19/0.06 versus 0.375/0.31, i.e. an overconfident "likely range 94 to 100 %" from 12 weekly points of 4 lessons. Fails in 3 of 3 monotone real runs; flat data passes (0.563 vs 0.375). In demo (20 classes x 40 weeks, 20 seeds, all worlds) the width criterion held in D, so this hits small or extreme real data. Cause: the delta-method concentration is capped above only (phi) so near 0/1 the beta-binomial collapses. Suggest a width floor equal to the registered band or a minimum concentration tied to nExp.

**D2 (minor). Resilience "AI in lessons" table lists Unknown twice.** Any data with student AI and no intensity: table (closed, read by screen readers) has rows "Unknown 15 14%" and "Unknown (student AI, amount not recorded) 15 14%". Expected one row. Seen in 8 of 8 states with unknown intensity. Source: `lrows` already contains the ux row and `.concat` adds another.

**D3 (minor). Forecast "Now" label versus forecast start when the device week is later than the last logged week.** Log last week only, open Forecast this week: the chart labels the last logged week "Now" and says "Now is the last logged week", but the model (recent average window, block weeks +1..+4, gate S8/R12 windows, trend x-axis) is anchored on the device week (empty). Hand model with the device week matches the page exactly, so numbers are consistent, but "+1" means two weeks after the last point. Inherited from v6 (not a v7 change); the headline copy and aria text do not say so. Also Resilience windows end at the last logged week while the Forecast gate windows end at the device week, so the same "last 8 weeks" can hold different lessons on the two tabs after one empty week (the logged-points window and Resilience window do agree, test C).

**D4 (minor, calibration; design asked testers to calibrate). Design thresholds T1/T2 not met by every seed, and "world" is a weak control at N <= 5.**
Measured (D, D2; seeds 1 to 20, 40 weeks, logged change = mean of last 4 minus first 4 of the 12 plotted weeks):
| Classrooms | rising (design >= +0.15) | flat (|d| < 0.08) | falling (<= -0.15) |
|---|---|---|---|
| 1 | min +0.07, 14/20 meet | -0.37 to +0.64, 9/20 meet | max +0.31 (falls look rising), 14/20 meet |
| 5 | min +0.04, 17/20 | -0.11 to +0.14, 13/20 | max -0.10, 15/20 |
| 20 | min +0.131 (seed 15), 19/20 | -0.056 to +0.074, 20/20 | max -0.151, 20/20 |
| 100 | min +0.152, 20/20 | -0.044 to +0.025, 20/20 | max -0.178, 20/20 |
Trend minus average q50 (20 x 40): rising h4 +0.09 to +0.17, h8 +0.166 to +0.287; falling h8 -0.146 to -0.237; flat h4 |.| <= 0.044, h8 |.| <= 0.076; slope sign correct for all 60. Suggested frozen thresholds for N >= 20: rising >= +0.12, falling <= -0.14, flat |d| <= 0.08; for N < 20 the world is not reliably visible (the user's complaint 1/2 can recur in small demos: a "Falling" 1-classroom demo can show a rising logged line).

**D5 (minor, cosmetic). Count chip has no thousands separator, History does.** Chip "66957 lessons" / "38796 lessons" versus History "66,957 demo entries".

**D6 (minor, cosmetic). Setup "For researchers" and the first Resilience card.** The details summary has no marker, so it looks like a label, not a control. The first Resilience card (AI in lessons) has a blank title row (inherited from v6; the user liked the visuals, so informational). Subjects card draws the 5 largest subjects while the grade list can show a different set (Math shown by grade but not in Subjects in the default demo), inherited.

**Observation (not counted).** From 20 to 400 classrooms the Resilience percentages move by about 1 point and the Forecast band width does not narrow (0.234, 0.227, 0.226 for 20/100/400; design R5 cap). Only the count chip, History/Insights totals and the smoothness of the logged line change, so a user comparing 100 and 400 may still feel "nothing changes". Sizes 1, 5, 20 differ visibly (band .438, .256, .234; "Need" tags gone at 20).

Defect count by severity: blocker 0, major 1 (D1), minor 5 (D2 to D6).

## What passed (against the stated requirements)

- A: progress counts equal what was logged at each checkpoint; gate closed at 9 weeks, still closed at 10 weeks with 14 lessons, opens exactly at 15 lessons (AI chart) and exactly at 15 ratings (both charts; "Can't tell" is not a rating); freshness: 1 empty week open, 2 empty weeks pause with "Log a lesson this week or last week" and button, one new lesson resumes; logged dots (count, week offsets, heights, tips "Week -3: 64% of 25 lessons") match the log; Recent average q10/q50/q90 equals the hand computation (last 6 weeks, Dirichlet(1+c), cap 32, block size median x 4) to 4 decimals in all runs, line flat, real data h4 only; Trend toggle: off after load, hidden at 6 and 7 of 12 weeks, shown at exactly 8, h4 only on real data, band and weekly values equal hand LinTrend12, tag Not tested, legend Logged/Trend/Likely range/Now, caveats present, no direction words, ratings chart identical (`data-trend-effect=none`), toggling back restores the numbers; slope sign right for rising/falling/flat; add, edit (via History then Log form) and delete change the Forecast immediately, `data-ver` bumps on each (and not on the delete arm tap).
- B: after each of 46 saved sessions and at weeks 1, 4, 8, 12 plus add/edit/delete, headline, levels table, visible percents, bar widths, subjects table/bars/widths, effect rows, subject-grade lines and every "Need N" (5 lessons per subject, 8 rated per row/line, R-EMPTY progress at 5) equal the hand counts; older weeks fall out of the 8-week window (total 170 vs window 108).
- C: History = Insights(all) = Resilience total = Forecast total = hand count in real (UI and 4 fixtures) and 6 demos; Resilience window lessons = lessons behind the Forecast points of the same 8 weeks; student-AI count equal; Forecast "Logged" ratings row equals Resilience "All" row; Forecast class filter totals/states/numbers follow the log.
- D: every seed (10 per size, sizes 1/5/20/100) gives a different hash, logged series and (mostly) different forecast; sessions scale with classrooms (165, 841, 3 349, 16 694, 66 957); weeks scale (270 to 1 291) and the plot stays 12 points; three worlds give three different screens at every size; deterministic (same inputs same hash and same text on all six tabs, also after reload); typing does not regenerate ("Not applied yet" hint), nine invalid inputs rejected with an error and no change; "New seed" works; demo gate equals hand (1 classroom x 12 weeks never goes below the gate: F-PARTIAL or F-DEMO in 120 runs, so the "demo too small" screens are unreachable through the UI); Log in demo has no form, injected save/use/allnone/undo clicks and hooks change nothing, storage identical; History has no Edit/Delete; Setup my-data controls disabled; ribbon on all six tabs; clear demo, Undo (same hash), clear all (removes demo); 400 x 60 style generation 177 ms for 400 x 40; no console errors, no network anywhere.
- E: no horizontal scroll, theme applied, no console errors in 68 renders. Only tap-target miss: Setup text inputs 29 px high at 390.

## Word counts (independent counter, inside the screen root, identical at 390 and 1280, light and dark)

R-RICH 50, R-EMPTY 19, R-DEMO 48, F-RICH 45, F-RICH trend 45, F-PARTIAL 37, F-MIN 30, F-EMPTY 30, F-DEMO 49, F-DEMO trend 50, F-DEMO 400 classrooms 49, F-DEMO 1 classroom 40. All inside 35 to 50 except R-EMPTY/F-MIN (below by design); they match docs/32 and the design table. Counting the tab bar adds 6 words (for example F-DEMO 55).

## Screenshots reviewed (all opened)

Composites (390 light|dark, 1280 light over dark) of R-DEMO, F-DEMO, F-DEMO trend, R-RICH, F-PARTIAL, F-MIN, R-EMPTY (390) and mixed-size composites of Log (mine, demo), History, Insights, Setup (demo) and F-DEMO 400, plus A worlds 2x2 and B ramp/weeks. Seen: no overlap or clipping, legends match drawn marks, trend line purple and distinct from the teal average in both themes, "Not tested" tag, SYNTHETIC ribbon and "Illustration" tag. Transient toasts overlap content for 6 s. Full-page captures draw the fixed tab bar mid-page (capture artefact). Not individually opened (generated but only reviewed through the automated checks): composites F-RICH 390, F-RICH-trend 1280, R-EMPTY 1280 (equivalent states were opened at the other width).

## Could not test / limits

- No date picker exists, so back-dating through the UI is impossible; weeks were simulated with the device clock (a back-dated log makes the device date earlier than data, which correctly triggers the "check the date" pause).
- Two-tab storage events, blocked localStorage, midnight rollover, 100 000-row History scroll, screen-reader behaviour, colour-blind simulations, the v6 a11y/colour suites (they target v6) and the real v5/v2 migration were not run (other testers or later).
- Resilience/Forecast numerics were checked against my own implementation of the registered rules read from docs and code; a shared misreading would not show (parity with the Python reference is the lead's suite).
- Trend band honesty at scale (coverage) is not testable here; D1 shows only the width ordering.
- Insights, History and Setup were checked only for totals, tags, read-only behaviour and layout (other testers own them).
