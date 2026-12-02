# 23 V6 TEST REPORT (independent tester)

SYNTHETIC DATA. Research prototype, not validated. All probes below use my own seeds (7501, 7502) or the shipped fixtures; they are NOT evidence. The registered evaluation (7101-7105 / 7199, `--final`) was not run and its data and truth files were not opened.

Scope read: 20a, 20, 20b (frozen text, Amendments M, A4, A5), 21, 22, 22b, the user's screenshots 1.png and 2.png. Nothing in `src/`, `starter/`, existing tests or docs 20-22b was edited. New files only: `tests/adv_v6_python.py`, `app_tests/adv_v6_{lib,screens,colour,a11y,app_logic,parity_gen}.mjs`, `app_tests/adv_v6_parity_ref.py`, screenshots in `app_tests/shots_adv_v6/` (60 images plus `sheets/`).

## 0. Integrity of the registered data (checked, not opened)
- `results_v6/final` does not exist; `results_v6/` holds only `dev`. No `m3_*`/`rows_*`/summary for 71xx. Git history (last commit 39faadd) holds no result for 71xx seeds.
- `data_v6/eval/` (975 files) has mtimes 2026-12-02 00:24:00-00:24:07 (generation burst). The truth files show an access time of 00:31:00 (shortly after generation; consistent with the hash manifest the build notes and A4 describe). My own session did not change any access or modification time (stat before and after: identical). I ran no command that reads those files (the full pytest run, 199 tests, did not touch them either: atimes unchanged).

## 1. Result summary
| Area | Result |
|---|---|
| Full pytest (`tests/`) | 199 passed in 432 s |
| My Python adversarial tests (`tests/adv_v6_python.py`) | 19 passed, 1 xfailed (documents defect 23-12) |
| Independent JS vs first-principles Python parity (140 NEW random logs, 9 914 comparisons: gates, W/S8/R12, fresh, V-USE h4/h8 bands + means + n_exp, V-IMP mix means, helped band, n_exp) | 0 mismatches |
| Mutation check on the shipped HTML (5 mutants: phi4 32->33, V-IMP H 12->11, size_weeks 6->5, F_WEEKS 2->3, plus my own reference mutants) | all caught except `A5_WINDOW` 6->5 (dead constant: the F6 display path uses `BASE.trail`; equivalent mutant) and `H_GRID_A4_WINDOW` (unused by the shown models). The phi 32->33 mutant is caught by only 8 of 4 448 comparisons (my test is weakly sensitive to a 1-pseudo-count cap change). |
| App logic (`adv_v6_app_logic.mjs`: 216 checks, real stored data, 64 verdict x freshness cells, bypass, demo isolation, corruption, two tabs, migration, exports, perf) | 200 passed, 16 failed (all one defect, 23-01) |
| Accessibility / semantics (`adv_v6_a11y.mjs`) | 51 passed; failures: `html lang` missing (23-11); the "no focus style" failures are a test artefact (focus() without keyboard; Tab key shows a 3 px outline) |
| Colour (`adv_v6_colour.mjs`) | contrast all >= 3:1; see 23-07 |
| Words, legends, overlap, overflow (`adv_v6_screens.mjs`, 14 states x 390/1280 x light/dark = 56 screens + 4 sessions) | see 23-02, 23-05, 23-06 |
| Console errors / network requests in every session | 0 / 0 |

## 2. Defect list
Severity: blocker = stops the registered run or breaks a user requirement the user cannot work around; major = wrong or contradictory on screen, or a user requirement missed; minor = polish or process.

**Blockers: none.**

### Major
**23-01 (major) F-HISTORY screen contradicts itself when the usage verdict is DROP/unregistered but the ratings verdict is KEEP or ADOPT.**
Repro: real stored data (not fixtures), fresh; `RCLApp.setVerdict({use:"DROP-FORECAST", imp:"KEEP-EXPERIMENTAL"})` (also use null, imp ADOPT); open Forecast. 16 of 64 cells in `adv_v6_app_logic.mjs` S1.
Expected: either history only, or a consistent screen (docs 20b section 14 is per target; the headline and message must match what is drawn).
Actual: `data-state="F-HISTORY"`, headline "No forecast yet", message "Not validated yet. Showing logged data only.", yet chart B draws the "Next 4 weeks" and "Next 8 weeks" forecast bars. The dev rehearsal in 20b 15.6 already predicts exactly this verdict mix (V-USE DROP, V-IMP KEEP), so it is the likely registered outcome, not a corner case.
Honesty impact: the screen says no forecast and shows one. The forecast shown is permitted by the per-target rule, so this is a wording/state bug, not a gate bypass.

