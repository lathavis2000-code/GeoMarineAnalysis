# 34 V7 FIX LOG (fixer)

SYNTHETIC DATA research prototype. Edited: `starter/ai_class_log_v7_proposed.html` (only app file), `app_tests/` (test updates, three new files) and this note. Not touched: v6, v5, v2, the original, `src/`, `tests/`, docs 13-33, data, results. No commit, no push. Every browser was closed; no process was killed except two test runs of my own (a stale batch started before the final test edits).

Inputs read in full: docs 30, 31, 32, 33_T1, 33_T2, 33_T3, the T1/T2/T3 test files and `v7_smoke.mjs`.

## 1. Verdict

All reported defects are fixed (two have a stated residual, section 4). Every v7 suite is green on the final file (section 6), the three registered-numerics checks are unchanged, the strict word budgets hold, no network and no `eval`. The two remaining failures of the re-used v6 suites are the same two failures v6 itself has.

## 2. Fixes (defect, cause, fix, evidence)

### MAJOR T1-D1: Trend view band too narrow when the line saturates; q50 could read 0 % or 100 %
Before (T1, real data via the Log UI, 12 weeks x 4 lessons): rising 0..3 of 4: trend band width 0.188 against Recent average 0.375; last weeks 4 of 4: 0.063 against 0.313; falling: q50 0.000, width 0.063 against 0.313.
Causes: (a) the delta-method concentration is capped above only, so near 0 or 1 the beta-binomial collapses; (b) found while testing the fix: the plain Newton fit of LinTrend12 does not converge on data with no variation (every lesson AI, or none): after 25 steps it ends with a wrong-signed slope (all-AI data gave a falling line, 0.44 median).
Rule now implemented (`trendBlock`, `linFitDamped`, `linLogitSE` in the `rclfore6-src` block of the v7 file; comment above `trendBlock`; also on the info sheet in plain words). For one 4-week block (weeks +h-3 .. +h):
1. each weekly value of the line is clamped to [0.02, 0.98]; mu = mean of the four clamped values;
2. concentration = the baseline's own delta-method concentration at that mu, kept between 1 and the registered cap phi (32 for weeks 1-4, 16 for weeks 5-8); the band is the beta-binomial q10/q50/q90 of the block share (expected size = the registered forecast's);
3. the band must also contain the line's own 80 % interval for the block's mean share: sigmoid(logit(mu) -/+ 1.2816 x SE), SE = standard error of the fitted line's logit at the block's mean week, from the 2 x 2 covariance of the fit; the band is the union of the two intervals (no double counting), limited to [0, 1];
4. the band is never narrower than the registered Recent-average band of the same block: if it is, it is widened on both sides, and what cannot go past 0 or 1 goes to the other side. Width is therefore >= 1.0 x registered (design I12 needs >= 0.9 x);
5. q50 is clamped to [0.02, 0.98]; q10 <= q50 <= q90 always; the "Now" start of the line is clamped the same way.
The fit used by the Trend view is `linFitDamped`: the same ridge-logistic Newton steps, each halved until the penalised log-likelihood does not fall (identical to `linFit` on ordinary data, 16 table/lesson-model comparisons and all hand oracles agree to 4 decimals), and with no variation in the window the slope is fixed at 0 and only the level is fitted. `linFit`, `linAlphaFrom`, `linBinary` (the registered baseline) are untouched. It stays tagged "Not tested"; the info sheet gained one line stating the 2 % / 98 % limits and the width floor; the registered-test numbers on the sheet are unchanged.
After (`app_tests/v7_fix_trend.mjs`, 52 checks): rising 0..3 trend q 0.625 / 0.938 / 1.000, width 0.375 (average 0.375); rising to 4: q50 0.980, width 0.313 (0.313); falling: q50 0.020, width 0.313 (0.313); falling from 4: 0.020, 0.313; flat: width 0.625 against 0.375 (the line's own uncertainty); all AI: q 0.875 / 0.980 / 1.000 and no false fall; no AI at the end: 0.020. Slope signs: rising +, falling -, flat within 0.06 of the average on the real runs. Demos, seeds 1-20, sizes 1 / 5 / 20 / 100, three worlds: 0 band-rule failures, 0 wrong slope signs, minimum width ratio 1.00 (the floor binds in big demos, as the design says it should), trend minus average at weeks 5-8 rising +0.23 to +0.44, falling -0.25 to -0.36, flat -0.19 to +0.17 (N = 1) and within +/-0.07 for N >= 5.

### MAJOR T2: a "School AI rule changed" entry could never be removed
Cause: the global click handler reset `S.confirm` for every action except `confirm`, `del`, `restore` before `case "delevent"` tested it. Fix: `delevent` joins the exempt list (comment added: every two-tap button must be listed). Checked every two-tap button (`app_tests/v7_fix_misc.mjs` F1): delete entry, remove class, remove rule change, restore backup, clear all: tap 1 arms and removes nothing, tap 2 does it; a different action between the taps disarms. Before: `v7_T2_H_misc` H2 failed (three extra taps never removed it); after: passes.

### Minor
| Id | Fix | Evidence |
|---|---|---|
| T1-D2 / T2-3 Unknown twice | the table already had the Unknown row from `lrows`; the extra `.concat` is gone; the caption says "Unknown means student AI, amount not recorded" | T1_B 947/0 (was 939/8), T2 `checkResil` |
| T1-D3 "Now" | one definition, see section 3 | T1_A oracle, F-RICH gap tests |
| T1-D4 demo worlds | see section 3b | `v7_fix_worlds.mjs`, T1_D 1263/0 (was 1262/1) |
| T1-D5 / T3-05 thousands separators | `fmtN` (en-US) for the count chip, Insights counts and footer, `pl()` (so "5,910 sessions", "This removes 214 entries"), researcher stats, progress rows | T2/T3 libs updated, F7 |
| T3-06 plural | progress words ("1 more rating", "1 more lesson", "1 more week") and every "Need N more lessons" table/aria/tip text (`mL`); the chip reads "1 lesson" | F7; T1_B and T2 lib expectations |
| T3-04 researcher panel | heading now "Plain verdict cards for this data (older view, not on the Resilience tab)"; "Not saved anywhere" became "Kept in memory only"; the comment "Testing sandbox" and the screen-reader heading "By grade" no longer exist | T3 words/dead-text sweep 394/0 (was 386, 8 fails in the final-run intermediate state) |
| T1-D6 blank title, summary marker | first Resilience card has a real (screen-reader) title "AI in lessons" via `aria-labelledby`; the "For researchers" and "Class context" summaries show a triangle (CSS marker, no text added) | screenshots, word counts unchanged |
| T3-02 Clear all keeps demo form | `wipeAll` resets `DS.form` to 6 / 40 / 7050 / rising (design C6) | F6: after Clear all the Demo switch makes the default demo, different hash |
| T3-03 / T2-2 entries without band or subject | a note under the heading of Resilience and Forecast (also in the empty and "not enough data" states): "12 entries have no grade or subject and are left out here. Set the class in Setup." with a Setup button; changing a class's grade or subject in Setup now also fills the blanks of that class's older entries (only blanks are filled) | F3, T2 E9 (now asserts History/Insights count all, Resilience/Forecast leave out N and say so), T3 edge M |
| T2-4 edit changes id and timestamp | an edit keeps `id` and `ts`; a new `mt` (edited-at) field moves, used only by the two-tab merge (`mt || ts`) and kept by `clean()`; new entries do not get `mt` | F2, T2 A2 now asserts id and ts kept and History order unchanged |
| T2-5 future dates in Insights | "Last 7/30 days" use `date <= reference day`; a one-line note "N entries are dated after today and not counted here. Check the date on this device, or edit the entry." ; "All time" still counts them (History total stays equal) | F4, T2 B2 now asserts 0 counted and the note |
| T3-07 Insights last 7 days empty for a demo on Fri-Sun | for a demo the reference day is the last demo day (a Friday), shown as "Counted back from the last demo day, Jun 12."; weekly bars end in that week | F5 (viewed on Fri, Sat, Sun, Mon: 7-day count equals the hand count and is not 0) |
| T3-01 performance at 4x | see section 3c | `v7_T3_perf` 64/0 (was 57 with the T3-01 fail) |

## 3. Details

### 3a. "Now" (T1-D3): one definition, written in the code and here
Now = the last week with a logged lesson (a demo: its last week). It is used by: the logged series and its x axis, the Resilience 8-week window, the Forecast gate windows (weeks with lessons, last 8 weeks, last 12 weeks of ratings), the recent-average window and block weeks, the Trend x axis, the ratings "Logged" row. The device date only decides whether Now is recent enough: this week or last week keeps the forecast open, older pauses it (as in v6). When the last lesson is more than one week old the forecast is paused anyway and its progress counts use the 8 weeks that end this week (`nowAnchor`, `nowWeekFor`). Effect on numbers: only a real log with exactly one empty current week changes (v6 counted that empty week in the recent-average window; now it is ignored). All other cases, the Python parity and the registered tables are unchanged. T1_A's oracle was changed to this definition (section 6).

### 3b. Demo worlds (T1-D4)
Cause: independent coin flips per lesson (noise about 0.25 per week at one classroom) and a drift that started late and was gentle. Change in `genDemoStart`: a steeper, later drift (`lo` .06-.14, `hi` .74-.88, steepness .32-.40, inflection W-4 to W-7), and the week's number of student-AI lessons is drawn once (stochastic rounding of share x lessons) and placed on random lessons. The seed still decides everything; prefix stability, determinism, weekday-only dates, <= 2 sessions per day, break weeks and "no retry" are unchanged (T1_D, T2_G, T3 suites). Logged change = mean of the last 4 minus the first 4 of the last 12 logged weeks (the testers' metric):
| Check (`v7_fix_worlds.mjs`) | Result |
|---|---|
| seeds 1-50, sizes 1 / 5 / 20 / 100 / 400, 40 weeks, rising >= +0.15 and falling <= -0.15 | 500 / 500 (N = 1: rising +0.24 to +0.71, falling -0.62 to -0.23) |
| 12, 24, 60 weeks, sizes 1 / 5 / 20, seeds 1-50 | 900 / 900 (worst N = 1 W = 24 rising +0.150) |
| flat (information): |d| < 0.08 | N = 20/100/400 50 / 50; N = 5 49 / 50; N = 1 37 / 50 |
The design's flat threshold cannot be held for one classroom (about four lessons a week); not required by the request, reported in section 4.

