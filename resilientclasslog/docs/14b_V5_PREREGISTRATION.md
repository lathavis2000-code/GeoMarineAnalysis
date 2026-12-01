# 14b V5 PRE-REGISTRATION (written BEFORE any v5 code)

SYNTHETIC DATA. Research prototype, not validated. No real student data. No claim about real-world AI effects on learning.

Status: frozen on writing. The coder records `sha256(docs/14b_V5_PREREGISTRATION.md)` in `docs/14c_V5_BUILD_NOTES.md` before writing any `src/` code. Any later change goes in a dated "Amendments" section appended at the bottom, with the reason; nothing above is edited. Earlier rounds (docs/10, 11) set the habit: thresholds, seeds and rules are never loosened after seeing results, and failures are reported as prominently as passes.

Companion docs: `docs/13_V5_PLAN.md` (targets, questions, model decision, gate) and `docs/14_V5_DESIGN.md` (visual design). Symbols (cell, dose, target names U-A, U-B, E-IMP, E-RES, gate G1-G4) are defined in 13.

## 0. What is being tested, and what is not
Tested: whether a small, on-device, hierarchical model can forecast (a) AI usage and (b) teacher-reported AI effect, with honest uncertainty, better than simple baselines, on synthetic longitudinal worlds whose non-linear truth we know, and whether it stays quiet on a world with no trend and no effect.
Not tested: anything about real classrooms. The generator is ours, and so are the model families, so recovery of planted structure is partly circular (as in docs/10c section 6). The one thing this design adds to guard against circularity: the truth families deliberately include shapes the candidate models do NOT contain (a double-bump usage curve, a dose-response with a threshold cliff), and the baselines are Bayesian predictive (fair), not straw men.

## 1. Seeds and data
- Confirmatory structured worlds: **6101, 6102, 6103, 6104, 6105**. Null world: **6199** (no trend, no effect). Development (debugging only, never evidence): 6001, 6002, 6003 and null 6099.
- Each world: 60 teachers x 3 classes each (class = subject x grade-band cell, drawn without replacement from 9 subjects x {6-8, 9-12}), T = 40 school weeks (weeks 18 and 19 are a break with no sessions), 5 candidate slots per week per class.
- Generator `synth_v5.py` (planned) emits the extended CSV (22 columns, 13 section 3) plus a truth file. Same seed gives byte-identical output.

### 1.1 Latent truth (structured worlds)
Usage (per class c, week t, "student AI use" = ai_use in {students, both}):
- Curve family per class, drawn with these probabilities: logistic S-curve 0.50, S-curve plus policy shock 0.20, double-bump (rise, dip, rise; NOT in the candidate model family) 0.15, flat 0.15.
- S-curve: `p = lo + (hi - lo) * sigmoid(k * (t - m))`, lo ~ U(0.03, 0.20), hi ~ U(0.30, 0.85), m ~ U(6, 34), k = exp(N(log 0.22, 0.4)). Class offsets: subject and band effects on logit(lo), logit(hi) of sd 0.5, class jitter sd 0.3.
- Policy shock: with probability 0.35 per district a rule change at week s ~ U(10, 30), logit shift delta ~ {-2.0 (ban), +1.0 (mandate)} equal probability. The teacher records it (policy_change column) with probability 0.70; the other 30% are surprises the model cannot know about.
- Intensity given student use: ordinal {little, half, most}; P(most) rises logistically with its own midpoint; teacher-only sessions have intensity blank.
Effect (per rated student-AI session, cumulative logit with logistic errors, categories hindered < same < helped):
- `eta = u_c + f(x) + g(t) + b_teacher + noise-free`; cutpoints theta = (-0.8, +0.9).
- Dose x in {0.15, 0.5, 0.85} (little, half, most), and x = 0 for AI-free assessed sessions in the result stream.
- Dose-response family per class: saturating Hill (beta 1.2, h 2, s 0.3) 0.30; threshold then harm (beta 1.5, h 4, s 0.5, minus 1.6 x^2) 0.25; threshold cliff (effect +0.8 only at x >= 0.5 vs 0 below, NOT in the candidate family) 0.10; mild harm (linear -0.5 x) 0.10; flat 0.25.
- Learning-curve drift g(t) = rho (1 - exp(-t/12)), rho ~ U(0, 0.8).
- Teacher impression bias b_teacher ~ N(0, 0.3) (a non-causal shift that affects impressions only). Result stream: `eta_R = 0.8 f(x) + g(t)`, no teacher bias (this is the point of the result chip) but a basis shift of -0.3 when compared with an AI-free run.
- Two truth targets are saved: T_imp (what teachers would report, includes bias) and T_lat (without bias). The forecasting target is T_imp (the app forecasts teacher impressions; it never claims T_lat).
Observation layer: class logging probability 0.78 - 0.09 (testing pressure - 1), per-slot; 20% second same-day session; unsure/blank impressions 15%; intensity chip answered 85%; result chip answered 70% of quiz/project/assessment sessions; result basis answered 80% of those; teacher dropout (hazard so that 25% of teachers stop logging by week 30, geometric, uniform over weeks 8-39); occasional single missed weeks 8%.
Null world 6199: usage flat at class-specific p ~ U(0.10, 0.60); f(x) = 0 for all x, g(t) = 0, no shocks, teacher bias sd 0.15 (kept, small), same observation layer and dropout.

