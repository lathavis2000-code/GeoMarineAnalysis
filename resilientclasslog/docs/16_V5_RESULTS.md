# 16 V5 RESULTS (the single registered evaluation)

**SYNTHETIC DATA. Research prototype, not validated. No real student data. No claim about real-world AI effects on learning.**
Generator, model families and baselines come from one author; truth is known and partly shaped like the candidates. Nothing here says anything about real classrooms.

## 0. Verdicts (as run)

| Target | Primary (chosen on selection window) | Verdict | Why (pre-registered rules, amendments A1-A3 applied) |
|---|---|---|---|
| U-A (P of student AI use) | HLC, c = 2.0 | **DROP-FORECAST** | P1 fails (h=4 gain +0.008, CI [-0.017, +0.032], below +0.02); N4 fails (null world: -0.032 nats vs Trail, limit -0.01). N5 also fails (0.306 shown, limit 0.30; N5 is not a verdict rule). |
| U-B (P of "most" given student use) | HLC, c = 2.0 | **DROP-FORECAST** | P1 fails (h=4 +0.019, CI [+0.002, +0.037]: lower bound > 0 but gain < 0.02; h=8 +0.010, CI [-0.017, +0.034]). N1-N4 pass. P3 and P4 also fail. |
| E-IMP (teacher impression) | HOD, c = 1.5 | **DROP-FORECAST** | P1 PASSES (h=4 +0.040 [0.031, 0.050]; h=8 +0.042 [0.031, 0.054]; positive in 5 of 5 worlds at both horizons). Fails N2 (false dose-response claims 0.078 > 0.05, 9 of 115 teachers) and N3 (false level label 0.138 > 0.10, 9 of 65 shown null cells). P2 and P4 also fail. |
| E-RES (result chip) | HOD, c = 1.5 | **DROP-FORECAST** | P1 fails (h=4 +0.012 [-0.004, +0.027]; h=8 +0.005 [-0.015, +0.025]). N1-N4 pass only vacuously (0 gated null cells; gated confirmation n = 1 at h=4, 0 at h=8). |

Per rule section 7 any N1-N4 failure or a failed P1 gives DROP-FORECAST, so all four targets are DROP-FORECAST. E-IMP is the near miss: it has real skill over baselines but fails two null-world guards, both by small margins on small counts (see section 5). Nothing was re-adjudicated.

## 1. What was run, integrity record
- Command: `PYTHONPATH=src python3 -m rcl.cli analyze --v5 --final --workers 4`, run once, uninterrupted (started 19:01 UTC, finished 20:12 UTC on 2026-12-01; selection 1339 s, confirmation 2384 s, null 488 s wall). Data from `generate --v5 --final` (seeds 6101-6105, null 6199; 0 loader issues). No checkpoint was needed; no restart. Output in `results_v5/final/` (`summary.json`, `selection.json`, `*_rows.csv.gz`, `confirmation_lost.csv`).
- `src/` (all .py, sorted-file sha256 of sha256s): `a9bc9fe5dcf43907d5209261c6c8084a4293b9abb41299bed8527c692deb26bc` before Part A, after Part A, after generate, and after the run (unchanged). `docs/14b_V5_PREREGISTRATION.md` sha256 `13908650004c7593b4aaf0e1b7edb6ae13b7efc96acb9841e75c998371a6e2f8` before and after (frozen lines plus A1-A3 only). No constant, test or threshold was changed after the run started; no tuning.
- Calibration (section 5.1 per A2), selection window, 80% latent coverage at c = 1.0/1.25/1.5/2.0: U-A .462/.550/.623/.739, U-B .447/.534/.608/.731, E-IMP .650/.745/.820/.919, E-RES .620/.727/.813/.918. Chosen c: U-A 2.0, U-B 2.0, E-IMP 1.5, E-RES 1.5. **For both usage targets no c on the grid reached 0.78; the rule's fallback 2.0 applied**, so usage ensembles were under-dispersed at selection (the old pooled rule would have given 2.0 for all).
- Model choice (selection mean log score): U-A HLC -2.085 vs RW2 -2.709; U-B HLC -1.344 vs RW2 -1.616; E-IMP HOD -1.0598, FRD -1.0596, LIN-D -1.0594; E-RES HOD -1.1458, FRD -1.1455, LIN-D -1.1447. FRD/LIN-D are within 0.005 of HOD, so HOD stays (rule 5.2).

