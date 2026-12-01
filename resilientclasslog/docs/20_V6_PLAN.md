# 20 V6 PLAN: a forecast of the future effect of AI in the classroom, with an honest minimum-data rule

SYNTHETIC DATA. Research prototype, not validated. No real student data. No claim about real-world AI effects on learning. Impressions, not test scores.

Read with: `docs/20a_V6_REQUIREMENTS.md` (user requirements, lead decisions, visual rules), `docs/20b_V6_PREREGISTRATION.md` (FROZEN, sha256 `9749572c148fd935440d400ccb7f5c27a0af8d4cadf270504a54d3f314b60d94` at writing; the coder re-checks it), `docs/16_V5_RESULTS.md`, `docs/13_V5_PLAN.md`. This plan edits nothing in `src/`, `starter/`, `tests/`.

## 1. Honest starting point and risks
- v5 failed: all four forecast targets DROP-FORECAST (docs/16). The v5 app therefore shows no forecast. v6 is a second, differently built attempt, not a rescue: nothing in v6 may be tuned on the registered seeds and a second all-DROP outcome is a real possibility (20b section 12 puts it near 10%; "nothing ADOPT" near 45%).
- Data per teacher is small: a teacher logs about 10-14 sessions per week across 3 classes, of which perhaps 30-50% involve students using AI and 70-85% of those get a rating. A teacher has about 20-40 ratings in 8-12 weeks and rarely more than 100 in a term. The pooled level triples the data of a v5 cell but forecasts of ratings stay noisy.
- The honest product may turn out to be "recent weeks carried forward, with a calibrated band" (KEEP-EXPERIMENTAL), not a clever model. That is acceptable and must be worded so (no "AI predicts").
- The generator is ours; impressions are partly circular by construction; minimum-data numbers from synthetic teachers are a lower bound for real ones; null-world and claims are the likely failure points (v5 died on them).
- Process risks: agents tuning after looking at registered data (forbidden, hash checks), UI text over the 35-50 word budget, legends not matching marks (the v5 complaint), JS/Python drift (parity test), runtime of M3 (about 1.5 s per teacher-origin in Python).

## 2. User-facing definition: what "forecast of the future effect of AI in the classroom" means
**What is predicted** (all about what the teacher will LOG, never student learning, never a cause):
1. **How much AI**: "Of your lessons in the next 4 (or 8) weeks, about X% will have students using AI" (V-USE), with an 80% band.
2. **How it will seem** (the effect forecast, V-IMP): "When students use AI and you rate it, expect about a% helped, b% same, c% got in the way" with 80% bands, plus one headline word for the most likely group. Net = helped minus got in the way is shown as a small tick, not as a score.
3. **Optional**: "most of the lesson" share (V-HEAVY) and the same two forecasts per subject-band (cell) if those targets earned a verdict.
The sentence the app may say: "If recent weeks carry on, next 4 weeks: about 30-45% of lessons with AI; of rated AI lessons, about 40-55% 'helped'." Never "AI will improve results", never "because". Always: "impressions, not test scores" and the research-prototype / SYNTHETIC tags.
The display is a forecast band for the share the teacher will actually see in the log (central 80%), not a latent rate.

**Minimum-data rule in plain words** (numbers marked [] are placeholders filled by Amendment M from dev seeds; expected ranges in 20b section 5.2):
"A forecast unlocks when you have logged at least [12] weeks, at least [40] lessons in the last 8 weeks, and (for the 'how it seemed' forecast) at least [25] ratings in the last 12 weeks, and you logged this week or last week. Eight-week forecasts need a bit more [W8, S8, R12]. Until then you see what you have logged."
Progress display (designer to draw, ring or three small bars with counts, no sentences): weeks done / needed; lessons done / needed; ratings done / needed; a clock icon for "logged recently". Visible words per screen stay within 35-50 (axis ticks and aria text excluded).
Shown to a teacher only if the registered verdict for that target and horizon is ADOPT or KEEP-EXPERIMENTAL (20b section 14); for DROP the screen says "forecast not available" and shows history only. If data are enough but the verdict is DROP, there is no unlock ring (nothing to unlock).
If there is not enough data (or the person simply wants to see how it looks), the user can generate a SYNTHETIC world in Setup (as v5), where the visual may be drawn with the SYNTHETIC ribbon and, when the target's verdict is DROP, the tag "illustration, model not validated".

