# 33 V7 TEST T2 (tester 2 of 3): data sync across Log, History, Insights, Resilience, Forecast, Setup

App under test: `starter/ai_class_log_v7_proposed.html` (read only). Playwright 1.63, headless chromium, clock fixed with `context.clock` (2026-06-17, UTC), no network. Method: model-based. Each test keeps its own list of what it logged or generated and recomputes every expected number itself (`app_tests/v7_T2_lib.mjs`: `expHistory`, `expInsights`, `expResil`, `expForeWeeks`); numbers are never copied from a page. Real data were entered through the real UI (Setup "Add a class", the Log form, History Edit/Delete, Setup Clear all/Restore); large real datasets were written to storage and then loaded by reload (that is the persistence path itself). Demo data were made through the Setup form and "Make demo data". Every check runs after each command without reload and again after reload.

Test files (all in `app_tests/`): `v7_T2_lib.mjs` (library), `v7_T2_A_log_history.mjs`, `v7_T2_B_insights.mjs`, `v7_T2_CD_cross.mjs`, `v7_T2_E_commands.mjs`, `v7_T2_F_visual.mjs`, `v7_T2_G_demo_edge.mjs`, `v7_T2_H_misc.mjs`. Result files `v7_T2_*.result.json`; screenshots in `app_tests/shots_v7_T2/` (58 files).

## Verdict
Counts, dates, classes, tags, flags, minutes, ranges and the demo/real switch are consistent across all six tabs in every case tried (7 000+ assertions, about 7 100 passed). No blocker. One major defect (a rule change can never be removed, inherited from v6) and four minor ones. The user's core complaints (tabs disconnected, clear semantics, seed/size ignored) did not reproduce in my tests.

## Defects

| # | Sev | Title |
|---|---|---|
| 1 | major | A "school rule change" can never be removed (inherited from v6) |
| 2 | minor | Entries without a valid grade band or subject are counted by History and Insights but silently dropped by Resilience and Forecast |
| 3 | minor | Resilience "AI in lessons" table lists the Unknown group twice |
| 4 | minor | Editing an entry gives it a new id and a new timestamp, so it jumps to the top of its day |
| 5 | minor | Future-dated entries count in Insights "Last 7 days" / "Last 30 days" |

**1. Rule change cannot be removed (major).** Repro: Setup, "School AI rule changed", tap "Ban" (a rule is recorded), tap "Remove" on it: it reads "Tap again to remove"; tap again: it still reads "Tap again to remove" and the rule stays (tested with 2 and with 5 taps; storage `events` keeps the rule). Expected: second tap removes it (as for entries, classes). Actual: never removed; only "Clear all data" removes it. Cause (read from code, not edited): the global click handler sets `S.confirm = null` for every action except `confirm`, `del`, `restore` (line 3978) before `case "delevent"` tests `S.confirm === "delev:" + v`, so the second tap can never match. Same line exists in v6 (3797). Test: `v7_T2_H_misc.mjs` H2.

**2. Unclassified entries (minor).** Repro: store 233 entries of which 12 have `band: ""` or `subject: ""` (what v1 or damaged data can produce), open every tab: History 174 total, Insights (all time) 174, Resilience lessons 162, Forecast lessons 162. Expected (design I1): one count; or an explicit note "12 entries without grade or subject are not used". Actual: silent difference of 12. `lessonModel` drops them. Not seen with the app's own Log form or demo data (always classified). Test: E9.

**3. Duplicate Unknown row (minor).** In every state with student AI of unrecorded amount, the Resilience data table ("AI in lessons, last 8 weeks") has the row "Unknown 15 7%" and then "Unknown (student AI, amount not recorded) 15 7%": the same lessons twice, so the visible rows add to more than 100% (39+12+18+14+10+7+7). Cause: `lv` already contains the `ux` row and `tLv` concatenates it again. The drawn bars are correct. Visible on the demo (6 classrooms, seed 7050). Test: lib `checkResil` (first occurrence in every run).

**4. Edit replaces id and timestamp (minor).** Repro: edit an older session from History and Update: the card moves above the other sessions of its day (new `ts`) and its `id` changes (`3j4ikh5785u5` -> `6icrhmm54krr`). Expected: the entry stays where it was; the id is stable. Risk (not tested): a second browser tab holding the old id merges by id and could keep both versions. Test: A2.

**5. Future dates (minor).** An entry dated tomorrow (clock behind, or imported) appears in "Last 7 days" and an entry 7 days ahead in "Last 30 days" (`inRange` has no upper bound). Expected: not counted, or flagged. Test: B2 (noted, not failed).

