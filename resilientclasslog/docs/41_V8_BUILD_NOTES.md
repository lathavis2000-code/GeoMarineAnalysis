# 41 V8 BUILD NOTES: Classroom Outcome Model and the 10-year outlook

SYNTHETIC DATA. Research prototype, not validated, not tested with teachers.
Built from `docs/40_V8_OUTCOME_FORECAST_DESIGN.md` into `starter/ai_class_log_v8_proposed.html` (v7 and older files untouched; nothing committed).
File: 353,680 -> 402,042 bytes; 559 changed lines in the diff against v7. ES5 style kept; no network, no eval (`node --check` passes on all six inline scripts).

## 1. What changed, where

Config and reference lists (main script, after `BANDS`)
- `OUTCOME_GOALS`, `OUTCOME_TIP`, `OUTCOME_FORMULAS`, `OUTCOME_COMP` exactly as docs/40 section 1; `OUTCOME_TRUTH` (planted demo values). No other code hard-codes 70, 90, 60 or 85 (targets, tip limits and weights are read from these objects, including in the "How this forecast works" text).
- `TASKS` + `homework`, `final`, `collab`; `RESULT_TASKS` extended; `NOAI_RESULT_TASKS`; `V8_TASKS` (types the old CSVs cannot carry).

Data and storage
- New field `avg` (class average, %): `blank()`, `loadForm()`, `saveEntry()` (parse and the toast `Class average must be a number from 0 to 100.`), `allNone()`, `clean()` (rounds to 1 decimal, drops invalid or non-result), `task` and `use`/none click handlers, `input` handler (`data-i="avg"`, no re-render).
- `KEY = "aiclasslog.v8proposed"`; first run copies (read only) from `aiclasslog.v5proposed` (`V7KEY`, label "v7"), then v2, then v1. Clear all clears only the v8 key and its corrupt copies.
- CSV: `toCSV23(list, events)` + Setup button `exportcsv8` (first in the list); `v8Only()` blanks task/result/basis for homework, final, group work in `toCSV22` and `toCSV`; `validate()` info line; researcher demo CSV (`sbcopycsv`) now v8 format.

Screens
- Log (`resultHtml`, `viewLog`): Class average field on every result; No-AI entry "A result today? (optional)" with the six result chips.
- History (`entrySummary`): `Class average 78%` tag.
- Insights (`viewInsights`): "Results logged" card (`data-results`).
- Resilience: unchanged.
- Forecast (`viewForecast`): `olView(sd, FD)` appended in every state (F-MIN, F-PARTIAL, F-HISTORY, F-RICH, F-DEMO). The short-term cards and their numbers are unchanged (A16 confirms `data-fc4`/`data-fc8` and the Resilience tables equal v7).
- Setup: demo weeks default 60 (`DEMO_DEFAULT.weeks`, `DS.form.weeks`; Clear all resets to it); "For researchers" adds `olResearch(dm)` (planted vs found table + "g found inside the 80% range in K of N").
- Banner `PROPOSED v8`, the migration notice, the Setup footer, the demo text export and the page `<title>` (which still said v6) now say v8.

Model (new block before "value chip"): `olIndex` (classes with entries, Monday week index), `olFit` (exposure H/G, results, gate counts, two-pass closed-form Bayesian regression, 19 parameters, Cholesky), `olPlanVec`, `olStatic`, `olSimulate` (1,000 paths, Mulberry32 seeded by `fnv1a32("v8|outlook|" + source + "|" + classId)`, common random numbers, fixed draw order), `olState` (memo `olidx`, `olfit|<class>`, `olsim|<class>|<planKey>` in the one DER memo keyed by `DS.dv`), `olView`, `olFindings`, `olInfoSheet`, `olHowCard`, `V8`, `resetV8`, `planKey`.
- Plan change: `V8.plan[k] = v; DS.ver++; render()` and focus back on the control. The fit memo survives a plan change; Add/Delete/Generate/Clear demo/Clear all/Undo bump `DS.dv`, so every tab, the outlook included, recomputes from the same `DS.active()`.
- `V8` resets on source switch, Make demo data, New seed, Undo of Clear demo, Clear demo, Clear all, its Undo, and a new outlook classroom.

Viz (`RCLViz`): `svgOutlook`; KEYS `median`, `start`, `goal`; swatches for them; `legendFor(keys, order, labels)` third argument (existing calls unchanged).

CSS: the three allowed layout rules (`.olplan .grid2 select.vsel`, `.olhow summary`, `.olhow ul`), no colour.