**23-02 (major) Word budget: R-DEMO has 53 visible words (limit 50); R-RICH is 47 only because axis-class labels are excluded.**
Repro: `adv_v6_screens.mjs`; own counter = visible text nodes, tokens containing a letter, excluding `nav.tabs`, aria-hidden, aria/title/desc, hidden tables and class `.ax`.
Per state (identical at 390/1280, light/dark): R-RICH 47, R-DEMO 53, R-EMPTY 19, F-RICH 37 (KEEP) / 36 (ADOPT), F-DEMO 46 (DROP tag) / 43 (KEEP) / 46 (no verdict) / 43 (null world), F-HISTORY 38, F-MIN 30, F-PARTIAL 28.
The coder reports 44 and 50 because the counter counts the repeated template "Need N more lessons" once (3 words); the user's rule has no such exception. If class `.ax` is not excluded (subject names, grade labels are words, not axis ticks) R-RICH is 61 and R-DEMO 67. The designer's rule (21 section 3.1) widened "axis tick labels" to subject names and grade labels; I regard that as a reinterpretation of the user's requirement.
Also below 35: F-MIN 30, F-PARTIAL 28, R-EMPTY 19 (design decision DD8, accepted by the designer; noted). Other tabs were not redesigned: Setup 288 words, Log 31, History 21, Insights 32 (fixture loaded). The user asked "35 to 50 words per page"; only two of six screens were brought into scope.

### Minor
**23-03 Resilience "AI in lessons" does not add up and the headline cannot be reproduced from the visible bars.** Rich fixture: bars No AI 37, Teacher only 12, A little 9, About half 13, Most 20 = 91 %; the 9 % "Amount not recorded" row exists only in the aria text. Headline "AI in 5 of 10 lessons" counts students-with-AI lessons including the hidden 9 % (51 %), while the visible AI bars total 42 % (4 of 10). Also the card has no visible title (the headline stands in). Also aria of the subject card reads "Arts 54 of 35" (percent and lesson count ambiguous).
**23-04 Segment labels clip at 390 px.** "20%" in the last segment of "A little AI" overflows its 44 px segment by 4.7 px and is cut at the chart edge (13 % at 1280: 1.4 px; 22 % in the null-world demo: 0.6 px). Narrow segments show only a glyph (no number), e.g. "Same" 13 %, "Got in the way" 15 %.
**23-05 Y-axis tick "100%" extends 7 px outside the SVG viewBox on the Forecast chart (all states).** It renders (overflow visible), no visible clipping; fragile.
**23-06 Subject colour separation is limited.** Nine subject fills, my own Machado simulation (protan/deutan/tritan, OKLab x 100): overall minimum 4.78 light (Arts vs CTE, deutan) and 6.03 dark (World languages vs Special ed, protan); normal vision minimum 6.80 light (ELA vs Arts, both dark red/burgundy) and 6.78 dark. Subject vs effect/AI colours: 4.61 light (Math vs AI mid, tritan), 5.14 dark. Effect trio minimum 6.71 light (Helped vs Same, tritan), 7.79 dark. AI ramp steps 14.8 / 10.4. All marks >= 3:1 against the card. Every bar carries its name and the AI/effect marks carry glyphs, so colour is never the only cue; the nine colours are not separable for every viewer on colour alone (the design says so; I confirm the numbers).
**23-07 (reserved)** no separate item.
**23-08 Honesty text not visible in R-EMPTY.** "Impressions, not test scores" is visible in every other state, but in R-EMPTY it appears only inside the (i) sheet. Low impact (no impressions shown).
**23-09 ADOPT shows no ribbon on a baseline product.** With verdict ADOPT set for V-USE the screen shows the flat "Simple recent-average forecast" with no tag (screenshot `F-RICH-ADOPT_*`). 20b 15.5 says a baseline product is always under the EXPERIMENTAL ribbon and ADOPT is impossible for it; the app does not enforce this with `isBaselineProduct`, it relies on the registered block never containing ADOPT for V-USE/V-HEAVY. Recommend forcing the ribbon for baseline products.
**23-10 Test hooks and mutable constants ship in the page.** `RCLApp.setVerdict("ADOPT")` and `RCL6_CONSTANTS.VERDICT.use = "ADOPT"` work from the console and then draw a real-data forecast. Not reachable by URL query/hash (5 variants), localStorage keys (`RCL6_REGISTERED`, `verdict`, ...), restoring a backup with verdict fields (not persisted either), tab switching, or demo toggling (all tested: forecast never drawn). Console-level access to a local page is out of scope for a threat model, but a production page should drop the hooks.
**23-11 Version strings and language.** Page title and header read "AI Class Log (PROPOSED v5)" / "PROPOSED v5, untested with teachers" in the v6 file; `<html>` has no `lang` attribute (inherited from v5).
**23-12 Python API inconsistency: `forecast_v6.predict()` raises (matmul shape error) when the origin is beyond the weeks of data (stale teacher), while `unlocked()`/`data_volume()` pad.** Reproducer in `tests/adv_v6_python.py::test_predict_with_origin_beyond_data...` (strict xfail). Latent only (the registered run uses o <= T); the JS port pads.
**23-13 `--final` guard is narrower than the plan states.** `check_amendment_m` verifies (a) Amendment M/A4/A5 text present, (b) the two JSON hashes, (c) the five frozen v5 file hashes. It does not pin the v6 source files, the 20b text hash, or the registered data manifest hash (cb82...). The plan (20 section 6) says "`src/` hash unchanged since freeze (or a disclosed bug-fix re-run)"; a fix round that edits `forecast_v6.py` or `evaluate_v6.py` will pass the guard silently. My tests confirm the guard does block: CLI refuses 7101-7105 and 7199 without `--final` (generate and analyze, also via `--null-seed`); a tampered `selection.json`, `mindata_rule.json`, a modified v5 frozen file and a missing amendment each raise SystemExit (temp copies; no evaluation run).
**23-14 "Not validated yet" wording (F-HISTORY, unregistered verdict).** "yet" suggests validation is pending; v5 failed all targets and the dev rehearsal gives DROP for the two F6 targets. Suggest "Forecast not available."
**23-15 Clock behind the data.** If the device date is before the last lesson (or a lesson is mistyped in the future) the staleness rule cannot fire (forecast stays shown at -1 to -400 days). Documented limit in 22b ("a wrong clock moves the gate"); only the forward direction is described.

