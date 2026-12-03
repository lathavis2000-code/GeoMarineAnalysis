# 42 V8 TEST REPORT: teacher walkthrough, demo, plan responsiveness, checks

SYNTHETIC DATA. Research prototype. Tester report only: the app was not edited, nothing committed.
App under test: `starter/ai_class_log_v8_proposed.html` (compared with `starter/ai_class_log_v7_proposed.html`).
Browser: Playwright 1.63, headless Chromium, viewports 390x844 (touch) and 1280x900. Clock fixed to Thu 2026-12-03 08:00. Fresh storage on every run, `#rcltest` hash on.

Scripts (all new, in `app_tests/`):
- `v8_T_lib.mjs`: shared helpers (open, tab, a snapshot of all six tabs, screenshots, colour literal count).
- `v8_T_walkthrough.mjs [390|1280]`: T1 teacher morning walkthrough, including 28 weeks of seeded history.
- `v8_T_demo_plan.mjs [390|1280]`: T2 demo, T3 plan responsiveness, T4 checks.
- `v8_T_probe_world.mjs`: probe of demo worlds (heavy AI share and Year 10 per classroom).
- Output: `app_tests/shots_v8_T/*.png` (screenshots, `_390` and `_1280`), `*.json` (raw results and tab snapshots). `wX_crash_390.png` is left over from a script bug fixed during the run. It shows nothing about the app.

Console errors and warnings: 0 in every run at both widths. Network requests: 0.

---

## 1. Findings (numbered, by severity)

| # | Sev | Finding |
|---|---|---|
| F1 | major | The default demo tells a calm story in every classroom. The plan selects say "As logged (No AI)" everywhere and the outlook shows Tipping 0% |
| F2 | major | A No-AI session's result is hard to log: after "No AI" the form disappears and "A result today?" is not shown |
| F3 | major | Delete in History has no Undo |
| F4 | major | "How this forecast works" and the info sheet close on every plan change |
| F5 | major | Year labels: the Chances card shows only Years 1, 2, 3, 5 and 10. Chart axes label only Now, 2, 4, 6, 8, 10 |
| F6 | major (concept) | "Learning" goes up when students use more AI on tasks |
| F7 | minor | Plan selects are cut off at 390 px |
| F8 | minor | Project: "Students, light" lowers "Holds up without AI" more than "Students, heavy" |
| F9 | minor | Clear all says "This cannot be undone." but an Undo toast follows |
| F10 | minor | Log words and outlook words do not match ("A little / About half / Most of it" vs "Students, light / heavy") |
| F11 | minor | The 6-month gate gives no calendar date, and the "kinds of result" bar does not explain its rule |
| F12 | minor | The Log form is long on a phone; Save sits at y = 2570 px at 390 |
| F13 | minor | Outlook charts use a fixed 0 to 100 axis, so plan differences look flat |
| F14 | minor | Escape does not close the outlook info sheet |
| F15 | minor | "Save and next class" label when there is only one class (v7 behaviour) |
| F16 | info | Demo world named "falling" has far more heavy AI than "rising" |

### F1 (major) The default demo is calm in every classroom
- Repro: fresh storage, Setup > Make demo data (defaults: 6 x 60, seed 7050, rising) > Forecast.
- Expected: the default outlook shows a classroom where AI use matters, so the plan visibly matters.
- Actual: the default classroom is `dm2 SYNTH C003 Math`, chosen because it has the most results. All five plan selects read "As logged (No AI)". Year 10: Learning 77, Holds up 98.35, Tipping 0%, On track 89%.
- This classroom is not all No AI (151 of 251 sessions are No AI, 56 light, 10 heavy). The cause is the demo itself: in the default "rising" world, heavy student AI is only 1 to 6% of all sessions in every classroom (4 to 18% in the last 12 weeks; probe `v8_T_probe_world.mjs`). No classroom in the default demo reaches Tipping above 0% under its logged plan. Even the classroom with the most heavy AI (dm4 ELA, 15/262) gives Holds up 96.9 and Tipping 0%.
- Suggest: default to the classroom with the largest recent student-AI share, not the most results. Also consider making the rising world reach a higher heavy share by week 60. Report this to the designer: a design decision, not a code bug.

