# 25 V6 FIX LOG (fixer)

SYNTHETIC DATA. Research prototype, not validated. No registered seed (7101-7105, 7199) was run, opened or analysed: `data_v6/eval` was only listed (names and sizes; atime of the truth files is still 00:31:00 from before this round); `results_v6/` holds only `dev`. No statistic, model or seed changed; `src/rcl/forecast_v6.py` and every synth/evaluate module are byte-identical to the 15.6 freeze (only `cli.py` differs from the 15.6 hash map, guard code only). No commit, no push.

## 1. Owner decisions taken by the lead (defaults, reversible)
| Id | Decision | How to reverse |
|---|---|---|
| D-a | Strict word count (every visible word except numeric axis ticks and the printed "Now" tick; no de-duplication; class menu value included) on the two visual screens; debugger text cut list applied; R-DEMO is NOT hidden: true count 52 (2 over 50); "Clear demo" stays a word; counting rule unchanged. | Cuts: restore labels in `lv`/`rowsEff` of `nowStats`/`viewNow`, `LEVELS`/`KEYS` of `rclviz`, "Subjects"/"By grade" strings, `"Need " + n` in the four `svg*` functions; chips: restore the old `srcChips` body (in git). |
| D-b | "35 to 50 words per page" applies to Resilience and Forecast only; Log, History, Insights, Setup exempt (Setup 288 words, others about 20-40). | Redesign of the other tabs (not done). |
| D-c | `RCLApp.setVerdict` only works when the page address ends in `#rcltest`; then a banner "Test setting, not a registered verdict" is shown above every tab while a test verdict is set. `RCL6_REGISTERED`, `RCL6_FROZEN`, `RCL6_CONSTANTS` (and `.VERDICT`) are deep-frozen. Test libraries now open the page with `#rcltest`. | Make `testMode()` return true / drop the freeze lines after `DEMO_WEEKS` in `rcl6-constants`. |
| D-d | Flat-forecast wording: headline "If recent weeks continue" (A only: "AI use if recent weeks continue"; B only: "Ratings if recent weeks continue"), legend "Recent average", tap chip and (i) sheet carry the band copy ("Likely range: where the next 4 weeks will probably land, 8 times in 10. It is the range of the 4-week share, not of one week.") and "This is not a prediction of AI's effect. It repeats what was logged recently." Chart B table caption "Past ratings, newer weeks count more". | Strings in `viewForecast`, `KEYS.forecast`, `infoSheet`. |
| D-e | 23-12 (`m1_alpha` for o > T) deferred until after the registered run; `forecast_v6.py` untouched. `tests/adv_v6_python.py` keeps its strict xfail. | After the run: pad `cnt` in `predict`, refresh the freeze (new amendment). |