### 3c. Performance (T3-01), numbers unchanged
- Generation runs in slices of about 30 ms when classrooms x weeks >= 8000 (`genDemoStart().run(deadline)`), with a "Working. Making demo data: n of N classrooms." card (`#app[data-busy]`, only tabs answer meanwhile). The result is identical to one run (same hash, tested). The hook `RCLApp.demo.generate` stays synchronous.
- The first Forecast of a data set with more than 30 000 sessions draws a "Working" frame first, then prepares the weekly table (stage 1) and the forecast (stage 2) in two tasks.
- Trend toggle: the memo key uses a data counter (`DS.dv`) that the toggle does not move (`DS.ver`, the visible `data-ver`, still moves). 6 ms instead of 285 ms.
- Undo of Clear demo keeps the cleared demo object for the 6 s of the Undo instead of regenerating.
- `tableFromEntries` (208 ms to 120 ms for 400 x 60) parses each date once and no longer sorts every entry; a group takes its cell and policy marker from its earliest (date, session) entry, exactly what the sorted pass gave (old and new output identical on 16 datasets incl. policy changes, shared class names, mixed cells, bad dates; `lessonModel` 56 ms to 12 ms, identical).
- Measured (`v7_T3_perf`, CDP CPU x4, 400 x 60 = 102 071 sessions): longest task 937 ms (before 1068 to 1344 ms: generate 1068, first Forecast 1288, trend toggle 1106 / 1006, Undo 1344). Handler times at x4 now: generate 26, Trend toggle 23 / 19, Undo 447, first Forecast frame 4 ms (then two tasks). Unthrottled the longest task is 161 ms.