## Hand-computed Insights check (B1)
Fixture of 11 sessions, today Wed 2026-06-17, worked out by hand before running (entries on 06-17 x3, 06-16, 06-11, 06-10, 06-08, 06-07, 05-19, 05-18, 04-01). Last 7 days (from 06-11, so 06-10 is out): 5 sessions, 3 with AI = 60%, teacher 2 = 40%, students 2 = 40%, minutes 30+15 = 45 m, average 22.5 -> 23, weekly bars Jun 8 = 0, Jun 15 = 45. Last 30 (from 05-19, 05-18 out): 9 sessions, 6 AI = 67%, teacher 44%, students 33%, 150 min = 2.5 h, average 37.5 -> 38, bars May 18 45, May 25 0, Jun 1 0, Jun 8 60, Jun 15 45. All time: 11, 8 AI = 73%, 45%/45%, 155 min = 2.6 h, average 31, six bars May 11 to Jun 15. Per-purpose, task, understanding, by-subject (Science 5 sessions 60%, ELA 100%, Math 67% at all time) and flag counts also hand-computed. The page equalled the hand numbers in every case and the test oracle equals the hand numbers. Boundaries 06-11/06-10 and 05-19/05-18 and the midnight roll-over of a page left open (visibilitychange) behave as specified.

## Coverage

| Area | What was done | Result |
|---|---|---|
| A Log + History | 4 classes added in Setup; 14 sessions over 4 days through the Log form (all use types, intensity, task, purposes, minutes, impression, flags with notes, tool problem, second and third sessions per day, resolved-prompt); after each save: stored fields vs input, History top card, all tabs; edit x2 (incl. to No AI), delete (2 taps, 4 s disarm), delete whole day, Undo, reload; newest first; History cap with n = 0, 1, 199, 200, 201, 450 and "Show 200 more" pager | 1574 pass; defect 4 noted |
| B Log + Insights | hand fixture, 8 boundary cases, 6 random datasets at awkward "today" (Monday, Sunday, month, year, leap day), add/delete via UI, chips 7/30/all, 4 screenshots | 548 pass; defect 5 noted |
| C History + Insights | totals, by-subject sums, any-AI, footer in mine and demo | pass |
| D pairs | History/Resilience/Forecast/Insights lesson counts, window counts, headline numerator, Forecast logged weeks and lessons, Forecast ratings row vs Resilience "All" row, class filter counts (names and subject-grade groups), in My data (thin, 12 weeks, 30 weeks, one entry, stale) and Demo (13 configs: 1x12 to 400x60, seeds 0 to 4294967295, rising/flat/falling) | 2563 pass; defect 3 |
| E commands | add, second session, edit, delete, rename/remove class, generate, change seed/size/weeks/world, New seed, write hooks inert in demo, reload drops demo, Clear demo + Undo, Clear all (mine + dormant demo + corrupt copy, from demo), data after Clear all, ver identical on all tabs | 2177 pass; defect 2 |
| F visual | 390/1280, light/dark, every tab in mine and demo, ribbon iff demo, no horizontal scroll, switch >= 44 px with aria-pressed, header items not overlapping | 120 pass |
| G demo integrity | weekday-only dates, none in the future, unique ids and class/date/session, <= 2 sessions per day, distinct weeks (W-2 when W >= 24), last demo week = last completed week, SYNTH names, determinism (identical text on 4 tabs), prefix (6 of 60), size ratio, 16 rejected and 9 accepted form inputs, typing does not regenerate, double tap, pager reset on switch, two browser tabs, too-small demo texts | 219 pass |
| H misc | backup, Clear all, Restore; rule change; v2 migration; blocked localStorage; class filter vs data changes; timing 400x60 | 642 pass; defect 1 |

Word counts of the two visual screens (strict counter of docs/25, identical at 390 and 1280, light and dark): Resilience My data 42, Resilience Demo 48; Forecast My data 45, Forecast Demo 49, Forecast Demo with Trend view 50. All within 35 to 50.

Timing at 400 classrooms x 60 weeks (102 228 sessions, headless): generate plus Setup render 528 ms; first open of History 104 ms, Insights 112 ms, Resilience 119 ms, Forecast 403 ms, Log 62 ms; "Show 200 more" 143 ms.

Screenshots: I opened `A_cap_201.png` and `B_insights_390d.png` (the bottom tab bar overlapping the middle of the full-page image is a screenshot artefact of the fixed bar, not a defect) and contact sheets made from the Resilience, Forecast, History and Insights shots (demo, 390 and 1280, light and dark): ribbon "SYNTHETIC", source switch, "N lessons" chip, banner "SYNTHETIC DATA, made up, not saved", no overlap, readable. The remaining individual files (Log, Setup, My data variants, trend view, B 1280/390 light) were generated and checked by the automatic scroll-width/overlap assertions but I did not view each one by eye.

## What I could not test
- Two browser tabs editing the same entry (defect 4 risk); only "other tab adds while this tab shows demo" was done.
- Time zones other than UTC and DST; the demo across midnight (anchor stays by design, not exercised).
- Trend view numbers (tester 1/3 scope); colour-blind simulation, the v6 a11y suites, screen readers, Firefox/Safari.
- Memory growth over 20 generate/clear cycles (`performance.memory` not available headless; value NaN).
- v1 migration with real v1 files (only v2 copy tested); whether real v1 data can lack band/subject (defect 2 severity depends on it).
- Individual viewing of every screenshot (see above).
