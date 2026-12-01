# 15d V5 FIX LOG (fixer)

SYNTHETIC DATA. Research prototype, not validated. No real student data. No claim about real-world AI effects on learning.

Scope: the debugger's ordered fix list (docs/15c section 11) for the Python reference (`src/rcl/`), its tests and golden files, and the proposed app `starter/ai_class_log_v5_proposed.html`. `starter/ai_class_log_app.html` (original) and `starter/ai_class_log_v2_proposed.html` are untouched. The registered evaluation was NOT run, and no registered seed (6101-6105, 6199) was generated, loaded, analysed or scored. Nothing was committed or pushed by the fixer (an automatic "fixes in progress" snapshot commit appeared in `git log` during the session; it is not the fixer's).

## 1. Owner decisions taken as defaults (reversible)
The pre-registration is still unrun, so the lead took these decisions on the user's behalf. The user can reverse any of them before the registered run; none has been used by a registered result.

| ID | Decision taken | How to reverse |
|---|---|---|
| A1 | null world `u_c = 0`, nothing else changed; the optional descriptive seed 6198 is NOT created | revert the one line in `src/rcl/synth_v5.py` (the draw is still consumed, so every other random number is identical either way), regenerate `data_v5/dev`, golden, `ref_v5.json`; append "A1 withdrawn" to docs/14b section 10 |
| A2 | one inflation c per target, chosen by the registered rule on the selection window | `evaluate_v5.select` still returns the old pooled value as `sel["c"]`; set `confirm`/`analyze` to use it again and append "A2 withdrawn" |
| A3 | (a) P6's B = 100 fallback applies to the app; the registered evaluation stays at B = 200; the app shows B = 100 first and refines to 200. (b) the G1 stale-gap bug fix | (a) is a clarification; (b) set `FC["G1"]["gap_restart"]` very large (and in the app's `FC`) |
| D7 | dates before 2015-01-01 are rejected, dates more than 400 days after today warn (kept), same numbers in the Python loader and the app validator | `DATE_MIN`, `DATE_FUTURE_DAYS` in `ingest.py`; `DATE_MIN`, `DATE_FUTURE_DAYS` in the app |
| D11 | word metric = visible text words per screen, excluding the tab bar, chart axis ticks and aria/screen-reader-only text; cut text, do not raise the budget | `app_tests/wc_v5.mjs` defines it |
| D16 | acknowledged: U-A will probably be DROP-FORECAST via N4; nothing is engineered around it | - |

Amendments A1-A3 were appended (dated 2026-12-01, marked as made before any registered-seed result was seen, with evidence) to `docs/14b_V5_PREREGISTRATION.md` section 10 after the existing "(none)" line. The frozen text (lines 1-105) is byte-identical: `head -105 docs/14b_V5_PREREGISTRATION.md | sha256sum` = `72d55a9f4a7594b7d493e1e5aa7b53ed42b6f6e96380f386e056baf37f8fe57f`, the value recorded in docs/14c. Lines 1-104 hash to `f5ec0fe1...1210f`.

### 1.1 No registered seed has been analysed (re-checked before the amendment, 2026-12-01)
No directory `data_v5/eval`, `seed_6101..6105` or `null_seed_6199` and no `results_v5*` anywhere (`find / -xdev`); `data_v5/` holds only `dev/` (6001-6003, 6099); the only `selection.json` outside v4 is the coder's smoke output, whose rows contain only worlds `seed_6001-6003` and `null_seed_6099` (grep over its three CSVs: 0 matches for a registered world); `git status` shows no evaluation output. The CLI still refuses the registered seeds without `--final` (tests pass). During the fix round the fixer ran only dev seeds (6001-6003, 6099), the tester's seeds (6501-6503, 6599) and tiny smoke runs into a scratch directory; none of these numbers is reported as evidence.

## 2. Fixes, in the debugger's order
Effort and result per item. "Evidence" names the test that proves it (all run in section 4).