## 4. NOT fixed, and why
- T1-D6 blank title (visible): the first Resilience card keeps an empty visible title row (the table button sits there). A visible title ("AI in lessons", 3 words) would take R-RICH from 50 to 53, over the strict budget, and the headline "AI in k of 10 lessons" already says it. It is now a real heading for screen readers. Tell me if the owner prefers 53 words.
- Flat demo for one to four classrooms is not guaranteed flat (section 3b table). The world is a control for rising and falling; the design's flat rule holds from 20 classrooms.
- The unclassified-entries note is the one new state over the word budget: with it, R-RICH reads about 67 words and F-RICH about 62 (17 added words). It only appears with damaged or very old data; normal data keep 50 and 45 (tested). I chose a plain explicit sentence over a shorter one.
- Observation of T1 (20 to 400 classrooms look alike on Resilience and the band width is capped, design R5): unchanged, by design.
- Tap target of Setup text inputs at 390 px (29 px, T1 E): not in the list, left.
- T3 trend-colour distance against the "Helped" blue on another chart (6.1 / 3.7): informational, the marks never share a chart; the two informational fails of `v7_T3_trendcolour` remain.
- Not re-run on a real touch device, Safari or Firefox (headless chromium only), as before.

## 5. Test files changed and every expectation that changed (before, after, why)
New: `v7_fix_misc.mjs` (F1-F8, 52 checks), `v7_fix_trend.mjs` (52), `v7_fix_worlds.mjs` (1 400 world checks). Test libraries now have `idle(p)` (wait until `#app[data-busy]` is gone) in `tab` and the demo helpers.
| File | Before | After | Why |
|---|---|---|---|
| T1 lib `oracleFore` | now = max(last logged week, device week); trend = hand LinTrend12 | now = last logged week unless the device week is 2 or more weeks later; trend = clamp, logit-SE union, registered-width floor, q50 clamp, damped fit, flat-data rule (written again from the rule, not from the page) | D3, D1; the assertion still compares page to hand numbers to 4 decimals |
| T1 B, T2 lib | "Need 1 more lessons" | "Need 1 more lesson" | T3-06 |
| T2 lib | chip "N lessons"; Insights ranges from today without upper bound; demo ranges from today; counts without separators; "(5910 sessions)" | chip with separators and "1 lesson"; `date <= today`; a demo from its last day; separators in big count, footer and subject sessions | D5, T2-5, T3-07 |
| T2 A2 | note "edit replaces the entry id" | assert id and `ts` kept | T2-4 |
| T2 B2 | future entries "COUNTED" (not asserted) | assert 0 counted and the note says "1 entry is dated after today" | T2-5 |
| T2 E9 | counts agree across tabs (failed: 174/174/162/162) | History/Insights count all, Resilience/Forecast leave out the 12 and each says "12 entries have no grade or subject" | T3-03 |
| T2 H2 | three extra taps, removal never happened | tap, tap removes | T2-1 |
| T2 G, T3 forms/perf/libs, smoke, T1 E | fixed waits after "Make demo data" | wait for idle | async demo above 8000 classroom-weeks |
| T3 lib | headline for 0 AI lessons expected "AI in 0 of 10 lessons" | "No AI in lessons" (and 1 of 10 for a tiny share) | tester's own test artefact (T3 section 5) |
| T3 edge M | v1 entries counted by Resilience like History | note with the count and the Setup button | T3-03 |
| T3 words | tiny demo (1 classroom, 12 weeks, seed 1) 37 / 41 words | 41 / 48 | the demo is made differently now (and no longer "too small"); still <= 50 |
| T3 perf | only synchronous handler time | adds "no long task over 1000 ms" (the real freeze measure) | the work is moved out of one task on purpose |
No numeric assertion was weakened: no tolerance was widened and no check was deleted.