Demo generator (`genDemoStart`): `plantOutcomes(c, cid, e0)` after each class's week loop, streams `outcome-school`, `outcome-class`, `outcome`; result `outcome: { dep, gamma, eta, base }`. Every v7 field is unchanged except task/amode/res/rb/avg on result hosts (A16, params 6 x 40 x 7050 rising: 988 entries, use/int/comp/date/sid identical, 407 result hosts, 0 non-host differences).

Test hooks (`#rcltest` only): `RCLApp.outlook.{state, fitAll, simulate, v8, planKey, goals, truth}`, `RCLApp.toCSV23`, `RCLApp.clean`.

## 2. Deviations from the design

1. Year path (3.5): docs/40 smooths `Lbar` and `Fbar` separately. With `Lbar_0 = L0(as logged) != F0`, a fully AI-free plan then gives `L != F` in Years 1 to 2, so R < 100, which contradicts docs/40's own statement and test A3. Built instead: `Fbar` settles toward F* at rate rho as designed, and `Lbar_y = Fbar_y + (L* - F*)`: the plan's AI gap on tasks applies from Year 1. With no student AI in the plan, R = 100 exactly in Years 1 to 10 (A3 passes: all ten years 100; "Now" stays the as-logged value, 98.74). Item 10 of "How this forecast works" says this in plain words.
2. Gate "results" and "free" count the results the model uses (finals with student AI left out).
3. Demo result scheduling order inside a week: final, project, quiz, group work, homework (rarest first, so scarce results find a host); draw order per result documented in the code.
4. `H_obs`, `G_obs` = shares over the class's last 12 weeks that have a lesson.
5. In OL-WAIT/STALE/EMPTY the "How this forecast works" card is shown too (documentation is always reachable).
6. Copy-rule conflicts left as designed and flagged here: the info sheet line "Associations, not causes." (docs/40 8.1) contains "causes", which A24's banned list names; the sub-line "Dependence effect learned from your data: some." (7.5) uses "effect" outside a table column. Both are the designer's exact wording; the user or designer should pick.
7. The model table in card 5 has rows for the 19 terms, noise sd, results per component and finals left out; "Starting value" is shown as "70 (give or take 15)".

## 3. Test results (all headless Playwright 1.63, Chromium)

| suite | result |
|---|---|
| `app_tests/v8_outlook_smoke.mjs` (new) | 31 passed, 0 failed; 0 console errors or warnings; homework heavy moves Year 10 Learning median 77.01 -> 78.50 (Holds up 98.35 -> 96.49) |
| `app_tests/v8_outlook_checks.mjs` (new, A2-A10, A12-A17, A19, A20) | 61 passed, 3 failed: the three docs/40 thresholds A8 beta mean, A8 gamma coverage, A9 (see 4); all [revised] checks pass |
| v7_smoke.mjs on v8 (`v8run_v7_smoke.mjs`, only the file path changed) | crashes at check "I3 empty doc": it reads `localStorage["aiclasslog.v5proposed"]`, which v8 no longer writes (design 2.3). 0 FAIL lines before the crash |
| same, with the storage key also switched (`v8run_v7_smoke_key.mjs`) | 109 passed, 0 failed (v7 on v7: 109/0) |
| v7_clearall_undo.mjs on v8 (`v8run_v7_clearall_undo.mjs`, path only) | crashes at its first check for the same storage-key reason |
| same, with the key switched (`v8run_v7_clearall_undo_key.mjs`) | 16 passed, 0 failed (v7: 16/0) |
| v7_T3_trendcolour.mjs on v8 | 12 passed, 2 failed, identical to v7 on v7 (pre-existing) |
| adv_v6_colour.mjs on v8 | 32 passed, 2 failed, identical to v7 on v7 (pre-existing subject-colour distances) |
| Colour literals (hex, rgb(a), hsl(a)) | v7 123 (74 distinct), v8 123 (74 distinct), multiset identical: 0 added, 0 removed |