## 2. Candidates and baselines (fixed before running)
Usage (targets U-A: P(student AI use in a session), U-B: P(most | student use)):
- **HLC** (primary): hierarchical logistic S-curve, floor and ceiling, optional recorded-rule shock (13 section 4.1).
- **RW2**: penalised local-linear-trend on logit(p) (second-difference random walk), linear extrapolation damped by phi = 0.9 per week (13 section 4.2).
- Baselines: **Persist** (Beta(1,1) posterior from the last 3 weeks), **Trail** (Beta(1,1) from the last 6 weeks), **LinTrend** (binomial GLM, logit-linear in t on the last 12 weeks, ridge 0.1, Wald-normal predictive).
Effect (targets E-IMP, E-RES):
- **HOD** (primary): hierarchical ordinal logit with Hill-plus-harm dose-response (13 section 4.3).
- **FRD**: same but free dose-level effects with ridge prior.
- **LIN-D**: ordinal logit with linear dose (ablation for "does non-linearity matter").
- Baselines: **Persist** (Dirichlet(1) from the last 4 weeks of ratings), **Trail** (Dirichlet(1), last 8 weeks), **LinTrend** (OLS of the +1/0/-1 coding on week over the last 12 weeks, mapped to category probabilities with floor 0.02).
All candidates and baselines output a predictive distribution over the future counts (usage) or over the future rating categories (effect). Nothing outputs a point forecast only.
Uncertainty method (candidates): weighted-likelihood (Bayesian) bootstrap, B = 200 refits from the MAP, with the prior kept. Ablations reported descriptively: Laplace (Hessian at MAP) and a blockwise adaptive Metropolis reference (6000 iterations, 1000 burn-in) on a random 40 teachers per world.