### F2 (major) No-AI result logging is hidden behind extra taps
- Repro: Log > class > (+ Another session) > "No AI".
- Expected (docs/40 §9 step 4): "No AI (saved in one tap), then A result today? > Quiz > average".
- Actual: "No AI" saves and the view jumps to "All classes logged for today" (with several classes it jumps to the next class). The "A result today?" chips only appear after the teacher taps the class chip again, then the right "Session N" chip. That is 9 taps for the second session, versus 7 for the student-AI homework session, and nothing on screen says the option exists. A teacher who gives a No-AI quiz will most likely never find where to enter its average. This also starves the gate rule "results without student AI".
- Suggest: after a No-AI save, keep the class open for one step with "A result today? (optional)" visible, or add a result chip to the No-AI button area.

### F3 (major) Delete in History has no Undo
- Repro: History > Delete > (wait 0.5 s) "Tap again to delete".
- Expected (the user asked for "Delete one entry and Undo"): an Undo on the toast, as Save, Clear demo and Clear all have.
- Actual: toast "Entry deleted" with no Undo button. The only way back is to log the entry again. Same as v7, but now an entry carries class averages that are slow to type again. Tabs did stay in sync after the delete (see the narrative).

### F4 (major) Explanations close on every plan change
- Repro: Forecast (demo) > open "How this forecast works" and the "i" sheet > change any plan select.
- Expected: they stay open, so a teacher can read the explanation while trying plans.
- Actual: both close (whole-view re-render). The app already has a mechanism for this (`data-did` + `S.open`, used by the Resilience "How" card and the demo "For researchers" card), but the outlook `details` elements do not use it.

### F5 (major vs the user's words) Year labels are not 1, 2, 3 ... 10
- Confirmed. The Chances by year chart has rows Year 1, 2, 3, 5 and 10 only; Years 4 and 6 to 9 are missing. Both outlook charts label the x axis Now, 2, 4, 6, 8, 10.
- All ten years are present only in the tooltips (10 hit points per chart, keyboard navigable) and in the three tables. The tables are hidden behind the table button (`offsetParent` null by default).
- This follows docs/40 §7.5. The user asked for "Year 1,2,3...10", so the designer and user need to decide. A Chances chart with 10 rows and odd-year ticks fits at 390.

### F6 (major, model concept) Students' AI use on tasks raises "Learning"
- Repro: demo dm4 ELA: Homework, Quiz or Project set to "Students, heavy".
- Actual, Year 10 Learning: quiz heavy 57.1 vs none 54.9; homework 56.3 vs 55.2; ALL heavy 57.1 vs ALL No AI 58.2 (about equal). Meanwhile Holds up falls from 100 to 83 and Tipping rises to 56%.
- The Learning index counts AI-assisted class averages at face value, so heavy AI on tasks raises "Learning". This matches the design (the planted betas are positive), but a teacher will read "more AI on homework = more learning". Suggest either a sub-line ("includes work done with AI") or using the AI-free learning (F) as the headline Learning goal.

### F7 (minor) Plan selects are cut off at 390
- At 390 every plan select is 115 px of text space for "As logged (No AI)" (134 px), so it shows "As logged (No"; "As logged (Tea"; "Students, heav..." (screenshot `w07_outlook_section_390.png`). The builder already flagged this (docs/41 §6). Single column below about 480 px fixes it.