## 2. Part A record (app visuals, done before the run)
All 68 state screenshots plus Log and Setup were regenerated (`node app_tests/visual_v5.mjs`, 0 problems) and every one inspected as light/dark contact sheets at 390 and 1280 px (empty, thin, rich, synthetic structured 12/24/36 weeks, null, stale, error, refining, dropped target, Log chips, Setup). The fixed bottom tab bar covers charts in full-page captures; that is a screenshot artifact (checked with the bar made static: usage fan, hatched forecast zone, "now" line all clear). Colour-vision simulations (protan, deutan, tritan, grey) of the forecast screens were made from the screenshots: fan, markers and rings stay distinguishable (shape, hatch and glyph carry meaning, not colour alone). No fan appears when gated (12 weeks, stale, checking, error, dropped); no chart mimics a forecast; dashed ghost curves are gone.
Defects found and fixed (app file only, markup/CSS, no RCLFore numerics):
1. Quizzes & projects diverging chart: the centre dashed line ran through the "1/6", "2/6" count labels. Fix: centre line drawn first, small halo behind the note text (`.vz-halo`, `paint-order: stroke`).
Cosmetic notes not changed: empty Resilience state shows placeholder bars labelled with example class names; the thin-data effect smoother can look confident with five points (it is a plain descriptive line, not a forecast); the null world's "More AI?" card shows per-dose up/down markers by chance (descriptive, with whiskers).
After the fix: `parity_v5` (25/25 mutations caught), `e2e_v5`, `fix_v5_app`, `wc_v5`, `e2e_resilience` all passed (before the Part C constant edit). App sha256: before `af4757b6...a3d018`, after Part A `f6c0aa0f16553dd4a0f4cf61fde3e9c63cc0f642495bc5545d3d44b816cd6e80`, after Part C `7d62643ebc6906142704c88e34d28f73a0ad7bf2c6162c416275c7ed3d2ad573`.

## 3. Criteria per target (confirmation window, origins 24, 28, 32; B = 200)
d = M1 log-score gain over the best baseline (nats per unit), 95% teacher-cluster bootstrap (2000 resamples, seed 6200), [t-interval over 5 worlds in brackets]. "worlds>0" counts worlds with d > 0.

| Target | h | n ungated | d ungated [bootstrap CI] ([t CI]) | worlds>0 | best baseline | n gated | d gated [CI] |
|---|---|---|---|---|---|---|---|
| U-A | 4 | 2023 | +0.008 [-0.017, +0.032] ([-0.036, +0.054]) | 3/5 | Trail | 660 | -0.029 [-0.068, +0.011] |
| U-A | 8 | 1316 | +0.083 [+0.043, +0.122] ([-0.018, +0.191]) | 4/5 | Persist | 113 | +0.021 [-0.094, +0.146] |
| U-B | 4 | 1909 | +0.019 [+0.002, +0.037] ([+0.006, +0.031]) | 5/5 | Trail | 355 | -0.005 [-0.043, +0.031] |
| U-B | 8 | 1247 | +0.010 [-0.017, +0.034] ([-0.029, +0.051]) | 3/5 | Trail | 78 | -0.011 [-0.107, +0.088] |
| E-IMP | 4 | 1926 | +0.040 [+0.031, +0.050] ([+0.032, +0.049]) | 5/5 | Trail | 199 | +0.024 [+0.011, +0.036] |
| E-IMP | 8 | 1257 | +0.042 [+0.031, +0.054] ([+0.028, +0.056]) | 5/5 | Trail | 32 | +0.002 [-0.024, +0.028] |
| E-RES | 4 | 1579 | +0.012 [-0.004, +0.027] ([-0.002, +0.024]) | 5/5 | Persist | 1 | not estimable |
| E-RES | 8 | 1029 | +0.005 [-0.015, +0.025] ([-0.022, +0.029]) | 4/5 | Persist | 0 | none |