Numbers from the checks
- A2: 22 of 22 plan changes (20 select values, 2 toggles) move L50 or R50 at Year 10; each restored exactly.
- A3: homework heavy 78.50 vs none 76.67; everyday heavy R50 94.74 vs none 99.36; all-none R50 = 100 in Years 1 to 10.
- A4: default class pTip is 0 either way, R50 98.35 -> 98.95; all-heavy plan: R50 83.23, pTip 0.299 -> with Redesigned assessments R50 91.35, pTip 0.011.
- A5: Learning band Y1 -> Y10 widens for 4 seeds (about 9 -> 15 points).
- A6, A7, A13 to A17, A19, A20 pass.
- A10 (400 x 60, 102,071 sessions): first outlook 20 to 25 ms, cached 0 ms, plan change 8 to 13 ms (33 to 44 ms wall incl. re-render).
- A8 (50 x 60, rising) per seed, and A9: see docs/40 section 12. In short: the literal precision-weighted mean of beta_homework P3 is 4.2 to 6.1 (fails "within 3 of 10") because classrooms with few or no heavy-AI homework results return the zero-centred prior; the pooled estimate (prior counted once) is 8.6 to 9.3. gamma < 0 in 42/50 at 7050 (passes). gamma 80% coverage 20/50 at 7050 (fails 32; 22 to 40 on other seeds): gamma is weakly identified per class and shrunk toward 0 by design. Flat-world learned k is 0.22 to 0.42 (fails "< 0.2 in 4 of 6"); rising gives 0.10 to 0.36, so k does not separate the worlds. Planted values and priors were not tuned. Revised thresholds with reasons: docs/40 section 12.

## 4. Word counts (same counting rule as the v7 tests)

| Forecast screen | words (whole Forecast root) | of which the outlook |
|---|---|---|
| F-MIN, My data empty (OL-EMPTY) | 57 | 19 |
| F-DEMO, demo 6 x 60 (OL-READY), info and How closed | 211 | 161 |
| same with "How this forecast works" open | 653 | 603 |
| v7 suite states on v8 (40-week demo F-DEMO / real F-RICH / F-MIN) | 196 / 87 / 87 | (v7: 50 / 46 / 38) |

The outlook adds about 160 words when drawn, not the ~120 docs/40 estimated: most of it is the six select labels and values, the three "What your logs show" lines and the two sub lines. Same at 390 and 1280, light and dark.

## 5. Screenshots

`app_tests/shots_v8/` (from `app_tests/v8_outlook_shots.mjs`), each at 390 and 1280, light (l) and dark (d): `outlook_demo_*` (default demo, ready), `outlook_demo_heavyplan_howopen_*` (heavy plan, tipping visible, How open), `outlook_empty_*`, `outlook_wait12_*`, `forecast_demo_full_*` (whole tab). For the section shots only, the test hides the fixed tab bar so it does not cover the section; the app is not changed.

## 6. Open points

- A8/A9 original thresholds fail (section 3); revised thresholds are a proposal for the designer and user to accept or reject.
- Copy conflicts in 2.6.
- At 390 px the five plan selects sit two per row (design `.grid2`), so long values are cut by the native select ("Students, heav..."). The full text shows when the select opens. Single-column at phone width would need a fourth CSS rule (the design allows three).
- The v7 tests that read the storage key `aiclasslog.v5proposed` need the key switched to run on v8; that is the only change they need.
- The default demo's busiest classroom is mostly No AI, so its default outlook is calm (Holds up about 98, Tipping 0%); the plan selects and the heavy-plan screenshot show the range of the model.

## Fix round 1 (builder, 2026-12-03)

These are the lead's decisions on docs/42 (tester, F1 to F16) and docs/43 (reviewer, 1 to 13). Only `starter/ai_class_log_v8_proposed.html` was edited (402,042 to 415,210 bytes, 313 diff lines against the pre-fix copy). v7 and older are untouched. Nothing was committed. All six inline scripts pass `node --check`. The design record is in docs/40 section 12b.

### Map: finding to change