## 3. User requirements check (starter/ai_class_log_v6_proposed.html)
| Requirement | Result |
|---|---|
| 35-50 words per screen | FAIL for R-DEMO (53); R-RICH 47 passes only with `.ax` exclusion (61 without); F-RICH 36-37, F-DEMO 43-46, F-HISTORY 38 pass; thin states 19-30 (below 35, by design); other tabs not in scope (23-02) |
| Simple vocabulary, minimal buttons | PASS. Banned-word sweep (dose, cell, band, net, pooled, gate, effect, cause, because, model ...) finds only "model" inside the allowed tag; no causal or predictive wording in any tab (visible text, aria, tips, captions). Buttons: Try demo data, Log a lesson, My data, Demo, Clear demo. |
| Modelled on v5 | PASS (same shell, tabs, tokens, log flow). Title still says v5 (23-11). |
| Forecast legends match marks, both directions | PASS. My own check from computed styles (not `data-mark`): 284 legend entries across 56 screens; every entry has a drawn element of the same fill/stroke/shape class; every drawn mark has a legend entry or a direct text label on its row (levels, subjects, grade glyphs: 48 grade glyphs all labelled "6-8"/"9-12"); 0 hidden marks, 0 hidden legend entries. Note: "Likely range" swatch is a plain rectangle while the mark is a stepped polygon (same colours; accepted). The ghost cards in F-MIN draw only frames (no legend, no marks). The slashed ghost circle of v5 is gone. |
| Distinct colours; nine subjects; CVD | PASS with limits, see 23-06. |
| Distinct colour family for AI in lessons | PASS: violet ramp (hue 254-257), no subject within hue range; AI ramp vs subjects min 4.6 (tritan, light). |
| No overlapping hatches/marks | PASS: no patterns anywhere; 7 464 text/bar/dot/legend pair checks at 390 and 1280, light and dark: 0 text-text, bar-bar, dot-dot, legend-legend or legend-svg overlaps; only the label clipping of 23-04/23-05. No horizontal scroll in any state. |
| "How it seemed" clearly labelled; no ratios like 6/8 | PASS: rows All / A little AI / About half / Most of the lesson, legend with glyphs, honesty line under the title; no "N/M" ratios; unknown amounts say "Need N more lessons". |
| Minimum-data display says plainly what is missing | PASS: "6 more weeks / 3 more lessons / 7 more ratings" with bars; stale says "Log a lesson this week or last week." The frozen needs (10 weeks, 15 lessons in 8 weeks, 15 ratings in 12 weeks) are verified against my independent gate (W, S8, R12, fresh with break skipping: 0 mismatches). Totals needed are not printed (only the remainder). |
| "Try demo data" works, clearly SYNTHETIC, never mixed with real data or storage | PASS: SYNTHETIC ribbon, "For testing only" tag in Setup, DROP/unregistered demo carries "Illustration, model not validated", KEEP demo carries "Experimental". Storage byte-identical before/during demo; CSV export during demo has only the real rows; "My data" after demo shows real, history only; demo at 4x CPU: 254 ms. |
| Screenshots | 60 images generated (14 states x 4 plus). Viewed as contact sheets: 390 px sheets 0, 1, 2, 3, 5, 6 (R-RICH, R-DEMO, R-EMPTY, F-RICH KEEP/ADOPT, F-DEMO DROP/KEEP/null-verdict/null-world, F-HISTORY x2, F-MIN, F-PARTIAL, F-NULLFIX) and the 1280 R-RICH sheet. Not visually inspected: 390 sheet 4 (F-DEMO null-verdict/null-world is the same layout as sheet 3 by DOM) and the other thirteen 1280 sheets; those states were covered by the geometry/overlap/legend/word checks and by DOM equality with the viewed 390 states. Defects seen: 23-03, 23-04, F-HISTORY contradiction (23-01), lingering "Demo ready" toast in my first non-hidden run (removed in the final set), fixed tab bar overlapping tall full-page captures (artefact). |