### F8 (minor) Project light vs heavy runs the wrong way
- Demo dm4, Year 10 Holds up: project none 97.99, light 95.54, heavy 96.38 (and Learning light 56.15 > heavy 55.61).
- Quiz, homework and group work run in order (none >= light >= heavy). Most likely from few P3 project results (projects every 6 weeks). Counter-intuitive on screen: show "few results" next to a select whose pattern has fewer than about 3 results.

### F9 (minor) Clear all copy contradicts the Undo
- The Setup text says "... This cannot be undone." Clear all then shows "All data cleared. Undo", and Undo restores everything (demo 1523 entries, real data, same `data-y10`). The text is inherited from v7 and should become "You can undo this for a few seconds."

### F10 (minor) Words differ between Log and Forecast
- Log asks "How much of the lesson did students use AI? A little / About half / Most of it". The outlook speaks of "Students, light" and "Students, heavy", and "About half" counts as light; that rule appears only in "How this forecast works" item 3.
- Log task "Quiz / test" vs outlook "Quizzes and tests"; "I used AI" vs "Teacher only".
- A teacher cannot see which log choices make "heavy".

### F11 (minor) The gate gives no date and one rule is unexplained
- On Dec 3 the gate says "25 more weeks of logging (6 months)". That is late May, the end of the school year. A teacher who starts in September sees no outlook until March. This is the user's own rule, but a date ("about 27 May 2027") would set expectations.
- "3 more kinds of result (quiz, homework, ...)" stays at 3 after one homework result: each kind needs 2 results, and the bar does not say so.

### F12 (minor) The Log form is long on a phone
- Student-AI session at 390: Save is at y = 2570 px on an 844 px screen (about 3 screens of scrolling). Order: the tags, the use buttons, the amount, 12 task chips, the result, the class average, time saved, 10 student purposes, understanding, the flag, tool problem, Save.
- The class average field sits mid-form, which is fine. 7 taps plus typing for a result session is fine; the scrolling is the cost.

### F13 (minor) Outlook charts look flat
- The y axis is fixed at 0 to 100. A plan that moves Learning 75 -> 67 or Holds up 97 -> 92 moves the line only a few pixels; the band hugs the top of the chart (`w07_outlook_section_390.png`). The numbers in the sub-line do show the change.

### F14 (minor) Escape does not close the "i" sheet
- Clicking its summary toggles it. Keyboard users must Tab back to the summary.

### F15 (minor, v7) "Save and next class" with one class
- The button label promises a next class that does not exist. Inherited from v7.

### F16 (info) Demo world names
- Same seed, 6 classrooms, share of all sessions with heavy student AI: rising 1 to 6%, flat 4 to 10%, falling 31 to 40%.
- dm2 Year 10: falling gives Holds up 89.2 and Tipping 0.7%; rising gives 98.3 and 0%.
- So "falling" is the world with a risky outlook, and the default world is the calm one. This adds to F1. The names describe the trend, but a teacher reads "rising" as "lots of AI".

### Passed (no finding)
- Six-tab sync after each save, delete, re-log, seeding plus reload, Clear demo, Clear all and Undo.
- Real data stays byte-identical across a demo round trip.
- Demo defaults are 60 weeks / 6 / 7050 / rising.
- Seed, world and classroom changes all change the outlook; seed 7050 again restores it exactly.
- 12-week demo: OL-WAIT with "Add weeks in Setup (26 or more)". 25 weeks: OL-WAIT. 26 weeks: OL-READY.
- All 22 plan changes move the outlook. Reset plan restores exactly.
- Directions:
  - All heavy vs all No AI: Holds up 83.2 vs 100, Tipping 56% vs 0%.
  - Redesigned assessments under all heavy: 92.0 and 11%. Adding foundations: 93.8 and 3%.
  - Everyday: none 99.0 >= light 98.6 >= heavy 93.5.
  - All No AI: Holds up = 100 in every year.