| Finding | Change (or "not fixed: reason") |
|---|---|
| R1, R7, T6 (goals) | Goal 2 is now "Learning without AI" (`freeIndex`: F, target 70). Retention R = 100 F / L is the "Kept without AI" column in the Goal 2 table, a sub-line ("Kept without AI in Year 10: N% of the learning.") and part of the Tipping rule. R is computed explicitly with `OUTCOME_FORMULAS.retentionIndex`, never through Goal 2. Formulas get `{ L, F, comp, compF }`, per kind, null when a kind is not measured. A test swaps Goal 2 to finals only (`s.compF.final`) and back. The info text, the How card, the table captions and docs/40 s1 are updated. |
| R3, T6 (dependence) | `H_s = max(H_every, sum_c w'_c pi_c[heavy])`, then the toggles (`olPlanVec`). As logged uses the logged heavy share of each kind's results. Default demo, tasks all "most of it" with everyday as logged: H 0.47 to 0.75, F Year 10 47.8 to 41.6, Tipping 0% to 89%. Learning still rises (47.8 to 56.0) from AI-assisted scores. The Learning card now says "Scores from work done with AI are counted as logged." How item 9 documents the rule. Side effect: when graded work already carries some heavy AI, Everyday "No AI", "Teacher only" and "a little" can give the same outlook. |
| R2, T11 (gate) | `OL_NEED.avg = 8`, with the progress bar "N more results with a class average". The span bar adds "reached in the week of <date>". The kinds bar says "2 results each". How item 14 is updated. A chip-only class now waits (tested). |
| T5, T13 (years, axis) | Chances by year has rows Year 1 to 10 (an optional `rh: 30` row height for `svgSeemed`; the default 44 is unchanged for v7 charts). Both outlook charts label Now, 1 ... 10, and the labels fit at 390. The y range is fitted to the band and the goal: multiples of 5, at least 10 points, the goal line always inside, clamped to 0 to 100, exposed as `data-ymin`/`data-ymax` on the svg. |
| T1, T16 (demo) | The default outlook classroom is the one with the largest share of student-AI lessons in its last 12 weeks (`olDefaultCls`; ties: more results). The Researcher card uses the same rule. Rising world: `pm = min(.85, heavy x 0.65 x sgm(0.25 (t - mm + 8)))` (was `0.5 x sgm(0.2 (t - mm))`). In the last 12 weeks the heavy share is about 10 to 47% per classroom, and 30 to 47% in the default classroom on seeds 7050, 7051, 7052, 1, 42 and 11. Default demo (seed 7050) is dm4 ELA: H 0.47, Year 10 Learning 51, Learning without AI 48 (goal 70), Kept 93%, Tipping 0.7%, On track 0.1%. The Everyday select reads "As logged (Students: most of it)": its label now uses the last 12 weeks, the weeks H uses. **What changed against v7 (A16, 6 x 40 x 7050)**: flat and falling worlds are fully identical (entries, data-fc4/fc8, both short-term card tables, Resilience tables). In the rising world use, date and sid are identical and data-fc4/fc8 (the AI-use forecast) is equal. `int` differs on 68 of 988 entries and `comp` on 12. So the Resilience "AI in lessons" rows change: A little 39 (20%) to 21 (11%), Half 37 (19%) to 19 (10%), Most 27 (14%) to 63 (32%). "How lessons seemed" changes: All 48/22/30% to 40/29/31%; A little 66/19/16 to 47/27/27; Half 60/16/24 to 72/22/6; Most 9/26/65 to 23/30/47. The short-term "How it may seem" card changes: Logged 48/22/30% to 40/29/31%, Next 4 and 8 weeks 44/27/29% to 38/31/31%. A16 is updated with this reason (docs/40 s12b). |
| T2 (No-AI result) | The class form always shows "Result today? (optional): Quiz / Homework / Project / Final exam / Group work" before the AI choice, with the class average field next to it (one `#avgIn`). It sets the same `form.task`, so it applies whatever the AI choice. "No AI" keeps a chosen result. A No-AI quiz with average 71 is: Quiz, type 71, No AI (the walkthrough counts 6 taps including tab, class and + Another session, down from 9). With nothing chosen, No AI is still one tap. A saved No-AI entry shows Better/Same/Worse and Update entry under the row. |
| T3 | History Delete keeps the entry for 6 s. The toast reads "Entry deleted · Undo" (`undodel`), and Undo puts the entry back at its old place. If that session was logged again in the meantime, Undo does not restore it and says so. |
| T4, T14 | The info sheet (`data-did="ol-info"`) and "How this forecast works" (`data-did="ol-how"`) use `S.open`, so they stay open across plan changes. Escape closes the open outlook info sheet and moves focus to its button. |
| R6, T9, T10, R4 (wording) | All requested texts are in place. Clear all says "You can undo this for a few seconds." Plan options: As logged / No AI / Teacher only / Students: a little / Students: about half / Students: most of it. "About half" is a new middle level: half light and half heavy on tasks, a heavy share of 0.30 for everyday. It needs no new model terms. I chose this over "about half = heavy" because the fit groups logged "About half" with "A little", and mapping it to heavy would also make two options identical. How item 3 and item 9 say both. The info-sheet demo line now says a single class's estimates are pulled toward zero and points to For researchers. The Researcher card adds "Combined over N classrooms: g found X (planted Y); Homework, Students: most of it vs No AI found X (planted 10)." Model-table names and findings use the Log words. |
| T7, R12 | One layout-only rule: `@media (max-width: 480px) { .olplan .grid2 { grid-template-columns: 1fr; } }`. At 390 the selects have 282 px of text space, and the "As logged (...)" labels use the shorter `OL_PAT_S` ("Students: a little or half"). |
| R5 (tests) | A8a and A8b are checks. A8c and the superseded pw-mean and coverage lines are report-only. A8d and A9 are dropped. A8-SBC is added. See docs/40 s12b. |
| R8 | Table captions add "under the stated assumptions". |
| R9 | Documented in How item 4: "The Compared with choice is not used yet", and the usual is the class's middle average of that kind, with or without AI. |
| R10 | Code comment at the second-pass sigma. |
| R11 | Quantiles are now `v[round(p (N - 1))]`, which is symmetric. |
| R13 | Nothing to change in the app. The `_key` v7 suites stay the record. |
| T15 | With one class the button says "Save". |
| T8 (project light vs heavy) | **Not fixed.** The order of Learning across light and heavy comes from the found betas, and a few P3 project results make it noisy. A "few results" note was not on the fix list. |
| T12 (long Log form) | **Not fixed** (not on the list). The new result row adds about 150 px. Save is at y 2711 px at 390 (was 2570). |
| Tipping order oddity | **Not changed** (the lead kept the rule). Because Tipping uses R = F / L, a plan that lifts AI-assisted Learning also lowers R. Example, dm4: quiz light gives Tipping 18.8% and quiz heavy 15.3%, with F equal. |