Pass table (P1 skill, P2 gated skill, P3 coverage, P4 reliability):

| Target | P1 | P2 | P3 | P4 | Comment |
|---|---|---|---|---|---|
| U-A | fail | fail | pass | pass | calibrated but no better than Trail at h=4; the gate chooses losers (gated d is -0.029) |
| U-B | fail | fail | fail | fail | 80% coverage .906/.886 (band .70-.88); slope .33/.26 |
| E-IMP | pass | fail | pass | fail | P2: gated d .024 < ungated .040 - 0.01; slope .70/.62 < 0.8 |
| E-RES | fail | fail | pass | not required | ECE .097/.085, slope .07/.09 (no usable discrimination) |

Coverage of the latent target, confirmation, ungated (80% / 95%, bands .70-.88 / .90-.985):

| Target | h=4 | h=8 |
|---|---|---|
| U-A | .834 / .953 | .761 / .910 |
| U-B | .906 / .974 | .886 / .969 |
| E-IMP | .867 / .972 | .864 / .974 |
| E-RES | .833 / .953 | .828 / .950 |

Reliability (ECE, calibration slope; 5 equal-count bins), h=4 / h=8: U-A .011, .93 / .031, .82; U-B .075, .33 / .081, .26; E-IMP .031, .70 / .040, .62; E-RES .097, .07 / .085, .09 (descriptive).

Secondary, descriptive (candidate, ungated, same units; computed from `confirmation_rows.csv.gz` after the run; CRPS only exists for ensemble models). MAE = |posterior mean - truth| of the latent rate (usage) or of the net score (effect); in brackets MAE against the observed share:

| Target h | Candidate CRPS | Candidate MAE (obs) | Trail MAE (obs) | Persist MAE (obs) | RW2 / LIN-D / FRD CRPS |
|---|---|---|---|---|---|
| U-A 4 | .0709 | .098 (.147) | .099 (.146) | .114 (.154) | RW2 .126 |
| U-A 8 | .0903 | .126 (.169) | .130 (.171) | .137 (.176) | RW2 .163 |
| U-B 4 | .0834 | .114 (.236) | .117 (.239) | .129 (.244) | RW2 .164 |
| U-B 8 | .0924 | .128 (.238) | .123 (.235) | .127 (.241) | RW2 .193 |
| E-IMP 4 | .0664 | .094 (.223) | .115 (.232) | .127 (.238) | LIN-D .0664, FRD .0667 |
| E-IMP 8 | .0715 | .101 (.220) | .117 (.228) | .127 (.237) | LIN-D .0715, FRD .0717 |
| E-RES 4 | .0811 | .114 (.343) | .118 (.342) | .109 (.341) | LIN-D .0812, FRD .0806 |
| E-RES 8 | .0848 | .120 (.336) | .117 (.336) | .110 (.332) | LIN-D .0849, FRD .0841 |

Share of units that clear G1 / pass the full gate (G1, horizon cap, G2 >= 0.01, G4) at h=4: U-A .73 / .33, U-B .39 / .19, E-IMP .17 / .10, E-RES .00 / .00. Gated at h=8 (horizon cap): U-A .09, U-B .06, E-IMP .03, E-RES .00. E-IMP gated share by origin 24/28/32: .05/.09/.18. Median 80% width at h=4: U-A .34, U-B .47, E-IMP .34, E-RES .39; "very uncertain" (width > 0.5): .12, .43, .03, .07. Units lost (survivor bias, section 4): per target 130 teacher-cell units with < 8 weeks, plus 1031 (U-A), 1214 (U-B), 1187 (E-IMP), 1762 (E-RES) with an empty target block (`confirmation_lost.csv`).