## 3. Design of the backtest
- Rolling origin o (forecasts use weeks <= o only). Horizons h in {4, 8}: the target is the block of weeks (o+h-3 .. o+h) (4-week block, pooled counts). Origins: {16, 20} = SELECTION window; {24, 28} (and 32 for h = 4) = CONFIRMATION window. The windows are disjoint in time, so model choice never sees confirmation weeks.
- Unit: teacher x cell x target. A unit is evaluable at an origin if it has >= 8 logged weeks by o and the target block has n >= 1 (usage) or >= 1 rating (effect). Rows lost to dropout are counted and reported (survivor bias).
- Two analyses on the same forecasts: **ungated** (model skill, all evaluable units) and **gated** (only units where the app's gate G1-G4 would show a forecast at that origin; this is what a teacher would see).
- Cell sizes expected: about 3 sessions per class-week, so the 4-week block has about 12 sessions (usage) and fewer than 12 ratings; honest wide intervals are expected and are not a failure.

## 4. Metrics
Primary (decide the verdict):
- **M1 log score** (exact discrete): usage `log mean_b Binom(y | n, p_b)` over the B ensemble draws; effect `log mean_b P_b(category)` summed over ratings in the block, divided by the number of ratings. Reported as mean difference d = model - best baseline (nats per observation unit), higher better.
- **M2 interval coverage on the latent target (synthetic only)**: central 80% and 95% credible intervals for the true rate p (usage) or true P(helped) (effect, T_imp) in the target block. Computed on the ungated set.
- **M3 reliability**: effect target: for P(helped) of each rating in the block, 5 equal-count bins; ECE = count-weighted mean |predicted - observed|; calibration slope from logistic recalibration of the observed "helped" indicator on logit(predicted). Usage target: same on the per-session "student AI use" indicator.
Secondary (reported, uncorrected, no verdict unless stated):
- M4 CRPS of the ensemble for the latent rate (usage) and for the net score P(helped) - P(hindered) (effect).
- M5 MAE: |posterior median - truth| for latent p, and |ensemble-median share - observed share| (usage); MAE of net score (effect), against baselines' means.
- M6 dose-response shape recovery (effect, ungated, structured worlds, teachers with all three dose levels >= 8 ratings): Spearman between estimated f(x) (posterior median at the three doses) and truth f(x); proportion of correct 3-way shape labels (rising, plateau, rise-then-fall, flat) against the truth family.
- M7 interval width, share of units gated, share of units "very uncertain" (80% width > 0.5).
- M8 compute: wall time per full fit + bootstrap (JS in headless Chromium with 4x CPU throttle; Python reference).
Uncertainty of metrics: confirmation-window metrics are computed per world; the mean over 5 worlds with a t-interval (df 4, descriptive, as in docs/10c) AND a teacher-cluster bootstrap (teachers pooled over the 5 worlds as clusters, 2000 resamples, seed 6200, 95% percentile interval). The cluster bootstrap carries the pass test; the t-interval is shown for continuity.

## 5. Calibration step (the only tuning allowed, selection window only)
1. Choose the interval inflation c from {1.0, 1.25, 1.5, 2.0}: the smallest c whose selection-window 80% latent coverage (ungated, pooled over the 5 worlds, h = 4 and 8) is >= 0.78. The same c is then fixed for confirmation and for the app. Inflation scales ensemble deviations from the ensemble median on the logit scale.
2. Choose the primary model per target as the candidate with the higher mean selection-window M1 (pooled over worlds and horizons). If the two candidates are within 0.005 nats, keep the designated primary (HLC, HOD). LIN-D and FRD enter the "does non-linearity help" comparison; they are chosen for the app only if they beat HOD by > 0.005 nats on selection.
3. The gate parameters (13 section 6) are fixed in advance and NOT tuned; only their operating characteristics are reported.
No other parameter, prior scale, constant, seed or rule may be changed after the first confirmation run. Sensitivity runs (priors tau x0.5, x2; B = 100; drop LIN-D) are descriptive only.

## 6. Pass criteria per target (confirmation window, gated and ungated as stated)
Let d_h be M1 vs the best baseline per horizon, pooled over worlds, from the cluster bootstrap.
- **P1 skill (ungated)**: d >= +0.02 nats with the cluster-bootstrap lower bound > 0, at BOTH h = 4 and h = 8, and d > 0 in at least 4 of 5 worlds.
- **P2 skill as shown (gated)**: d >= +0.02 with lower bound > 0 at h = 4 (h = 8 reported, not required); and the gated d is not smaller than ungated d minus 0.01 (the gate must not choose losers).
- **P3 coverage**: 80% interval coverage in [0.70, 0.88]; 95% in [0.90, 0.985]; ungated, h = 4 and h = 8 each, confirmation window.
- **P4 reliability**: ECE <= 0.05 and calibration slope in [0.8, 1.2] (usage and E-IMP; E-RES reported descriptively because of its smaller n).
- **P5 curve-family recovery (effect, descriptive plus one criterion)**: shape-label accuracy for HOD exceeds that of LIN-D by >= 0.10 on the families "threshold then harm" and "saturating" (the non-linear ones). The cliff and double-bump families are reported as expected failures, not counted.
- **P6 compute**: full fit plus B = 200 bootstrap for 8 cells x 52 weeks completes in <= 3 s median, <= 6 s p95 in Chromium with 4x CPU throttle (stand-in for a mid-range phone). If the budget is missed, B falls back to 100 and the run is reported as such.
Null world 6199 (all must hold):
- **N1 no false trend claims**: among gated forecasts shown, the share carrying a "rising" or "falling" trend claim (P(slope sign) >= 0.90 over the horizon, 13 section 6.3) <= 0.05 for usage, and <= 0.05 for effect.
- **N2 no false dose-response claims**: share of teachers (with all dose levels >= 8) for whom the app would say "more AI helps" or "more AI hurts" (P >= 0.90) <= 0.05.
- **N3 no false effect level label**: share of gated cells labelled "looks helpful" or "looks in the way" (13 section 6.4) <= 0.10 (higher than N1 because teacher bias, sd 0.15, can legitimately move impressions).
- **N4 no harm**: null-world M1 of the candidate vs Trail >= -0.01 nats (the model must not lose to the trailing mean when nothing is happening).
- **N5 gate behaviour**: reported (share of forecasts shown in null); must be <= 0.30 (the fan may show a flat forecast, which is a true statement; claims are what N1-N3 limit).

## 7. Verdict rules (per target: U-A, U-B, E-IMP, E-RES)
- **ADOPT** (forecast fans shown as normal, with the standing honesty strip): P1, P2, P3, P4, N1-N4 all pass for that target.
- **KEEP-EXPERIMENTAL** (fan shown only with a permanent "experimental" ribbon and a stricter gate G2 margin x2): P1 and N1-N4 pass but P2, P3 or P4 fails.
- **DROP-FORECAST** (the app ships descriptive charts only for that target; the forecast screen shows that target as "not available"): P1 fails, or any of N1-N4 fails.
- The app's default constants are set by these verdicts after the run; the app must not enable a forecast for a target whose verdict is DROP-FORECAST.
- "Model choice" is reported separately from the verdict: the selected candidate on the selection window, and its confirmation results next to the other candidates.
Expectations written down before running (so surprises are visible): U-A and U-B probably reach P1 under S-curve worlds but struggle on double-bump and unrecorded shocks; E-IMP at the teacher level will mostly be gated out in the first 28 weeks because of few ratings per class (expected gated share at origin 28: 20-40%); E-RES will likely be DROP-FORECAST or KEEP-EXPERIMENTAL because of small n; HOD vs LIN-D shows a gain only where truth is non-linear.

## 8. Reporting
`docs/16_V5_RESULTS.md` must contain: SYNTHETIC banner; the as-run verdict table per target; every criterion with value, CI and pass/fail; selection-window results used for choice; calibration c; compute numbers; gate operating characteristics; null results; reliability and coverage plots; unexpected findings; deviations (none allowed except bug fixes disclosed with before and after numbers, as in docs/10c, where a bug fix means rerunning the single registered evaluation, not tuning). Figures: coverage by horizon, reliability curves, fan examples (a good, a typical, a failed one chosen BEFORE looking by the rule "teachers with seed-index 0, 1, 2 in world 6101"), null behaviour.

## 9. Confounds and caveats registered in advance
1. The generator and the candidate families come from one author; HLC is a near-correct model for 70% of usage classes by construction. The cliff and double-bump families, unrecorded shocks, and teacher dropout are the stress tests, not proofs.
2. Teacher impressions are biased by construction; a forecast of impressions is not a forecast of learning. The result chip is a (weak) second measurement, also self-reported.
3. Association, not causation: adoption may follow where AI works, or teachers may change tasks. The generator has no such confounding of dose (dose is independent of class effect), which flatters the dose-response estimate. A confounded variant (dose correlated with u_c at 0.5) is run as a descriptive stress test only.
4. Forecast accuracy on synthetic worlds says nothing about real forecast accuracy. Real forecasts need real longitudinal data from many teachers over at least a school year; Stage B/C of docs/12 apply.

## 10. Amendments
(none)

### Amendments (appended; the frozen text above, lines 1-105, is unedited)
Made on 2026-12-01, BEFORE any registered-seed result was seen. Sha256 of the frozen text (lines 1-104) is `f5ec0fe1b9134b93cecf6be3b566154b3d35026a9007408740ad47046941210f`; sha256 of the whole file before this append is `72d55a9f4a7594b7d493e1e5aa7b53ed42b6f6e96380f386e056baf37f8fe57f` (the value recorded in docs/14c). Evidence that no registered seed (6101-6105, 6199) was generated, loaded, analysed or scored: docs/15c section 10, re-checked by the fixer on 2026-12-01 before this amendment (no `data_v5/eval`, no `seed_610x` or `null_seed_6199` directory anywhere on the machine, no `results_v5*`, `data_v5/` holds only `dev/` with 6001-6003 and 6099, the only `selection.json` holds only dev worlds, `git status` shows no evaluation output, the CLI refuses the registered seeds without `--final`). Reasons below come from fresh diagnostic seeds 6701-6703, 6711-6730 and 6798 (docs/15c), not from registered or development data. The decisions A1-A3 were taken by the lead on the user's behalf as defaults, because the pre-registration is still unrun; the user may reverse them before the registered run (docs/15d section 1 lists how).

**A1 (null world, section 1.1).** In the null world the class level `u_c` is 0 for every class (the random draw is still consumed, so every other random number is unchanged). Structured worlds keep `u_c ~ N(0, 0.5^2)`. Teacher bias sd 0.15, usage, observation layer and dropout in the null world are unchanged. Reason: section 1.1 listed f = 0, g = 0 and a small teacher bias as the only sources of level in a world "with no effect"; a class baseline of sd 0.5 makes 64% of null classes truly "helpful" or "in the way" by the N3 definition (3,600 null classes, docs/15c section 1: 0.641 with the baseline, 0.130 without), so N3 could not be met by any model. N1-N5 thresholds are unchanged. The optional descriptive seed 6198 proposed in docs/15c is NOT created (owner decision).

**A2 (calibration step, section 5.1).** The inflation c is chosen per target T in {U-A, U-B, E-IMP, E-RES} by the unchanged rule and grid: the smallest c in {1.0, 1.25, 1.5, 2.0} whose selection-window 80% latent coverage, pooled over the 5 worlds and over h = 4 and 8 on T's candidate models, is >= 0.78 (2.0 if none). Each target's c is then fixed for confirmation, for the G2 gate inner scoring of that target and for the app. Section 5.2 (model choice) then uses the target's own c. P3 bands, grid and the 0.78 level are unchanged. Evidence (docs/15c section 2, 126 teacher-origins, 5,627 scored units per c): the one pooled rule picks c = 2.0 and then E-IMP covers 0.915/0.908 and E-RES 0.928/0.917 at 80% (outside [0.70, 0.88]); the same rule applied per target gives U-A 2.0, U-B 2.0, E-IMP 1.5, E-RES 1.5 with all eight target x horizon cells inside both P3 bands on the selection window.

**A3 (clarifications, no statistic changes).** (a) P6's fallback "B falls back to 100" applies to the app's bootstrap; the registered evaluation keeps B = 200, and the B = 100 run (the first 100 of the same draws, docs/15c section 6) is reported as the sensitivity run already listed in section 5. The app shows B = 100 first and refines to 200. (b) The G1 stale rule (docs/14c item 12) restarts a cell's history after a silent gap of >= 4 consecutive weeks of the teacher; this is a bug fix with 0 differences on 2,700 development cell-origins and none expected on the registered worlds; before and after numbers are reported if any gate differs. The app additionally withholds forecasts when the last log is more than 21 days old (app only; the evaluation never uses today).

**Awareness (D16, not an amendment).** In the null world HLC probably loses to Trail on U-A (N4) at the c that coverage needs (docs/15c section 3: -0.039 to -0.070 nats). U-A will therefore probably be DROP-FORECAST via N4. This is reported as the finding; nothing is engineered around it.

Unchanged: seeds, worlds, teachers, T, origins, horizons, all models, priors, TAU, B = 200, stopping rule, bootstrap seed rule, G1-G4 constants and G2 definition, claim thresholds, M1-M8, P1-P6 thresholds, N1-N5 thresholds, verdict rules, "no other parameter may be changed after the first confirmation run".