- Colour literals: 123 literals, 74 distinct, identical multiset to v7. CSS custom properties identical.
- Info sheet text is present and opens and closes.
- "How this forecast works" has 15 items, 13.6 px text, 497 words.
- Keyboard: every plan control is reachable by Tab in a logical order. ArrowDown on a select changes the plan and keeps focus. Toggles work with Enter and Space and keep focus. Chart points work with the arrow keys.
- Class average 780 is rejected with the toast and nothing is saved.

---

## 2. Teacher morning walkthrough (narrative)

Day: Thursday 3 Dec 2026, 8:00, 9th-grade biology teacher, new device. The same at 390 and 1280 unless noted.

1. **Open.** Log shows "Add your classes first" and a "Go to Setup" button. Clear.
2. **Setup.** "Add a class": name "Bio P2", Grades 9-12 (already the default), Subject Science, Add class. 5 taps including the tab. Toast "Added Bio P2".
3. **Log, first period.** Bio P2 is preselected. "Students used AI", then "A little", then task "Homework". The result block appears with Worse/Same/Better and "Class average, % (optional)". Tap "Better" ("Compared with: My usual / An AI-free run" appears; I left it, so rb is stored as null), type 78, scroll about 3 screens, then "Save and next class". 7 taps plus typing. Toast "Saved Bio P2 · Undo". Stored: students / little / homework / better / avg 78.
   - History: 1 entry, tags "Students used AI · Homework · Students: a little · Result better · Class average 78%".
   - Insights (Last 30 days): 1 session; "Results logged: Homework: 1 result, class average 78%". It is the last card, after six other cards.
   - Resilience: "Not enough data yet", "4 more lessons in the last 8 weeks".
   - Forecast: F-MIN bars, then the "10-year outlook" in OL-WAIT with five bars: 25 more weeks of logging (6 months), 19 more weeks with a lesson, 11 more results, 3 more kinds of result, 3 more results without student AI.
4. **Second session (No AI quiz, average 71).**
   - Log shows "All classes logged for today". Tap Bio P2, then "+ Another session", then "No AI". It saves at once and the form disappears again (F2).
   - To add the quiz: tap Bio P2, then "Session 2", then "A result today?" > "Quiz / test", type 71, "Update entry". 9 taps.
   - Every tab updated: History 2 entries ("No AI · Session 2 · Quiz / test · Class average 71%"); Insights 2 sessions, 2 results; Resilience "3 more lessons"; outlook "10 more results", "2 more results without student AI".
5. **Typo check.** Edit session 1, type 780, Save: toast "Class average must be a number from 0 to 100." Nothing saved.
6. **Delete.** History > Delete > Tap again to delete (session 2). Toast "Entry deleted", **no Undo** (F3).
   - All tabs went back to the one-entry state: History 1; Insights 1/1; Resilience "4 more lessons"; outlook "11 more results", "3 more results without student AI".
   - I logged it again (the 9-tap path) and all tabs matched the two-entry state again.
   - Undo of a save works: a third "I used AI" session, then Undo on the toast, takes the entries from 3 back to 2 and returns to the Log form.
7. **Six months later (seeded).** I added 68 realistic sessions for Bio P2 to `aiclasslog.v8proposed`, in the app's own entry format: 18 May to 2 Dec 2026, summer break July to mid-August, 3 lessons a week, 40 results (weekly homework, a quiz every 2 weeks, group work every 3, a project every 6, one final), more student AI later in the term. Then reload.
   - History 70 entries; Insights (30 days) 15 sessions, 9 results; Resilience R-RICH ("AI in 4 of 10 lessons"); Forecast F-RICH, outlook **OL-READY**.
   - Years 1 to 10 are drawn. Learning median 76 -> 75; Holds up 97.8 -> 97.3. Plan selects show "As logged (No AI)" except Projects "As logged (Teacher only)".
   - "What your logs show" has 3 lines, e.g. "AI-free results after weeks of heavy unguarded AI were 8 points lower per half of lessons (likely 3 to 13)."
   - Plan response at Year 10, as [Learning, Holds up, Tipping]:
     - base: [75.4, 97.4, 0]
     - Everyday heavy: [67.5, 92.4, 4.3%]
     - Everyday none: [78.2, 99.0, 0]
     - Quiz heavy: [78.2, 93.8, 0]
     - Homework heavy: [76.9, 95.6, 0]
     - Going back to "As logged" restores exactly.
   - Logging one more result today (heavy-AI quiz, 92) changed the outlook on the next Forecast visit, without a reload (Learning 75.35 -> 75.61, Holds up 97.37 -> 96.58).