Dose-response shape (M6/P5, E-IMP, origin 28, teachers with a dominant class and all three doses >= 8 ratings, n = 43): label accuracy HOD .30, FRD .21, LIN-D .00; the criterion (HOD exceeds LIN-D by >= 0.10 on hill and threshold-then-harm) is formally met, but the margin comes from LIN-D never outputting the non-monotone labels. By family (HOD): hill .62, mild harm .63, flat .47, cliff .38 (expected failure), threshold-then-harm .00. Spearman with true f: HOD .34, LIN-D .41, FRD .45. HOD does not beat the linear ablation in log score (E-IMP h=4: -1.0389 vs -1.0389).

Compute (M8, Python reference, 4 workers): see section 1. P6 (JS under 4x throttle) was measured in the fix round, not here: first result (B = 100, 3 targets) 1.75 s median at 4x, max 1.89 s; B = 200 and G2 follow progressively (docs/15d section 2.6). Python single-core estimate 5 h for the full run.

## 4. Null world 6199 (no trend, no effect; A1: class baseline u_c = 0)

| Target | N1 false trend claims (<= .05) | N2 | N3 (<= .10) | N4 vs Trail (>= -0.01) | N5 shown (<= .30) | gated n |
|---|---|---|---|---|---|---|
| U-A | .000 pass | - | - | **-0.032 FAIL** | **.306 FAIL (not a verdict rule)** | 126 |
| U-B | .011 pass | - | - | +0.019 pass | .247 pass | 95 |
| E-IMP | .000 pass | **.078 FAIL** (9/115 teachers, limit .05) | **.138 FAIL** (9/65 cells) | +0.057 pass | .171 pass | 65 |
| E-RES | no gated cells | - | no gated cells | +0.026 pass | .000 pass | 0 |

Reading: the usage model fits an S-curve to flat noise and loses to the trailing mean once inflated enough to cover (D16, written down in advance, confirmed). The ordinal effect model is better than the baselines in the null world too, but its dose-response and level labels fire slightly too often for the registered limits. With 115 teachers and 65 cells, 9 events each is not far from the limit by sampling noise alone, but the rule is the rule.

## 5. Expectation (written in advance, 14b section 7) versus outcome

| Expectation | Outcome |
|---|---|
| U-A and U-B probably reach P1 under S-curve worlds, struggle on double-bump and unrecorded shocks | Mostly wrong for P1: pooled over all worlds neither reaches +0.02 with CI above 0 at both horizons. U-A is better than baselines only at h=8 (vs Persist). I did not break results by curve family. |
| E-IMP mostly gated out in first 28 weeks, gated share at origin 28 20-40% | Gated share at origin 28 was 8.5% (G1 clear 17%); lower than expected. |
| E-RES likely DROP or KEEP-EXPERIMENTAL because of small n | DROP, via P1; the gate essentially never opens (1 of 1579 units). |
| HOD vs LIN-D gain only where truth is non-linear | No gain in log score anywhere; shape recovery is weak (HOD .30 label accuracy). |
| D16 awareness: U-A probably DROP via N4 | Confirmed (-0.032). |
Unexpected: E-IMP had the clearest skill (positive in every world, both horizons) and still failed on null-world claim guards; the calibration step could not reach 0.78 selection coverage for usage; U-B is over-covered at confirmation (.906) after an under-covered selection (.731), meaning selection-window coverage did not transfer.