## 2. Fixes (ordered list of docs/24 section 9)
1. **23-01 per-chart state** (`viewForecast`): each chart is FC (forecast drawn, from the model result), HIST (verdict not ADOPT/KEEP, "No forecast. Logged data only.") or WAIT (allowed, data short or stale; progress bars). Page state: F-MIN if chart A waits, F-PARTIAL if only chart B waits, F-RICH/F-DEMO if any forecast, F-HISTORY only if both HIST. Headline is a function of what is drawn ("If recent weeks continue" / A only / B only / "Not enough data yet" / "No forecast available"). "Try demo data" is offered whenever real data draws no forecast. Proof: `debug_v6/matrix_fix.mjs` fresh run, 96 cells (6 situations x 4 x 4) plus 16 clock cells: **0 contradictions, 0 page errors** (`debug_v6/matrix_fixed.json`; invariants in the script: headline vs drawn marks, tag vs card, per-card "No forecast" line vs marks, legend vs marks, real-data forecast only for ADOPT/KEEP). The old `matrix_shipped.json` (11 contradictions) is kept as evidence.
2. **23-09 ribbon by product**: `RCLFore6.forecast` clamps ADOPT to KEEP-EXPERIMENTAL for a baseline product (F6, chart A) on entry (the parity-tested `permission`/`displayForecast` are untouched); each forecast card carries its own "Experimental" tag (A always, B only for KEEP); the demo keeps one page tag by the weaker verdict (so demo ADOPT now reads "Experimental").
3. **23-02 word budget** (strict rule): R-RICH 49, R-DEMO 52, R-EMPTY 19, F-RICH 39 (38 without class menu), F-DEMO 45 (43), F-HISTORY 41 (39), F-MIN 30, F-PARTIAL 32 (30). Cuts: Teacher, Half, Most, A little, Subjects, By grade, "Need N", My data/Demo switch removed, at most 5 subject rows and 5 grade groups drawn (all in the tables). F-MIN, F-PARTIAL and R-EMPTY stay below 35 by design (DD8); R-DEMO 2 over 50 is the true count of the testing-only demo view.
4. **23-03**: sixth bar "Unknown" (student AI, amount not recorded) so the bars add to 100 % and the headline count equals the student-AI rows; subject aria always "N percent of M lessons"; new colour `--ux` (grey, contrast checked by ui_v6_colour).
5. **23-04** segment label printed only if it fits (7 px/char + 6); **23-05** left margin 44 px for the y ticks (test: no text starts left of its SVG); **23-14** "No forecast available" / "No forecast. Logged data only."; **23-11** `<html lang="en">`, v6 title (moved into `<head>`), v6 banner, v6 Setup text.
6. **23-15 clock**: if the last lesson is more than 7 days after the device date the data are not fresh, reason "clock", text "Check the date on this device." (option `clockBehind` of `forecast`, real data only).
7. **23-10** see D-c. 23-06, 23-08 no change (as the debugger).
8. **23-13 guard and freeze** (done last): `src/rcl/cli.py` guard code only (`check_freeze`, `write_freeze`, called by `--final` generate and analyze); new dated section 15.7 "Amendment F" appended to 20b (integrity freeze, no statistical change); `scripts/make_freeze_v6.py` wrote `results_v6/dev/freeze.json` (src hashes of all 34 files, hash of 20b, hash of the golden file, hashes of the page scripts except `rcl6-registered`, listing hash of `data_v6/eval` (975 files; paths and sizes only), the registered manifest `cb82...` copied as a recorded value, not recomputed because that would read the registered files). Blocks tampering: `tests/test_v6_freeze.py` (9 tests on temp copies: src edit, new src file, 20b edit, golden edit, page script edit while `rcl6-registered` stays free, eval listing change, existing `results_v6/final`, missing freeze) all pass.

Caveat for the lead: the guard checks the eval listing, not the content manifest; recomputing `cb82...` needs the exact algorithm of the original manifest (not recorded) and reading the registered files.

## 3. Test changes (no existing test edited to make a failing statistic pass; each is an expectation that the fixes legitimately change)
- `ui_v6_lib.mjs`: counter is now the strict rule (`.ax` words counted except numeric ticks and "Now"; no de-duplication); `EXPECT_WORDS` new; page opened with `#rcltest`.
- `ui_v6_words.mjs`: headline pattern (flat wording), per-state design word lists (cut list, Unknown, per-card tags), teacher subject names filtered from the design list, one fixed expected count per state, R-DEMO allowed 52, KEEP variant 40.
- `ui_v6_marks.mjs` T24: row labels. `ui_v6_behaviour.mjs`: T19 (the My data/Demo switch is gone), T20 (ADOPT clamped on the baseline product; per-card tags), T21 (aria text of chart A and history aria).
- `e2e_forecast_v6.mjs`: section 1 oracle is per chart (was the verdict-of-usage oracle that encoded 23-01), tag checks per card, demo ADOPT tag, forecast() tag with the clamp, one-block edit check per card.
- `adv_v6_app_logic.mjs` S1: ratings rows follow the ratings verdict; leak check scoped to chart A. `adv_v6_lib.mjs`, `debug_v6/lib.mjs`: `#rcltest`.
- New: `app_tests/fix_v6_checks.mjs` (67 checks: lang/title, hook gating, frozen constants, banner, 23-03, 23-04, 23-05, 23-15), `tests/test_v6_freeze.py`, `debug_v6/matrix_fix.mjs`, `debug_v6/fix_lines.mjs`.