## 6. Results, before (docs 33) and after (final file)
| Suite | Before (testers) | After |
|---|---|---|
| `v7_smoke` | 109 / 0 | 109 / 0 |
| T1 A Log+Forecast | 708 / 3 (D1) | 711 / 0 |
| T1 B Log+Resilience | 939 / 8 (D2) | 947 / 0 |
| T1 C cross | 74 / 0 | 74 / 0 |
| T1 D demo | 1262 / 1 (D4) | 1263 / 0 |
| T1 E screens | 288 / 0 | 288 / 0 |
| T2 A log+history | 1574 / 0 (note: id changes) | 1575 / 0 |
| T2 B insights | 548 / 0 (note: future counted) | 552 / 0 |
| T2 CD cross | 2563 / (Unknown row) | 2565 / 0 |
| T2 E commands | 2177 / (E9) | 2181 / 0 |
| T2 F visual | 120 / 0 | 120 / 0 |
| T2 G demo edge | 219 / 0 | 220 / 0 |
| T2 H misc | 642 / 1 (H2) | 644 / 0 |
| T3 commands | 1611 / 2 | 1613 / 0 |
| T3 edge | 1347 / 1 (M) | 1348 / 0 |
| T3 forms | 143 / 0 | 143 / 0 |
| T3 words and dead-text sweep | 386 / 0 | 394 / 0 |
| T3 perf | 57 / T3-01 | 64 / 0 |
| T3 trend colour | 12 / 2 informational | 12 / 2 informational (same) |
| new fix_misc / fix_trend / fix_worlds | - | 52 / 0, 52 / 0, 1 400 / 0 |
| `parity_v6` on v7 (temporary copy) | 19 386 comparisons, 40 intended R3 differences | 19 204 comparisons in this run (a fresh random seed), the same 40 R3 differences (`synthetic=true` no longer bypasses the gate; the Python reference does); all numerics match; mutation checks all caught |
| v6 a11y on v7 (temporary copy) | 58 / 2 | 58 / 2 (the two focus artefacts v6 has: F-MIN, R-EMPTY) |
| v6 colour on v7 | 32 / 2 | 32 / 2 (the two nine-subject distances v6 has: 4.78 light, 6.03 dark) |
| `ui_v6_colour` on v7 | 2096 / 0 | 2106 / 0 |
| `ui_v6_marks` on v7 | 19932 / 0 | 20186 / 0 |
The temporary copies (`v7_fix_tmp_*`) were deleted. After the last page edit (three text strings, one comment) the smoke, T2 F/CD, T3 forms/words/commands/edge and fix_misc suites were re-run; after the last logic edit (`tableFromEntries`, `lessonModel`, two-stage forecast, measured identical) the complete list above was re-run.