## 3. Pipeline and agents (all in `resilientclasslog/`; nobody commits or pushes; the lead commits)
Order: planner (this) -> designer -> coder (Python, then JS port) -> tester -> debugger -> fixer -> reviser/rerunner -> summary. The dev phase (D1-D4 below) runs before any registered seed exists. Nobody edits `20b` above its amendments section; nobody changes a constant or threshold after the registered run starts.

| Step | Agent | Reads | Creates or edits | Delivers |
|---|---|---|---|---|
| 0 | Planner | 20a, v5 docs | `20b`, `20` | this plan and the frozen pre-registration |
| 1 | Designer | 20a, 20, 20b, `starter/ai_class_log_v5_proposed.html`, screenshots | `docs/21_V6_DESIGN.md` (screens, tokens, legends, word budgets) | design for Now, Forecast, progress, Setup demo, per-verdict states |
| 2 | Coder (Python) | 20, 20b, 14c | `src/rcl/forecast_v6.py`, `src/rcl/evaluate_v6.py`, `src/rcl/devstudy_v6.py`, thin v6 additions to `src/rcl/synth_v6.py` (wrapper around `synth_v5.generate_world`, `--n-teachers`), `src/rcl/cli.py` (`generate --v6`, `analyze --v6 --dev/--final`), `tests/test_v6_*.py`, `scripts/v6_golden.py`, `tests/golden_v6/`, `scripts/v6_figs.py` | `docs/22_V6_BUILD_NOTES.md` |
| 3 | Dev study (coder, same step) | dev data only | `results_v6/dev/{selection.json,mindata_rule.json,*.csv}`, `docs/20c_V6_MINDATA_RULE.md` | frozen constants, Amendment M appended to 20b |
| 4 | Coder (JS / app) | 21, 22 | `starter/ai_class_log_v6_proposed.html` (copy of v5, v5 file untouched), `window.RCLFore6` | JS port, new screens, Setup demo; notes appended to 22 |
| 5 | Tester | all above | `tests/`, `app_tests/*_v6.mjs`, `docs/23_V6_TEST_REPORT.md` | findings, reproducers |
| 6 | Debugger | 23 | read-only, `docs/24_V6_DEBUG_REPORT.md` | root causes |
| 7 | Fixer | 24 | minimal fixes with regression tests, `docs/25_V6_FIX_LOG.md` | logged decisions on the user's behalf |
| 8 | Reviser / rerunner | all | registered run, app constants from verdicts, `docs/26_V6_RESULTS.md` | as-run results; app `FC6.VERDICT` set |
| 9 | Summary | 26 | `docs/27_V6_SUMMARY.md` (one page, plain words) | status |

## 4. Files, interfaces, acceptance tests

### 4.1 Python reference (`src/rcl/forecast_v6.py`)
Pure numpy (scipy only in tests). Imports `forecast_v5` (frozen) for the ordinal bootstrap, `Mulberry32`, `fnv1a32`, `dose_mix`, `block_weeks`. Must expose:
- `FC6`: one constants block: grids, caps, claim constants (section 9 of 20b), verdict dict (all `None` until the run), the frozen hyperparameters and min-data rule (loaded from `results_v6/dev/*.json` after Amendment M; the same values embedded in the HTML).
- `pooled_series(table)` and `cell_series(table, cell)`: weekly counts (n, y; intensity answered, most; impression category counts; dose counts) from `ingest.weekly_table`.
- `data_volume(series, o)` returns W, S8, R12, F, and per-dose rating counts; `unlocked(series, o, target, h, rule)` returns (bool, progress dict {weeks, sessions, ratings, fresh}) used verbatim by the app progress display.
- `m1_predict`, `m2a_predict`, `m2b_predict` (closed form), `m3_predict` (ensemble), `baseline_predict(name)`; each returns a pmf function over the observed block counts and the displayed band (share, 80%).
- `logscore_pmf`, `rpit`, `crps_share`, `reliability`, `coverage` as in 20b section 6.1.
- `claims(series, target, o, rng)`: trend, level, dose claims with permutation p-values (4999 permutations, mulberry32 seeded by FNV-1a of `"v6|target|claim|<rows>"`).
- `verdict(...)` applying section 8 of 20b; `app_permission(verdict, claims_enabled)` giving what the app may show (section 14).
Acceptance tests (pytest, `tests/test_v6_*.py`): pmfs sum to 1 for all closed-form models and ensembles; log score vs scipy `betabinom`, `dirichlet_multinomial`; phi cap keeps the mean; kappa -> large recovers all-history share; H = inf equals uniform weights; M2a with kappa_p large equals M1; M2b with kappa_s = 0 equals M1; leave-one-out school prior excludes the teacher; baselines normalised; rPIT uniform on simulated data (KS p > 0.01); CRPS vs brute-force; permutation p-values uniform under the null on simulated data; claim edge cases (just below / above thresholds); `unlocked` edge cases (W 11 vs 12, a break week, stale, one dose only); same seed gives same claims; v5 modules' sha256 unchanged; generator byte-identical to v5 for the same arguments; CLI refuses 7101-7105 and 7199 without `--final` and refuses `--final` unless Amendment M exists and its hashes match; disclaimer strings present.