## 4. Results
pytest `tests/`: 208 passed (199 old + 9 new), 0 failed. `tests/adv_v6_python.py`: 19 passed, 1 xfailed (23-12, deferred by D-e). `parity_v6.mjs`: all agree, all mutants caught. `ui_v6_words` 905, `ui_v6_marks` 21098, `ui_v6_colour` 2064, `ui_v6_behaviour` 261, `ui_v6_shots` 41, `e2e_forecast_v6` 534, `shots_forecast_v6` 48, `fix_v6_checks` 67: 0 failures. `adv_v6_app_logic` 215 passed (was 16 failed). `adv_v6_a11y` 58 passed, 2 failed: the known tab-button focus artefact (outline appears only with the Tab key), `html lang` now passes. `adv_v6_colour`: 2 failures, the known nine-subject CVD limit 23-06 (4.78 light, 6.03 dark; design accepts 4.5). `adv_v6_screens`: no horizontal scroll; counts as in section 2.
Screenshots: every contact sheet (22) and every `fc_*` image (44, as montages) of `app_tests/shots_v6/`, including protan, deutan, tritan and grey versions, and all 56 regenerated `shots_adv_v6/*.png` (montages) were opened. No new defect (test banner, stale toast and table-column wrapping in the opened tables are test/capture artefacts or pre-existing). `shots_adv_v6/sheets/` were not regenerated by the test (old content; ignore them).