---

## 3. What a teacher can do on each tab

| Tab | What a teacher can do | Friction seen |
|---|---|---|
| Log | Pick a class; tap No AI (one tap) or I used AI / Students / Both; amount; task (12 chips incl. Homework, Final exam, Group work); result Better/Same/Worse with "Compared with"; class average %; time saved; purposes; impression; flag; tool problem; extra sessions; "No AI in all remaining classes"; Undo a save from the toast | F2 No-AI result hidden; F12 long form on phone; F10 wording; F15 label |
| History | See all entries by day with tags (incl. "Class average 78%"); Edit (loads the average back); Delete (two taps) | F3 no Undo on Delete |
| Insights | Last 7 / 30 days / All time; sessions, % with AI, time saved; purposes, task types, impressions, by subject, flags; new "Results logged" card per kind with average | Results card is last; Task types counts only AI sessions, so a No-AI quiz is missing there (shown under Results) |
| Resilience | Unchanged from v7: AI share by lesson, subjects, impressions, gate bars | none new |
| Forecast | Short-term cards (unchanged); 10-year outlook: pick classroom, set plan (5 selects, 2 guardrail toggles, Reset), read Learning / Holds up charts and sub-lines, Chances by year, What your logs show, tables per card, info sheet, "How this forecast works"; the gate bars while waiting | F4, F5, F6, F7, F8, F11, F13, F14 |
| Setup | Classes (name, grades, subject, context); school rule changes; demo data (classrooms, weeks 12 to 60, seed, world, New seed, Clear demo + Undo, For researchers); checks and exports incl. v8 CSV; backup / restore; Clear all + Undo | F9 copy; demo world names (F16) |

---

## 4. Plan responsiveness table (demo 6 x 60, seed 7050, rising, classroom dm4 SYNTH C005 ELA, the classroom with the most heavy AI)

Year 10 values: Learning median / Holds up median / Tipping chance / On track chance.

| Plan | L50 | R50 | pTip | pOn |
|---|---|---|---|---|
| As logged | 55.52 | 96.89 | 0 | 0.013 |
| Everyday: none / teacher / light / heavy | 58.72 / 58.72 / 58.12 / 51.35 | 99.00 / 99.00 / 98.56 / 93.54 | 0 / 0 / 0 / 0.062 | |
| Quizzes: none / teacher / light / heavy | 54.94 / 54.75 / 56.80 / 57.08 | 97.89 / 98.36 / 94.72 / 94.12 | 0 / 0 / .003 / .004 | |
| Projects: none / teacher / light / heavy | 54.98 / 54.69 / 56.15 / 55.61 | 97.99 / 98.06 / 95.54 / 96.38 | 0 / 0 / 0 / .001 | (F8) |
| Homework: none / teacher / light / heavy | 55.23 / 55.56 / 56.19 / 56.34 | 97.36 / 96.94 / 95.61 / 95.26 | 0 | |
| Group work: none / teacher / light / heavy | 55.28 / 55.47 / 55.86 / 55.75 | 97.33 / 97.01 / 96.27 / 96.18 | 0 | |
| AI-free foundations on | 57.62 | 97.76 | 0 | 0.024 |
| Redesigned assessments on | 58.26 | 98.16 | 0 | 0.033 |
| ALL No AI | 58.16 | 100 | 0 | 0.033 |
| ALL Teacher only | 58.22 | 99.89 | 0 | 0.036 |
| ALL Students light | 59.45 | 96.27 | 0 | 0.042 |
| ALL Students heavy | 57.10 | 83.24 | 0.563 | 0.010 |
| ALL heavy + Redesigned | 59.52 | 92.01 | 0.109 | 0.036 |
| ALL heavy + Redesigned + Foundations | 60.67 | 93.84 | 0.028 | 0.067 |