### 1. A1 null `u_c = 0` (D1)
`src/rcl/synth_v5.py`: `u_c = float(tr.normal(0, 0.5)) * (0.0 if null else 1.0)`. Dev data regenerated: the 62 files of `null_seed_6099` changed, the 3 structured dev worlds are byte-identical (sha256 of every file before and after). Golden: `tests/golden_v5/golden_v5.json` cases 4 and 5 (both seed 6099) changed (`table`, `fits`), cases 0-3 unchanged apart from the new `w80` fields; `app_tests/cases/ref_v5.json` changed only in the eight seed-6099 cases (`table`, `fits`, `g2_eimp`); the `units` block is identical. Tester fixtures regenerated (`fx_null40.json`, `adv_world6599_*.csv`, `adv_v5_ref.json`) because their null world uses the generator.
Evidence: `tests/test_v5_fixes.py::test_a1_*` (null `u_c == 0`, structured worlds keep sd 0.3-0.8); existing `test_null_world_is_flat_and_effect_free` passes unedited.

### 2. A2 per-target c (D2)
`evaluate_v5.select` now returns `c_by_target` (smallest c on the unchanged grid with 80% selection-window coverage >= 0.78 on that target's candidate models, pooled over worlds and h = 4, 8; 2.0 if none), `coverage_by_target_c`, and model choice per target at the target's own c. `sel["c"]` is kept as the old pooled value (for the amendment's before/after record and so that the existing tests run unedited); nothing downstream uses it. `teacher_origin`/`run_stage` accept a dict `{target: c}` (confirmation stage); the c scored, the c used inside the G2 gate (`own_history_gain`) and the c of the dose-claim rows are the target's. `confirm` and the null criteria read `c_of(sel, target)`; `analyze` passes the map and logs the pooled-rule value for comparison. `FC["INFLATION"]` is a dict (all 1.0 until the registered selection runs) in Python and in the app's `FC`; the app's per-target summaries and G2 use `FC.INFLATION[target]`.
Evidence: `test_a2_select_picks_one_c_per_target_by_the_unchanged_rule`, `test_a2_model_choice_uses_the_targets_own_c`, `test_a2_per_target_c_reaches_scoring_and_the_g2_gate`; a dev-seed dry run of `analyze` (select + confirm + null, 2 teachers, B = 6, scratch directory) ran end to end with c per target {U-A 2.0, U-B 2.0, E-IMP 1.5, E-RES 2.0} (meaningless numbers, not reported as evidence). Parity: `FC` compared constant by constant in `parity_v5.mjs` (dict included).

### 3. D4 stale-gap restart (Python and app)
Python `forecast_v5.cell_stats`: the history restarts after a run of >= `FC["G1"]["gap_restart"]` = 4 consecutive weeks in which the teacher logged nothing (the registered break is 2 weeks; 3-week gaps are unchanged); the 3-week freshness window then applies to the restarted history. JS `cellStats` is the same rule. Equivalence on the registered path: 0 differences in weeks, sessions, fresh on all 2,700 development cell-origin pairs (debugger, `debug_v5/d4_stale_fix.py eq`), plus `test_d4_old_and_new_rule_agree_on_generator_scale_data`. App: if the last entry is more than 21 days before today (real data only, not the sandbox demo) every fan is withheld (state "history only"), the headline reads "Last log: <date>. Forecasts pause until you log again.", no rings; the day count compares dates, never week indices (a Monday with nothing logged does not close the gates).
Evidence: the two previously failing adversarial tests now pass; `test_d4_gap_of_three_weeks_is_a_break_gap_of_four_restarts_the_history`; parity tables `gap3_kept`, `gap4_restart`, `gap40_stray` (JS = Python on weeks, sessions, fresh, G1); mutations "stale-gap restart 4 -> 5" and "disabled" are caught; `fix_v5_app.mjs` D4 (4 checks) and the tester's "log older than 1 year must not headline a forecast" now pass. P2 note: the registered evaluation never uses `today`.

### 4. D6, D5, D14 (data safety and export)
- D6 (corrupt key): the unreadable text is kept, never overwritten: first copy under `.corrupt`, later ones under `.corrupt.2` ... `.corrupt.5` (when all five exist the newest slot is replaced, the first four stay). The v2 then v1 data is tried before giving up (the v2 data is loaded and the old keys stay byte-identical). A visible notice at the top of the Log tab says what happened ("Saved data could not be read. Your v2 log was loaded instead. A copy of the unreadable data was kept (Setup)." or "... A copy was kept (Setup). It is replaced when you save something new."). With nothing to recover, the unreadable key is NOT overwritten until the person saves something. Setup lists every kept copy with a button that puts its text in the copy box. "Clear all data" also removes the kept copies.
- D5 (two tabs): every save is a three-way merge by id against what is stored (classes, entries, rule changes; base = ids this tab last read or wrote, revision stamp `rev`). Items only the other tab has are kept, items this tab deleted stay deleted, an entry edited in both takes the newer `ts`, a deliberate wipe or restore overwrites (`writeStore(true)`). A `storage` listener adopts the other tab's data and re-renders (a hint "Updated from another tab." / "Combined with changes from another tab." on the Log tab).
- D14 (apostrophe): the exporter adds ONE apostrophe when the text matches `^'*[=+\-@TAB CR]` (`'=x` -> `''=x`); the loader strips exactly one in that case (`^'+[=+\-@TAB CR]`). Python and JS changed together. Old v2 files cannot tell `'=x` from `=x` (unavoidable, rare).
Evidence: tester `adv_v5_app_data.mjs` (D5, D6, D14 checks) now ALL PASSED; `fix_v5_app.mjs` D5 (3: other tab sees the change, both classes in storage, a removed class is not resurrected) and D6 (9); `test_d14_formula_guard_round_trips` (11 names).

### 5. D7, D8, D9, D10, D12
- D7: Python loader `_DATE_RE` is ASCII `[0-9]`; dates before 2015-01-01 are an error `implausible_date` (row rejected); dates more than 400 days after today are a warning `future_date` (kept). App `validate()` applies the same two numbers to entries and to rule-change dates (error / warning wording in the export checker). Not applied inside `clean()` (stored data is never silently dropped).
- D8: a worker/analysis error now says "The forecast could not be computed. Your data is safe." with a "Try again" button, no rings, charts aria "could not be computed"; it no longer shares the "Not enough data to forecast yet." headline.
- D9: a dropped target draws the slashed circle on the "More AI?" card too, no progress ring, aria "Not available."
- D10: empty and thin states draw axes (and the ring) only; no example S-curve or arch is drawn on the fan or the dose card.
- D12: the "Impressions / Not test scores / This device only" strip is now directly under the headline block, inside the first screen (y = 209 of 844 px at 390 px width on both screens), one copy only; the sentence "Forecasts need real data." stays with it on the Forecast screen.
Evidence: `test_d7_*` (5 + boundary + non-ASCII), the five previously failing `test_implausible_dates_are_flagged` cases now pass; `fix_v5_app.mjs` D7 (3), D8 (3), D9, D10, D12 (2).

### 6. D3 performance (P6)
Progressive pipeline in `analyzeGen` (opts `progressive`, `firstB`, `g2Targets`, `priority`, `cache`): MAP fits and B = 100 for U-A, U-B, E-IMP -> first result (cells that pass G1 show the state "checking" and NO fan, so the gate invariant holds); then G2 per target in priority order (the two targets that have a chart: U-A, then E-IMP; U-B's G2 is no longer computed because nothing draws U-B); then the same bootstrap streams are extended to B = 200 (the first 100 draws are reused, not recomputed; bootstrap weights are drawn sequentially so draws 0-99 are identical to a B = 200 run: docs/15c section 6). The screen shows "Refining <percent> percent" while it runs. The non-progressive path (parity, tests, `analyze()`) is unchanged.
Measured (`node app_tests/perf_v5.mjs`, 8 cells x 52 weeks, main thread, medians of 5; CDP CPU throttle does not slow a Web Worker, so the throttled main thread is the P6 stand-in):

| | 1x | 4x |
|---|---|---|
| first result (fit + B = 100, 3 targets) | 0.41 s | **1.75 s** (max 1.89 s; P6 <= 3 s median, <= 6 s max: met) |
| usage fan drawable (G2 U-A done) | 0.68 s | 2.92 s |
| effect fan drawable (G2 E-IMP done) | 0.81 s | 3.49 s |
| fully refined (B = 200, both G2) | 1.19 s | 5.00 s (was 5.9-6.1 s) |
| longest main-thread chunk | 78 ms | 327 ms |
P6 at the registered B = 200 (fit + bootstrap for three targets, no G2) is still 3.1-3.3 s at 4x on this machine; that is the case the registered fallback to B = 100 covers (amendment A3a). Evidence: `perf_v5.mjs` (all pass), `fix_v5_app.mjs` D3 (5: first result with G2 pending was on screen, no fan while pending, "checking", "Refining" visible, ends at B = 200 not refining).

### 7. D11 text, D13 outline
- D11: metric defined in `app_tests/wc_v5.mjs`. Cuts: banner on the two visual screens shortened to "Research prototype" (the long form moved into the info sheet); "Forecast ready" is now screen-reader-only (`.sr`, new class) and the live status is announced the same way; "Forecasts need real data." only on the Forecast screen; duplicate "AI in lessons" inside the donut removed; legend words shortened (Teacher, Little, Half, Unrated); "n of 8 ratings" captions on thin rows are now "n/8" (the full text stays in aria and tables); the "AI Class Log" brand line is dropped on the two visual screens; the predicted-mix bar and its legend on the Forecast screen moved into the table view. Result with the 3-class fixtures (390 px): **Forecast 41-42 words (target about 45: met), Now 66 (target about 60: NOT met, 6 over)**. What remains on Now is required or structural: the honesty strip (7), the four card titles and row labels (rows scale with the number of classes: the 8-class fixture counts 90), the two legends (donut 9, effect 6) that carry the glyph meaning, the headline (9). The tester's own metric (all visible text except tab bar and numeric ticks) gives the same figures plus extra rows for large fixtures; the sandbox screens (SYNTHETIC ribbon, chips, 8 classes) count 103 (Now) and 67-69 (Forecast). I did not cut required legends or the honesty strip to hit 60.
- D13: mark outline now `stroke-width: 1; stroke-opacity: 1` (5.6:1 light, 6.4:1 dark against the surface; glyph and pattern kept); docs/15 gets an erratum (the "0.8 px >= 4.4:1" claim was wrong: .75 opacity measured 3.3:1). Flat-fill tokens are unchanged (the 14 UX2 "each fill alone >= 3:1" checks over-demand, docs/15c section 7).
Evidence: `wc_v5.mjs` (numbers above), `fix_v5_app.mjs` D13.

### 8. Test gaps, D15
- Three boundary parity tables (docs/15c section 8) are now in `app_tests/cases/ref_v5.json` under `constructed` (JS compared with Python in `parity_v5.mjs`): `g1_sessions_40` / `g1_sessions_39` (12 weeks, fresh, exactly 40 / 39 sessions), `g2_mintrain_w11` / `g2_mintrain_w10` (11 logged weeks: the inner origin with exactly 8 training weeks exists / does not), `eimp_drift_cap` (30 weeks of ratings turning hindered -> helped, h = 8; the clip |s_c (t_f - t_ref)/10| <= 1.5 binds in the bootstrap draws), plus the stale-gap tables of D4.
- G3 width parity: every effect and usage block width `w80` (q0.9 - q0.1 of the block rate / P(helped)) is compared between `analyzeGen` (the path the screens read) and Python, at h = 4 and 8: effect strict (1e-6, unpaired), usage 0.06 absolute (ensemble class), the G3 flag (`w80 >= 0.5`) must agree except within the tolerance of 0.5 (counted: 8 usage widths, "borderline", flag not compared); two effect tables sit just above and below 0.5 (`g3_edge_wide` w80 = 0.52, `g3_edge_narrow` 0.48, strict).
- Mutation suite of `parity_v5.mjs`: 17 -> 25 mutations, all caught (new: G1 sessions 40 -> 41, G2 min train 8 -> 9, drift cap 1.5 -> 1.4, G3 width 0.5 -> 0.55, effect width rule q85, g3Wide `>`, gap restart 4 -> 5, restart disabled). The usage width rule is only checkable at the usage tolerance (0.06), so a q90 -> q85 mutation there is not detectable by construction (stated, not claimed).
- D15: `np.errstate(over/invalid)` around the line-search trial evaluation (non-finite trials were already rejected); `boot_weights` returns early for an empty target (the NumPy empty-mean warning); the app's export checker now lists the allowed task types in its warning text; the Python loader message is unchanged (it prints `TASK_TYPES`, which now correctly includes quiz and project). Evidence: `test_d15_empty_target_bootstrap_and_degenerate_fits_raise_no_numpy_warnings` (warnings as errors).
Loader speed (6k rows/s) was not changed (acceptable for 50k rows, 7.8 s).

## 3. Golden and reference files: every change and why
| File | Change | Reason |
|---|---|---|
| `src/rcl/synth_v5.py` | `u_c` line | A1 |
| `data_v5/dev/null_seed_6099/**` (gitignored) | 62 files regenerated; structured dev worlds byte-identical | A1 |
| `tests/golden_v5/golden_v5.json` | `FC` (new `G1.gap_restart`, `INFLATION` dict); cases 4, 5 (seed 6099) `table`/`fits`; new `w80` fields | A3b, A2, A1, G3 parity |
| `app_tests/cases/ref_v5.json` | the 8 seed-6099 cases; new `w80`; new `constructed` block (10 tables) | A1, G3 parity, boundary tables |
| `app_tests/adv_v5_cases/*` (null fixture, `adv_v5_ref.json`) | regenerated | A1 (tester's null world 6599) |
No number in a structured-world case changed.

## 4. Test results, before and after
Before = docs/15b numbers re-run at the start of this round (`pytest tests` 112 passed in 48 s; `pytest tests/adv_v5_python.py` 62 passed, 7 failed in 71 s).

| Suite | Before | After |
|---|---|---|
| `pytest tests` (no existing test edited) | 112 passed | **136 passed** (112 + 24 new in `tests/test_v5_fixes.py`) |
| `pytest tests/adv_v5_python.py` (tester, not loosened) | 62 passed, 7 failed (D4 x2, D7 x5) | **69 passed** |
| `parity_v5.mjs` (strict classes unchanged; usage ensembles at their documented tolerance) | PASS, 316,567 checks, 17 mutations | **PASS, 317,401 checks incl. 10 constructed tables, 25 / 25 mutations caught** |
| `adv_v5_parity.mjs` (tester's independent tables) | PASS 133,889 checks, 17 of 21 mutations caught | PASS 133,885 checks; the same 4 constants are still not exercised by THOSE tables (G3 0.51, drift cap, G2 min train, G1 sessions): they are covered by the new tables in `parity_v5.mjs` |
| `adv_v5_app_data.mjs` | 5 FAIL (D4, D5, D6, D14, D7-app) | **ALL PASSED** |
| `fix_v5_app.mjs` (new, 33 checks) | - | ALL PASSED |
| `perf_v5.mjs` (new) | P6 3.14 s median at B = 200 (FAIL) | first result 1.75 s at 4x (PASS) |
| `adv_v5_app_ux2.mjs` | 14 FAIL (all contrast / colour-only, D13) | 14 FAIL, the same 14 (test-side over-demand: flat fills >= 3:1 and colour-alone CVD separation; glyph + hatch + full-strength outline carry identification); the keyboard, reduced motion, aria, table, scale checks pass. One regression of mine (info sheet with 7 lines) was found by this suite and fixed |
| `adv_v5_app_ux.mjs` (49 composites), `e2e_v5.mjs` (62 checks), `e2e_resilience.mjs`, `parity.mjs` (old, 0 failures), `wc_v5.mjs` | pass | pass (wc: Forecast 41-42, Now 66) |
| `visual_v5.mjs` and all screenshots opened | see section 5 | |


## 5. Visual review
`visual_v5.mjs` regenerated 68 screenshots plus 4 log/setup shots (0 overflow, 0 console errors, 0 network) and the tester's 49 light|dark composites and the colour-vision simulation image were regenerated. Honest count: I opened the colour-vision image (normal, protan, deutan, tritan, achroma: helped / same / got in the way stay distinguishable by glyph and hatch in all five), and about 25 screens: Now and Forecast at 390 and 1280 px for the rich, thin, gate-closed, null, rich 8x52, dropped-target, empty first run, sandbox and real-like states, the new stale, error and refining-mid states, the Log chips and Setup screens. I did NOT open every one of the roughly 120 images; the remaining ones (mostly the 1280 and dark variants of states already inspected at 390) were checked by the automated overflow, console and word-count checks only. Defects found and fixed: (1) the long row label "World languages 9-12" touched its bar in "By subject" at 1280 px, the label column was widened (not re-screenshotted); (2) an info sheet with 7 lines (found by ux2). Seen and left: the full-page screenshots draw the fixed tab bar mid-page (capture artefact); the empty-state progress ring sits outside its card (existing design); the AI-used row of "Quizzes & projects" prints its n/6 caption on the centre line; the "stale-400d" composites in `shots_adv_v5/` were produced before the stale fixtures were pinned to the real clock (`fore_stale-real_*` in `shots_v5/` shows the stale state correctly).

## 6. What was NOT fixed (and why)
- **D16 / N4 for U-A**: acknowledged, not engineered around. The registered run will probably report U-A as DROP-FORECAST via N4 (docs/15c section 3: HLC minus Trail -0.039 to -0.070 nats in the null world at the c that coverage needs). That is a finding about the model, not a defect to fix.
- **D1 residual**: A1 makes N3 a fair question, it does not guarantee it (bias sd 0.15 still puts about 13% of null classes beyond +-0.10; the probe gave 4/34 = 0.118 at c = 1.5, which is above the 0.10 line). Reported honestly in advance.
- **D2 residual**: U-A at h = 8 was 0.744 in the selection window, close to the 0.70 floor; selection-window and confirmation-window coverage can differ.
- **D11 Now = 66 words, not 60** (section 2.7).
- **D13 flat-fill contrast**: not changed on purpose (the ramp cannot hold five steps at >= 13.5 L* while every fill is >= 3:1; identification rests on outline, glyph and pattern, as designed). The tester's 14 "each fill alone >= 3:1" UX2 checks therefore still fail (test-side over-demand, docs/15c section 7).
- **P6 at B = 200** still takes 3.1-3.3 s (4x, 3 targets, main thread). The registered fallback (B = 100 in the app) is what meets P6; the full job with G2 takes 5.0 s at 4x. CDP throttling does not slow a Web Worker, so no worker number is a phone number; a real-phone measurement is still missing. The "4x-loaded worker" timing suggested by the debugger was not added.
- **D5 limits**: a rename or edit of the same class in two tabs at once keeps this tab's copy (classes have no timestamp); an entry edited in both keeps the newer `ts`. Not tested with three or more tabs, nor on real IndexedDB/quota.
- **D7**: implausible dates are only checked by the validator and the Python loader; the in-app charts still use every stored entry (a stray 1999 or 2052 entry makes the week index huge, the stale-gap restart then discards the old history and the screen says "not enough data"; it does not draw a fan).
- **Not done**: G2 operating characteristics at registered scale, MAP optimum independent of the repo optimiser, encodings other than UTF-8, real IndexedDB, Safari/Firefox, a real phone (all listed in docs/15b section 4 and still open); loader speed; HOME/END keys on charts; the optional cache of analysis results (docs/15c measure 4); the Laplace / adaptive-Metropolis ablations (docs/14c item 8).

## 7. Files
Python: `src/rcl/{synth_v5,forecast_v5,evaluate_v5,ingest}.py`, `tests/test_v5_fixes.py`, `scripts/v5_golden.py`, `tests/golden_v5/golden_v5.json`. App: `starter/ai_class_log_v5_proposed.html`. App tests: `app_tests/{parity_v5.mjs,parity_ref_v5.py,fix_v5_app.mjs,perf_v5.mjs,wc_v5.mjs,visual_v5.mjs}` (new or extended), `app_tests/adv_v5_lib.mjs` (page clock option; the tester's helper, `today:` default is two days after the fixture's last entry, `"real"` keeps the real clock), `app_tests/adv_v5_app_data.mjs`, `app_tests/adv_v5_app_ux.mjs` (one-line `today: "real"` for the stale fixtures). Docs: `docs/14b_V5_PREREGISTRATION.md` (appended only), `docs/15_V5_APP_NOTES.md` (erratum appended), this file.