## 5. sha256 of the v6 src files and pinned inputs before the registered run
| File | sha256 |
|---|---|
| __init__.py | `2f29bf074583409f6f2973d3633e0db50c0401f573929cf28303712b0628adf9` |
| arr.py | `f6d4b96144edbe7309c798fe54815ff284dbb4769a1a6ffa93c3ab317ac589aa` |
| arr_ext.py | `8df7ee792647e92a5b95ee7444ccefda80c2f836570e270ce61bb52f4604f0c3` |
| arr_real.py | `2959dc384917b6cf1b87da89c1259aa8c7e28f599904cd5e65a3fc66065942bf` |
| baselines.py | `f012ddb252bfd772765a6494667c7bc9052fadde654521b418b9142589ef0f9d` |
| cli.py | `2c4791af0277a75cc4b306607c97f3a72aa892aba5c19b31d3b0b7ef256d1a87` |
| devstudy_v6.py | `881cd55d023be19f4368b86ec941597dc6fd28254c1ee44d8f06cbe0bd3a0a4f` |
| evaluate.py | `9c76125a6bb0c43f7010f0f89001d83fc23e810bf36e707156a975d12efbd3f1` |
| evaluate_ext.py | `728cbad7291d7c177c11b9b6fef33212579a8b1c085acc7734826448950d50b9` |
| evaluate_v4.py | `e9332fd1287ae1feb4c3496c889ce058a6d927d8ce217356361d13e080e624c0` |
| evaluate_v5.py | `d1d13713683c9ff7b27ff5dfea317a51aa6132f8db62f73fcf818417f308432d` |
| evaluate_v6.py | `f033d37b388a5501a237626397c06e795ce7daee5d36c65243387ae7a379b93c` |
| forecast_v5.py | `73341cf0d1a80569e82dac891ec67fae5a4cfa036228b2de11f95b0c5ddeed79` |
| forecast_v6.py | `0d09a3eca6a3151836146d5a6f1b9af90b58205275f2d51d5d29c30abf6de887` |
| generate.py | `8a43c7fa1779546607c05bc77e5e2c3a6fd43bcd0732f50241fc6ad233f09a11` |
| ingest.py | `76525fadc87d8cdbe4578da3e19bd1f3ebfaea6dcdd4cf19705b37bfcc7ab907` |
| ingest_ext.py | `8eed1b7cb7fe9daf5db1e41874e9be6fb8d34099455a5fa5cf958d3c09295398` |
| pipeline.py | `7b4b91a34c1ac9580466145717dc453bcf627eaa17907d01f6f182886773f502` |
| pipeline_ext.py | `367cebb27639e788d7a4d03539522f5ea76fac36dcaa28b5ae52ea928aabe89a` |
| pipeline_real.py | `84313e001fb8d6f4026afad2dd6312f98d17ee3b5e3654aea2a17336e839c8fe` |
| pipeline_v4.py | `26372c58834f07cfa68260e23c3815b0615c98f6c7b8883fc62618e847ee14df` |
| portfolio_ext.py | `e8203ece9b0d8a5d25007c7f90d14d28975010ca3c528996ebef6c75b1db1253` |
| portfolio_real.py | `7f8f53eb514fbd2f822eff487465e1842438c87b152871616748dcafc9756054` |
| portfolio_v4.py | `621a102e6370f64ea17e801f0374a61cd67881d1a0bb2b82e58a0283a241ee53` |
| prioritize.py | `e068e656bef2febf14b654df94146ce3f787af0501ca4e799754d9bbcf554589` |
| resilience.py | `e99d5aa9a32b12962d7b4095e3dbfff1b480ef7c06b47bc61006998ecb065b67` |
| resilience_ext.py | `8b53812d1b90e9cc97185c4a75214d9ea82670555b1ee79f88e158d1f1ecff89` |
| resilience_real.py | `f06b58c754dec747399dd49306ec336fa885704fa8a6e847e1b903ec8141b223` |
| schema.py | `c45ab0255be9ab6c6f2587b93d9c3cb0091fb6d9720b70cfec827e2a664017f0` |
| synth.py | `d4cf14b6676ca80aaf5712dd5df119b6aa0a46211b43f666d1f51b2ccb96fcd4` |
| synth_ext.py | `573268294b4c2293f3fb260afca5386e3257cfd1d4651dd6307e1aa2718ba204` |
| synth_v5.py | `c14872f4544c873f2be4d4f792d838ca2e62ab60fcf36847351d2966ef259158` |
| synth_v6.py | `a2faea052c4cd4078e352558de0eb2da20d2c3a1bd9eddece046a137ca666c38` |
| viz.py | `68cc3cb5247455d121e8ebb81d3a1513abf9c48ccf33c6a54fd4be586fa3ce28` |

Pinned page scripts (`starter/ai_class_log_v6_proposed.html`):
| Script | sha256 |
|---|---|
| rcl6-constants | `23e9c4abea87d415a0a89bc935a0e892184488d1803adeb4c76a0e5adcd92b07` |
| rclfore6-src | `3f38db4fbe90dc660a6f0a5fa5b794c92b03577cf7a8fccf960d6d6b5bc8ab04` |
| rclviz | `739677c99b44dcab4666c633414575bf7fe21b0b8dc15a3a8b23fd9fe8a3383e` |

`docs/20b_V6_PREREGISTRATION.md` (with 15.7): `2803ceedff439c1fd33d6ec79e112d4a310cb8981509307ed3c5c16f92a64212`; `tests/golden_v6/golden_v6.json`: `91423e2266270cd92ee71d152c5e5bbe469501f7a47d7c486e5378ea2e1759a2`; eval listing: 975 files, `9536db9f8a8017d9e335d73d2f63e0ed55b8b803f2a4d17c85fd535934a32ff5`.
Ordering for the registered run: nothing else may change after this freeze; after the run only the `rcl6-registered` block of the page (verdicts) is edited (free by the guard).