### Test results after the fixes (headless Chromium, true numbers)

| suite | result |
|---|---|
| `v8_outlook_smoke.mjs` (updated: 13 values per year, `ol-free`) | 31 passed, 0 failed |
| `v8_outlook_checks.mjs` (updated, see docs/40 s12b) | 78 passed, 0 failed |
| `v8_T_walkthrough.mjs` 390 / 1280 (updated: new No-AI flow, `undodel`, R at index 10) | 18 ok, 0 FAIL each |
| `v8_T_demo_plan.mjs` 390 / 1280 (updated: P3 reads R; P5 compares rounded F; C4 reopens after Escape; new C6b) | 44 ok, 0 FAIL each (includes C1 ticks every year, C2 10 rows, C6 How stays open, C11 colour literals identical to v7, C12 CSS variables identical) |
| `v8run_v7_smoke_key.mjs` | 109 passed, 0 failed |
| `v8run_v7_clearall_undo_key.mjs` | 16 passed, 0 failed |
| Console errors and warnings, network | 0 in every run |

Key numbers:
- A2: 27 of 27 plan changes move Year 10, and each restores exactly.
- A8 at seed 7050: pooled beta_hw_P3 9.30 (A8a pass); g < 0 in 48/50 (A8b pass); per-class g coverage 30/50 (report); pooled g -26.1 vs -25.2 planted. Other seeds:
  - 7051: pooled 8.93, g < 0 in 49/50, coverage 30/50.
  - 7052: pooled 9.11, 47/50, 36/50.
  - 1: pooled 9.21, 48/50, 40/50.
  - 42: pooled 8.52, 40/50, 30/50.
- A8-SBC: coverage 0.73 to 0.84 over the 19 terms (n = 200 each). Pass.
- A10 at 400 x 60: first outlook 32 to 54 ms, plan change 14 to 17 ms.
- Word counts: the Forecast tab at the default demo has 259 words (outlook 209), and 840 with How open.

Screenshots (re-taken): `app_tests/shots_v8/` at 390 and 1280, light (l) and dark (d):
- `outlook_demo_*`: default demo, dm4.
- `outlook_demo_heavyplan_howopen_*`: How is opened by a click and stays open through a plan change.
- `outlook_empty_*`, `outlook_wait12_*`, `forecast_demo_full_*`.
- New: `log_result_row_*`.

Test scripts were updated, with each change commented in the script header:
- `v8_outlook_smoke.mjs`, `v8_outlook_checks.mjs`, `v8_T_walkthrough.mjs`, `v8_T_demo_plan.mjs`, `v8_outlook_shots.mjs`.
- Pre-fix copies are in `/tmp/` (not in the repo).

## Fix round 2 (lead, after the independent retest)

Retest finding (docs/42, "Retest after fix round 1", major): with H_s = max(everyday share, graded-work share), choosing heavy AI for one kind of graded work often left Goal 2 unchanged while Tipping rose. Changed `olPlanVec`: H_s = everyday share + (plan graded-work heavy share - logged graded-work heavy share), clipped to 0..1. "As logged" everywhere still gives H_obs exactly. Default demo class, Year 10 Learning without AI: homework none 48.07 vs most of it 44.84; quiz 48.63 vs 43.21; project 48.23 vs 43.99; group work 48.38 vs 45.15. The How card text was updated to match.

Reruns after the change: v8_outlook_smoke 31/0, v8_outlook_checks 78/0, v8_R_retest 28/0, v8_T_demo_plan 390 and 1280 0 FAIL, v8_T_walkthrough 390 0 FAIL, v7 smoke on v8 109/0, v7 clear-all undo on v8 16/0. Console errors 0.