## 6. Gating consequence for the app
- G4 verdicts: all four targets DROP-FORECAST, so the app must not show any forecast fan. Edited only `FC.VERDICT` in `starter/ai_class_log_v5_proposed.html` (line 283) to `"DROP-FORECAST"` for U-A, U-B, E-IMP, E-RES. With these constants the Forecast screen says the forecast is not available and draws the slashed "not available" state on the Usage, Effect and More-AI cards; descriptive charts (history, resilience) remain. This is the state visualised in `fore_dropped-target_*` shots.
- Re-run after the edit: `parity_v5` fails exactly the four `FC..VERDICT.*` constant comparisons (the Python `FC["VERDICT"]` still holds the pre-run `None`, `src/` is frozen by instruction; everything else passes, 25/25 mutations caught); `e2e_resilience` and `wc_v5` pass; `e2e_v5` (stops at the 12-week check whose expected headline is "Not enough data", now "Usage forecast not available", then waits for a fan that is no longer drawn) and `fix_v5_app` (2 checks that need an enabled forecast: D4 not-stale headline, D3 "checking" state) fail for the same reason. These were all passing with `VERDICT` = null just before this edit. They are tests of forecast display, which the verdicts disable; the Python constant and those tests need updating together in a later, separate change (not done: tests and `src/` frozen).
- To keep the forecast machinery available to researchers: the Setup sandbox sets verdicts per world via `RCLApp.setVerdict`; the shipped default is DROP.

## 7. Honest reading
- Our generator, our families: usage truth is an S-curve for 70% of classes, which the HLC model fits by construction, and yet it did not beat a trailing mean by a margin that matters. That is a meaningful negative for the usage forecast in this design (60 teachers, 3 classes each, 12 sessions per block).
- E-IMP is predictable better than baselines because the generator makes impressions depend on stable class and teacher effects the model learns; that is partly circular and teacher impressions are not test scores.
- Association, not causation: dose is independent of class effects in the generator (flatters the estimate); no confounded variant was run in this evaluation.
- Teacher impressions are biased by construction; forecasts of impressions are not forecasts of learning.
- Calibration was achieved for U-A and E-IMP/E-RES coverage, but the reliability slopes below 0.8 (E-IMP .70/.62, E-RES .07) say predictions are too spread out relative to what happens; coverage of the latent target and reliability of the observed outcomes diverge.
- Sampling: 5 worlds, 60 teachers each, 3 origins; per-world signs vary for U-A. Null-world N2/N3 rest on 115 and 65 units.
- Numbers in section 3 for CRPS/MAE/gated shares are descriptive and were computed after the run; they feed no verdict.

## 8. What a real pilot would need
Real longitudinal logs from many teachers over a full school year (the generator's 40 weeks with ~12 sessions per block is already thin), external outcome measures separate from impressions, a pre-registered analysis with teacher-level clustering, consent and privacy review, class-level confounders (task changes, policy, subject), a second null (a true no-effect period), checks that forecasts reduce rather than increase over-reading by teachers, and the staged plan in docs/12. Forecasts should stay off until a pilot shows skill over simple trailing means on real data.

## 9. Figures (all SYNTHETIC DATA)
- `docs/fig16/fig1_coverage.png`: coverage by target and horizon against the P3 bands.
- `docs/fig16/fig2_reliability.png`: reliability curves (h=4).
- `docs/fig16/fig3_skill.png`: log-score gain versus best baseline, ungated and gated, with CIs.
Script: `scripts/v5_figs.py` (reads `results_v5/final/summary.json`). The pre-registered "fan examples" figure was not produced (the per-unit fan arrays are not stored in the result rows); this is a deviation in reporting, not in statistics.

## 10. Deviations
No change to the registered evaluation. A1-A3 as appended to 14b section 10. Part A changed only the app file (one cosmetic fix, section 2) and Part C only the four VERDICT constants. Not done: Laplace/adaptive-Metropolis ablations (14c item 8), sensitivity runs (tau x0.5/x2, B = 100, drop LIN-D), confounded-dose stress test, fan-example figure.