### 4.2 Evaluation (`src/rcl/evaluate_v6.py`, `devstudy_v6.py`, `cli.py`)
Commands:
```
export PYTHONPATH=src
python -m rcl.cli generate --v6                      # dev: 7001-7003 (60 teachers), null 7099 (150) -> data_v6/dev
python -m rcl.cli analyze  --v6 --dev --calibrate    # dev step A+B: grids, phi_h, selection.json
python -m rcl.cli analyze  --v6 --dev --learning     # dev learning-curve study and rule search -> mindata_rule.json, 20c
python -m rcl.cli generate --v6 --final              # ONLY after Amendment M: 7101-7105 (100), null 7199 (450)
python -m rcl.cli analyze  --v6 --final --workers 4  # THE registered run (one go)
```
Acceptance: dev commands run end to end on dev data only; `selection.json` lists per target the grid winners and ranking; `mindata_rule.json` lists W, S8, R12, F per (target, horizon) with feasibility tables; thinning figures exist; the power note is produced. Registered run reproduces `summary.json` with every criterion of 20b section 8, per-world values, cluster CIs, claim counts with Clopper-Pearson bounds, and breakdowns of 20b section 10. A mutation test (change phi_h or the rule) changes verdict inputs. Compute expectation: closed-form models milliseconds; M3 about 1.5 s per teacher-origin; registered run about 30-60 min on 4 workers; checkpoint per world so an interruption does not restart everything (a lesson of v5 14c risk 1).

### 4.3 JS port (`starter/ai_class_log_v6_proposed.html`, `window.RCLFore6`)
Same API names and constants as Python. Closed-form models, rPIT not needed in the app, claims via mulberry32 permutations, `unlocked`, `progress`. M3 only if selected for V-IMP: reuse the v5 `RCLFore` ordinal bootstrap in an inline Blob worker (P6 budget unchanged: <= 3 s median at 4x throttle for B = 200, B = 100 first, then refine). If M1/M2 win, no worker needed.
Acceptance (`app_tests/parity_v6.mjs`, `parity_ref_v6.py`): at least 30 weekly tables (thin, rich, null-like, S-curve, break weeks, missing doses, school prior supplied/not) with tolerances: bands (10/50/90 quantiles) 1e-9 for closed forms, 1e-4 for M3 ensembles; `unlocked` and claim labels identical; permutation p-values identical to 1e-12; a deliberate mutation (change the phi cap, the RNG seed rule, one threshold) must fail. `app_tests/e2e_v6.mjs`: unlock progress reflects counts exactly; no band when locked, when stale, or when the verdict is DROP (real data); synthetic demo draws the band with the SYNTHETIC ribbon and the DROP tag when applicable; sandbox never writes real localStorage; zero network requests; no console errors; 390 px and 1280 px, light and dark; no horizontal scroll.
Visual and copy tests (`app_tests/visual_v6.mjs`): (1) every legend entry matches exactly one mark class drawn and every mark class drawn has a legend entry (DOM check by `data-legend` keys), including the forecast card (no stray ghost circle), history charts, mix bar, donut/stack, "how it seemed", "where"; (2) visible word count per screen between 35 and 50 (axis ticks and aria excluded) with a failing list; (3) colour never the only cue (each category has a distinct shape, pattern or direct label); (4) no overlapping marks or cancelling hatches (bounding-box overlap check on marks of one chart, hatch patterns restricted to one per chart); (5) colour-blind simulations keep categories distinguishable by lightness and glyph; contrast >= 3:1 marks, >= 4.5:1 text; (6) subject colours differ from "AI in lessons" colour; (7) screenshots of all states: empty, thin (progress), unlocked ADOPT, unlocked KEEP (ribbon), DROP (unavailable), stale, synthetic demo for each verdict, null world, error.