## 7. Final true word counts (strict counter of docs/25, identical at 390 and 1280, light and dark)
R-RICH 50, R-EMPTY 19, F-RICH 45, F-RICH trend 45, F-PARTIAL 30, F-MIN 30, R-DEMO 48 (6 classrooms, 40 weeks, seed 7050), F-DEMO 49, F-DEMO trend 50, tiny demo (1 classroom, 12 weeks, seed 1): Resilience 41, Forecast 48. All inside 35-50 where they were; the state with the unclassified-entries note is over (section 4).

## 8. Screenshots
All generated screenshots were opened (contact sheets of the individual files, the composites singly where text matters): the three T1 composites F-RICH 390, F-RICH-trend 1280, R-EMPTY 1280, the other 28 T1 composites and A/B captures, 58 T2 shots (6 tabs x My data/Demo x 390/1280 x light/dark, trend, Insights), 15 T3 shots (400 x 60, tiny demo, Clear-all Setup, researcher panel), 28 smoke shots. Seen and fine: ribbon and switch on every tab, summary triangles on "For researchers" and "Class context", the Insights "Counted back from the last demo day" line, trend band and tag, no overlap or clipping, legends match marks. Only capture artefacts (fixed tab bar mid-page, toasts over content). No visible defect remained to fix.