Notes:
- Everyday "Teacher only" equals "No AI" by design (H = 0).
- Per-task changes move Year 10 only by 1 to 3 points, so the outlook barely moves for any single select. Only Everyday and the all-heavy scenarios show Tipping.

---

## Retest after fix round 1 (retester, 2026-12-03)

Independent check of the fix described in docs/41 "Fix round 1" and docs/40 section 12b. The app and the existing tests were not edited, and nothing was committed. Headless Chromium, no network.

### 1. Suites rerun (true numbers)

| suite | result |
|---|---|
| `v8_outlook_smoke.mjs` | 31 passed, 0 failed |
| `v8_outlook_checks.mjs` | 78 passed, 0 failed |
| `v8_T_walkthrough.mjs 390` / `1280` | 18 ok, 0 FAIL each |
| `v8_T_demo_plan.mjs 390` / `1280` | 44 ok, 0 FAIL each (C11 colours and C12 CSS variables identical to v7) |
| `v8run_v7_smoke_key.mjs` | 109 passed, 0 failed |
| `v8run_v7_clearall_undo_key.mjs` | 16 passed, 0 failed |
| **new** `v8_R_retest.mjs` (390 x 844) | 28 passed, 0 failed |

There were 0 console errors or warnings and 0 network requests in every run. The fixer's key numbers reproduce exactly:
- default demo dm4, H 0.4706;
- Year 10 L50 51.06, F50 47.72, R50 93.44, pTip 0.007;
- A8-SBC coverage 0.73 to 0.84;
- A16 rising-world Resilience diffs as listed in docs/41.

### 2. Audit of the fixer's test edits (diffed against `/tmp/*.orig.mjs`)

| Change | Verdict |
|---|---|
| smoke: data-yK has 13 values, and the `ol-resil` chart becomes `ol-free` | Legitimate. This follows the intended Goal 2 change. |
| checks A3 everyday, A4, A4b and demo_plan P1, P2, P2b, P3: these now read F (index 3) or R (index 10) instead of the old R at index 3 | Legitimate. The direction of each assertion is unchanged, and only the column moved. |
| checks A3 all-none: adds L = F | Strengthened. |
| checks A3 "homework heavy L >= none" becomes report-only | Loosened, but it hides nothing: the assertion still holds (52.55 vs 50.53). It is replaced by "F not above none + 0.25". The 0.25 tolerance was set after seeing the data. The observed excess is +0.05 (47.75 vs 47.70). |
| checks A8: pw-mean within 3 and g coverage >= 32 become report-only; A8c becomes report-only; A8d and A9 are dropped | Loosened, and the pw-mean and coverage criteria **would still fail now** (pw-mean 6.87, coverage 30/50). They had already failed before the fix (docs/43: 3 fails). The reviewer (docs/43 finding 5) recommended the change and the lead decided it. The replacement A8-SBC is a stronger, untunable test, and it passes. I accept this, with the note that the original pre-registered A8 criteria are not met. |
| checks A16: the rising world checks parity on use/date/sid/fc only | Legitimate. The rising world's `int` was changed on purpose (lead decision F1/F16). Full parity is still checked on the flat and falling worlds, and it passes. |
| checks new tests B, G, F, L, C, comp, and the Researcher line; demo_plan C6b; walkthrough W8b | Added checks, which make the suites stronger. |
| walkthrough W5 and W8 | Legitimate. The flow changed: the result row now comes before No AI, and Undo after a Delete now has its own button (`undodel`). |
| demo_plan C4: reopen after Escape | Legitimate. Escape now closes the panel, as intended. |
| demo_plan P5: compares rounded F (`Math.round`) | **Loosened.** Without rounding, P5 would fail for project and homework (light/heavy F 47.75 > none 47.70). This is not a code defect. It hides a design property (see section 4). |