## 4. Python
- First-principles re-derivations on tiny tables match: F6 = Beta(1,1) + last 6 weekly counts with concentration cap (scipy `betabinom` pmf and log score); M1 decay weights 0.5^(lag/H) with kappa pi_all prior and cap; Dirichlet-multinomial per-rating log score against scipy `dirichlet_multinomial`; central 80% band = smallest k with CDF >= q, coverage mass vs brute-force sum and vs 20 000 sampled outcomes.
- Fuzz (one week, missing weeks, all yes, all no, 1e6 counts, dropout, no sessions, single rating; 3 targets x 9 models/baselines x h 4,8 x 3 phi): no exception for o <= T, all means sum to 1, pmfs finite and normalised, quantiles ordered in [0,1]. Exception for o > T (23-12).
- Gates: for 300 random tables x 4 verdicts, `display_forecast` is None whenever the gate is closed, or the verdict is None/DROP on real data, and not None otherwise; an independent W/S8/fresh rule agrees with `unlocked` every time.
- Verdict logic: 4 000 random criteria sets with boundary values (0.02, -0.01, 0.73/0.87, 0.91/0.985, 0.68/0.92, ECE 0.05, slope 0.8/1.2, U1 249/250, 99/100) agree with an independent implementation of 20b section 8 (ADOPT/KEEP/DROP all populated); `horizon_ok` and `app_permission` tables confirmed.
- Determinism: trend claims identical under different global numpy seeds. The existing golden tests passed in the full run.