### 4.4 Design (`docs/21_V6_DESIGN.md`, designer)
Page shell, tabs, tokens and log flow as `starter/ai_class_log_v5_proposed.html` (20a items 3). Screens: **Now** (resilience; fixes from the screenshots: donut replaced by a single stacked horizontal bar or small multiples, separate qualitative colour for "AI in lessons", one colour per subject with direct labels, "How it seemed" as one three-segment bar in helped / same / got in the way with glyphs and labels, "Where" as labelled bars with plain counts instead of unexplained ratios), **Forecast** (one card for "How much AI", one for "How it seemed", each a band chart with history in a different colour from the band, 'now' line, direct labels, tiny legend that equals the marks), **Progress** (weeks / lessons / ratings / recent), **Demo** control in Setup. Buttons and labels minimal and clear. Each screen 35-50 visible words. The designer lists per verdict state which elements appear (20b section 14).

## 5. Dev phase (D1-D4) in order, before anything registered
- D1 Generate dev data (7001-7003, 7099) and write unit tests; compute nothing about registered seeds.
- D2 Calibrate and select (20b section 4, selection window of the dev seeds only) -> `selection.json`.
- D3 Learning-curve study and rule search (20b section 5.1) -> `mindata_rule.json`, `20c`, figures. Plain-words rule text for the app is generated from the JSON (one template) so the app and the doc cannot disagree.
- D4 Amendment M appended to 20b with hashes; app constants taken from it; code freeze: hash of all `src/` recorded.
Tests, debugging and fixing then use dev data only. If a bug fix changes any number in Amendment M, D2-D4 are re-run and Amendment M is re-appended before the registered generation (never after).

## 6. Registered run (reviser/rerunner)
Preconditions: Amendment M present and hashes match; `src/` hash unchanged since freeze (or a disclosed bug-fix re-run); CLI `--final` guard. One run, one go. Then: verdict table, app `FC6.VERDICT` set per target x horizon (and `CLAIMS_ENABLED` per claim type), `docs/26_V6_RESULTS.md` with the integrity record, and the expectations table from 20b section 12 compared with outcomes. Nothing is re-adjudicated.

## 7. What the app does by verdict (summary of 20b section 14)
| Verdict | Real data (also needs min-data rule and freshness) | Synthetic demo |
|---|---|---|
| ADOPT | band for that horizon; trend/level/dose words only for enabled claim types | visual with SYNTHETIC ribbon |
| KEEP-EXPERIMENTAL | band with permanent EXPERIMENTAL ribbon, no arrows or labels | visual with SYNTHETIC ribbon |
| DROP-FORECAST | "not available", history only, no unlock ring | visual with SYNTHETIC ribbon and "illustration, model not validated" |
Forecasts older than the freshness rule disappear. If V-IMP is DROP but V-USE is not, only the usage card shows; the effect card shows "not available". The honesty strip and "impressions, not test scores" are always visible next to any band.

## 8. Decisions taken for the user (log in `25_V6_FIX_LOG.md`, all reversible)
1. Pooled teacher level as the main target (not per cell); per-cell forecasts optional and expected DROP.
2. Calibrated baselines (same dispersion calibration) as the comparison, so a pass means a better mean forecast, not just a better dispersion.
3. Registered structured worlds use 100 teachers each and the null 450 so that margins and 5% limits are testable; the user may reduce this to 60 and 300 with a longer-run risk of untestable claims.
4. Claim types separate from the forecast verdict; claims need ADOPT.
5. E-RES (result chip) not forecast; kept as descriptive chart.
6. No own-history gate; one static, evidence-derived minimum-data rule.
7. The minimum-data thresholds get one grid step of safety added on top of the dev optimum.

## 9. Definition of done
Frozen 20b and Amendment M before generation; dev constants and rule documented; Python tests pass; JS parity and e2e and visual tests pass on dev; the single registered run completed and reported as-run; app constants set from verdicts; user-facing screens within word budgets with matching legends; summary written in plain words stating clearly what the app may and may not claim. A result in which every target is DROP-FORECAST is a valid, reportable outcome; the app then ships with forecasts off and the demo tagged "illustration, model not validated".