Verdict: no test edit hides a code defect. The two loosenings that matter (A8 and P5) are documented in each script's header and in docs/40 s12b. P5 should state its reason more plainly: in this classroom, per-task choices do not move Goal 2.

### 3. Independent teacher script `app_tests/v8_R_retest.mjs` (390 x 844, no test hash)

This script does not use v8_T_lib or the fixer's helpers. All 28 checks pass:

1. **Setup:** fresh start, then add class "Bio P2".
2. **No-AI quiz:** saved with average 71 in **3 taps plus typing** (Log tab, Quiz, No AI).
3. **Students-AI homework:** saved with average 78 as session 2 (7 taps).
4. **History:**
   - It shows "Class average 71%" and "Class average 78%".
   - Delete, then "Entry deleted · Undo", then Undo restores the same ids in the same order.
5. **Insights:** "Results logged" counts 2: Quizzes and tests 1 (71%), Homework 1 (78%).
6. **Forecast gate:**
   - The state is OL-WAIT.
   - The class-average bar reads "6 more results with a class average" (aria max 8).
   - The span bar reads "reached in the week of May 24, 2027".
7. **Demo:**
   - The Setup demo form defaults to 6 / 60 / 7050.
   - The Learning and Learning without AI charts label Now, 1 ... 10, and every label fits at 390.
   - The Chances card lists Year 1 ... Year 10.
8. **Everyday plan:** Everyday "Students: most of it" gives F50 Year 10 45.06, against 55.43 for "No AI" (lower).
9. **Guardrail toggles** (with Everyday at most of it):
   - Redesigned assessments: F 45.06 to 52.93.
   - Adding AI-free foundations: F 55.06.
   - pTip goes from 0.075 to 0 to 0.
10. **How this forecast works:** opened by a click, it stays open with its text after a select change. Reset restores As logged exactly.
11. **Clear demo:** returns to My data. Every tab (Log, History, Insights, Resilience, Forecast gate bars, Setup) shows exactly what it showed before the demo.
12. **Clear all and Undo:**
    - Clear all (two taps at least 0.6 s apart, because of the `tooSoon` double-tap guard) removes the data, and the Undo toast appears.
    - Undo restores the stored entries byte-identically and every tab, and the data survive a reload.
13. **Console and colours:**
    - 0 console errors or warnings, and 0 network requests.
    - The colour literal multiset is identical between v7 and v8 (123 literals, 74 distinct).

### 4. Remaining blocker or major issues

- **Blockers:** none.
- **Major (design, lead's call; not a code defect): per-task plan selects do not move Goal 2.** Because `H = max(H_everyday, sum w'_c pi_c[heavy])`, a single task kind set to "Students: most of it" cannot raise H above the everyday share in the default demo classroom (H_every 0.47). For example, Homework "most of it" against "No AI" in dm4 at Year 10:
  - Learning without AI: 47.75 vs 47.70 (unchanged);
  - Learning: 52.55 vs 50.53 (up);
  - Tipping: 10% vs 0.1% (up).

  The Tipping rise comes only through R = F / L. A teacher asking "what if students lean on AI for homework?" therefore sees Goal 2 unchanged and Tipping up, which reads as contradictory. Everyday No AI, Teacher only and "a little" also give identical outlooks in this class (55.43). This side effect is documented (docs/41, docs/40 s12b), and P5 now passes only by rounding. Recommend that the lead either accept it explicitly, with a line in the How card, or let task choices add to H instead of passing through `max`.