## 5. App
- Parity: 140 new random logs (1-4 classes, 2-36 weeks, breaks, dropout tails, thin and thick; each at 5 `nowWeek` offsets and synthetic) vs my own reference (no import of `rcl.forecast_v6`): 0 of 9 914 comparisons differ (volumes, gates, bands, means, n_exp). M3 is not ported (not selected).
- Verdict-table honesty: 4 usage x 4 ratings verdicts x 4 freshness situations (same week, +1 week, +2 weeks stale, +9 weeks) on REAL stored data. Forecast marks appear only for ADOPT/KEEP with the gate and freshness met; stale never draws; KEEP carries "Experimental". The only deviation from my strict expectation is 23-01 (ratings rows with a DROP usage verdict).
- Staleness boundary exactly as documented: shown this week and last week, hidden from two weeks on.
- Two tabs: a write in tab B appears in tab A through the storage event. v1 and v2 keys byte-identical after load and after using Resilience and Forecast. Corruption (truncated JSON, array, null, entries not array, 2 MB string, invalid dates): no console errors, damaged text kept under `.corrupt`.
- Exports (22-column, 18-column, core 11-column) load in the Python loader with odd class names (comma+quote, `=SUM(A1)`, RTL control char, newline, 70-character name, `a'b;c|d`); all rows kept (only 6 of my 9 odd names were used: the fixture has six classes).
- Performance at 4x CPU throttle: tab renders 122-211 ms, demo to full forecast 254 ms.
- No network requests and no console errors/warnings in any session. Keyboard: arrow keys move through chart points with a polite live "status" announcement, Enter on a table toggle sets `aria-expanded`, every chart `role=img` has a label, no unnamed button. Reduced motion: no animation or transition longer than 50 ms remains. Not tested: a real screen reader.

## 6. Honesty review
- "Simple recent-average forecast" is accurate for V-USE (Beta(1,1) + last six weeks, flat, cap 32/16); the chart draws it flat with a step at +4.5. For V-IMP the caption says "recent weeks, carried forward" but the shipped model is a decay-weighted mean with half-life 12 weeks and a prior of 20 pseudo-lessons at the all-history share, i.e. nearly an all-history average: "recent weeks" overstates its recency. Next 4 and Next 8 weeks are nearly or exactly the same by construction.
- Could a user mistake the flat forecast for validated skill? Mitigations present: headline names it a simple average, Experimental ribbon (KEEP), SYNTHETIC ribbon and "Illustration, model not validated" on demos, "Impressions, not test scores". Weak points: ADOPT shows no ribbon at all (23-09); the demo with a KEEP verdict shows "Experimental" next to SYNTHETIC, which can read as "validated enough to be experimental" although the dev rehearsal gave DROP for both F6 targets; "Not validated yet" (23-14) implies a future validation; on the ratings card the "Next 4 weeks" bars have the same shape as "Logged" with a likely range only in the tap chip and table, so the uncertainty is not drawn on that card.
- No causal wording found anywhere (Log, History, Insights, Resilience, Forecast, Setup; visible text, aria, tooltips, captions).

## 7. Coverage
| Item | Covered by | Status |
|---|---|---|
| Word counts, 14 states x 4 | adv_v6_screens | done, FAIL 23-02 |
| Legend vs marks both ways | adv_v6_screens (computed styles) | pass |
| Overlap/overflow, 2 widths x 2 themes | adv_v6_screens | pass (23-04, 23-05) |
| CVD, contrast | adv_v6_colour | pass with limits (23-06) |
| All screenshots viewed | 7 of 21 contact sheets viewed | partial, stated above |
| Python full + independent derivations + fuzz + gates + verdicts + CLI guard | pytest, adv_v6_python | pass (23-12, 23-13) |
| JS-Python parity on new tables | adv_v6_parity_{gen,ref} | pass |
| Mutation | 6 mutants on HTML | 5 caught, 1 equivalent |
| Verdict-table honesty and bypass | adv_v6_app_logic | pass except 23-01 |
| Staleness, demo isolation, corruption, migration, two-tab, exports, perf | adv_v6_app_logic | pass |
| Keyboard, semantics, reduced motion, wording | adv_v6_a11y | pass (23-11) |
| Real screen reader, real devices, cross-browser | not done | gap |
| Registered run | not run (by instruction) | n/a |

## 8. Go / no-go for the registered run
**GO for the registered run** (no blocker): the guard blocks as designed, the dev data and registered data are untouched, Python and JS agree with independent derivations, and the gates never let a real-data forecast through for a non-ADOPT/KEEP verdict. Conditions: (1) record the sha256 of the v6 `src/rcl` files immediately before the run, because the guard does not pin them (23-13); (2) fix 23-01 before the verdicts are entered into `rcl6-registered`, since V-USE DROP with V-IMP KEEP is the expected mix; (3) fix 23-02 and 23-09 in the fix round (they change no registered number). The registered run does not depend on any of the app defects.
