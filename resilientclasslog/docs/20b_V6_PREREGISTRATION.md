# 20b V6 PRE-REGISTRATION (written BEFORE any v6 code, then frozen)

SYNTHETIC DATA. Research prototype, not validated. No real student data. No claim about real-world AI effects on learning. Teacher impressions are not test scores. Association, not causation.

Status: frozen on writing. The coder records `sha256(docs/20b_V6_PREREGISTRATION.md)` in `docs/22_V6_BUILD_NOTES.md` before writing any `src/` code. Changes are allowed ONLY as dated amendments appended in section 15; nothing above section 15 is edited. The only amendment whose content is pre-announced is Amendment M (section 15.1: numbers fixed from development seeds). Habit carried from docs/10, 11, 14b: thresholds, seeds and rules are never loosened after seeing results; failures are reported as prominently as passes.

Companions: `docs/20a_V6_REQUIREMENTS.md` (user requirements and lead decisions), `docs/20_V6_PLAN.md` (work plan, user-facing definition, agents). Predecessors: `docs/14b_V5_PREREGISTRATION.md`, `docs/16_V5_RESULTS.md`.

## 0. Why v6 exists, and what v5 taught (the design follows from these)
v5 registered four forecast targets and all four came out DROP-FORECAST (docs/16). Lessons that change the design:
1. **Gain over baselines was small or nil** for an S-curve usage model (U-A +0.008 nats at h=4) and the usage model lost to a trailing mean in the null world (N4 -0.032). v6 does not carry the S-curve forward; the product is a calibrated recent-share predictive, with richer models only as challengers.
2. **Data per forecasting unit was too thin**: the unit was teacher x subject-band cell (about 12 sessions per 4 weeks, G1 cleared in 17% of E-IMP units, 0% of E-RES). v6 forecasts at the **teacher's pooled level** (all classes) first; per-cell forecasts are a secondary, optional target.
3. **The one target with real skill (E-IMP, +0.04) died on null-world claim guards** (false dose-response 0.078 vs 0.05 on 9 of 115 teachers; false level label 0.138 vs 0.10 on 9 of 65 cells). Causes: claim thresholds were fixed posterior probabilities, not calibrated; and the null world was too small to test a 5% limit. v6 (a) separates the forecast band from the claims (a failed claim type disables that claim, not the forecast), (b) calibrates every claim by permutation, (c) uses a null world big enough that a 5% limit is testable (section 7).
4. **The per-unit own-history gate G2 chose losers** (gated d -0.029 for U-A, P2 failed everywhere). v6 has NO own-history gate; the only gate is a static minimum-data rule (section 5) plus freshness plus the registered verdict.
5. **Coverage was judged on the latent rate and calibrated on selection data that did not transfer** (U-B .731 at selection, .906 at confirmation). v6 judges coverage on the OBSERVED outcome (what the teacher will see in the log), by exact discrete randomised PIT, with tighter bands and a per-world check.
6. **Results were not broken down by curve family.** v6 reports skill by usage family and dose family (descriptive, section 9).
7. **The E-RES (result chip) stream is too sparse to forecast** (1 of 1579 units shown). It is NOT a v6 forecast target; it stays a descriptive chart.
8. **HOD (Hill dose-response) did not beat LIN-D in log score and recovered shape poorly** (label accuracy .30). v6 drops shape words ("levels off", "best in the middle"); dose claims are the sign of a linear dose slope only.

## 1. What is tested, and what is not
Tested: whether a closed-form or small-model predictive of what a teacher will LOG over the next 4 and 8 weeks (share of sessions with student AI use; share of rated student-AI sessions rated helped / same / got in the way; share "most of the lesson" among student-AI sessions) (a) has an honest predictive band, (b) does or does not beat equally well calibrated naive baselines, (c) stays quiet in a world with no trend and no effect, and (d) from how much logged data on, it can be trusted (the minimum-data rule).
Not tested: anything about real classrooms, learning, or causes. Generator, candidates and baselines come from one author; truth is partly shaped like the candidates (docs/14b section 9 applies unchanged). The forecast target is what teachers report, never student learning.

## 2. Seeds and data (no registered seed has been generated or looked at)
- Development (dev; used for calibration, selection, learning curves, minimum-data rule; never evidence of performance): structured **7001, 7002, 7003** with 60 teachers each; null **7099** with 150 teachers.
- Registered (analysed once, after everything is frozen): structured **7101, 7102, 7103, 7104, 7105** with **100 teachers each (500 teachers)**; null **7199** with **450 teachers**. These teacher counts are arguments of the existing `generate_world(seed, null, n_teachers)`, not generator changes. They are larger than v5's 60 so that margins and 5% limits are testable (sections 6-7).
- Generator: `synth_v5.generate_world` with its amendments (A1 null class baseline u_c = 0, teacher bias sd 0.15 in null; 14b section 1.1 and 14c section 3 interpretations) **byte-for-byte unchanged** (sha256 of `synth_v5.py` recorded; the coder adds only a thin v6 wrapper and `--n-teachers`). Each world: teachers x 3 classes, T = 40 weeks, weeks 18-19 no sessions, observation layer and dropout as v5. Same seed gives identical output.
- `src/rcl/forecast_v5.py`, `evaluate_v5.py`, `synth_v5.py` are FROZEN: v6 may import them (for the M3 ordinal bootstrap and the generator) but never edit them (hash checked before and after the registered run).
- The CLI refuses seeds 7101-7105 and 7199 without `--final`. No agent may generate, load, plot or score these seeds before the registered run. The planner has not.
- "School" for pooling (M2b): simulated school = teachers `i // 15` (about 5 districts of 3 teachers). In the real app a school prior would be an externally supplied aggregate, see section 8.

## 3. Targets (all about what the teacher will log, pooled over classes unless stated)
Notation: at origin o (forecasts use weeks <= o only), the target block for horizon h in {4, 8} is weeks o+h-3 ... o+h (4 weeks, pooled counts). Week t = whole weeks since the teacher's first log. Counts are taken from `weekly_table`.
- **V-USE** "AI in lessons": y = sessions with student AI use (ai_use in {students, both}), n = logged sessions, teacher pooled over all classes. Quantity: share y/n of the block.
- **V-IMP** "how it seemed" (the headline "effect" target): among student-AI sessions with an impression (helped / same / got in the way; unsure and blank excluded), counts (r_hind, r_same, r_help); quantities: share helped, share same, share in the way, and net = helped minus in the way.
- **V-HEAVY** "most of the lesson": among student-AI sessions with an intensity answer, share answered "most".
- **V-USE-C, V-IMP-C** (secondary, optional): the same as V-USE and V-IMP for one cell (subject x grade band), shown per cell. If not implemented by the coder these are DROP by default (never shown).
- NOT a target: result-vs-usual (E-RES), policy shock covariates (the recorded `policy_change` is not used in v6 forecasts; unrecorded shocks are a failure mode, section 11).
Unit of analysis (pooled targets): teacher x origin x horizon x target. Evaluable when the target block has n >= 1 (usage), >= 1 rating (V-IMP), >= 1 intensity answer (V-HEAVY). Units lost to dropout or an empty block are counted and reported by origin (survivor bias).

## 4. Candidates, baselines, and calibration (fixed before running)
All forecasts are full predictive distributions of the OBSERVED block counts conditional on the block's actual size (n_B sessions, or R_B ratings): Beta-binomial (usage, heavy) and Dirichlet-multinomial (impressions) for closed-form models; an exact ensemble mixture for M3. For the app the same distribution is evaluated at the expected block size (median weekly size over the last 6 weeks x 4); the displayed band is the central 80% of the predicted observed SHARE (not of the latent rate).

Common ingredients (closed form, identical in Python and JS):
- Decay weights for a week at lag k = o - t: w_k = 0.5^(k / H), H the half-life in weeks (H = inf means weight 1 for all history).
- Decayed counts: a = sum w y_t, b = sum w (n_t - y_t) (usage and heavy); a_j = sum w c_{t,j} for the three impression categories j.
- Reference share from all history: pi_all = (Y + 1) / (N + 2) (binary) or (C_j + 1) / (R + 3) (three categories), summing all weeks <= o with weight 1.
- Posterior parameters before capping: alpha = kappa * pi_all + a, beta = kappa * (1 - pi_all) + b (binary); alpha_j = kappa * pi_all_j + a_j (three categories). kappa is the prior strength in pseudo-sessions.
- **Concentration cap phi_h**: the total concentration alpha + beta (or sum of alpha_j) is replaced by min(alpha + beta, phi_h), keeping the mean. phi_h is separate for h = 4 and h = 8. It is the "calibration" knob: it represents real week-to-week drift and within-class clustering that raw counts hide. Without it a trailing average is overconfident.

Candidates:
- **M1 recent-share predictive (the product candidate)**: the ingredients above at the teacher's pooled level. Grid: H in {3, 6, 12, inf}; kappa in {2, 6, 20}; phi_h in {8, 16, 32, 64, 128, inf} (separate for h = 4, 8).
- **M2a pooled-level (all of the teacher's classes)**: bottom-up pooling. For each cell c compute the decayed share with the same H, shrink it to the teacher's pooled decayed share pi_T: pi_c = (a_c + kappa_p * pi_T) / (n_c_eff + kappa_p); the pooled forecast mean is sum_c omega_c pi_c, omega_c = the cell's share of sessions (or of ratings, or of intensity answers) over the last 8 weeks; concentration = min(sum of cell effective sizes, phi_h). Grid: M1's H and kappa, plus kappa_p in {3, 10, 30}, phi_h as above. Meaning: a cell that logs more recently or more often counts for what it is, and thin cells borrow from the teacher.
- **M2b school-prior variant (simulated school pooling)**: M1 (or M2a if it wins its comparison) with reference share pi_ref = (Y + kappa_s * pi_school) / (N + kappa_s), where pi_school = pooled all-history share of the OTHER teachers of the same simulated school at weeks <= o (leave-one-out), instead of pi_all; kappa_s in {0, 5, 15, 40} (0 = no school information = M1). Purpose: the cold start and the minimum-data rule. Allowed in the app only with an externally supplied aggregate prior (section 8); research-only otherwise.
- **M3 repaired effect model (V-IMP only; also supplies the effect claims)**: the v5 ordinal-logit family (`forecast_v5.Ordinal`, LIN-D variant: no Hill shape, because v5 showed no log-score gain from the shape and poor label recovery) with stronger shrinkage and no new tuning: cell level u_c ~ N(mu_u, 0.6^2) (v5: 0.8); drift s_c ~ N(mu_s, 0.2^2), mu_s ~ N(0, 0.15^2) (v5: 0.4, 0.3), forecast drift contribution capped at +-0.75 logits (v5: 1.5); dose slope beta ~ N(0, 0.75^2) (v5: 1.5); other priors as v5. Predictive: weighted-likelihood bootstrap B = 200 as v5 (mulberry32, FNV-1a seed rule), cell forecasts mixed to the teacher level with weights = each cell's share of rated sessions over the last 12 weeks, dose mix as v5 `dose_mix`. Interval inflation c in {1, 1.25, 1.5, 2.0} chosen by maximum mean log score on the dev selection window. All constants above are fixed here and are NOT tuned.
- NOT carried forward: HLC, RW2, HOD, FRD (reported nowhere in v6 verdicts; the v5 numbers stay in docs/16). Anyone may re-run them descriptively on the registered seeds only AFTER the verdicts are written.

Baselines (all calibrated with the same phi_h grid so the comparison is about the forecast mean, not about dispersion):
- **Persist3**: counts of the last 3 weeks only, Beta(1,1) or Dirichlet(1) prior. **Trail6**: last 6 weeks. **AllMean**: all history. **LinTrend12**: logit-linear GLM in week over the last 12 weeks, ridge 0.1 (impressions: weighted OLS of +1/0/-1 mapped to categories with floor 0.02), Wald-normal predictive, as v5 baselines (14c item 11).
- Each baseline gets its own phi_h (grid as above) chosen on the dev selection window by maximum mean log score. "Best baseline" in verdicts = the baseline with the highest mean log score on the SAME evaluated units (a conservative choice for the candidate).

Calibration step (dev seeds only; the only tuning allowed; ties go to the first listed value, i.e. the simpler setting):
1. For each model and target, choose (H, kappa, [kappa_p or kappa_s]) jointly and phi_4, phi_8 separately, by maximum mean exact log score on the dev selection window (section 5.1). M3 chooses c the same way.
2. Selection of the product model per target: candidates in the simplicity order M1, M2a, M2b, (M3 for V-IMP). The winner is the candidate with the highest mean selection log score; a more complex candidate replaces a simpler one only if it is better by more than 0.005 nats AND its dev cluster-bootstrap lower bound of the difference is > 0. (Baselines are not selectable; if the best baseline beats the winner on dev selection, that is recorded as an expected DROP risk, not a reason to change anything.)
3. The same selection is made for the cell-level targets among M1-C and M2a-C.
Outputs are frozen in `results_v6/dev/selection.json` (sha256 in Amendment M) before any registered seed is generated.

## 5. Minimum-data rule (derived from dev seeds only)
What the app shows when data are thin must come from evidence, not guesses. The rule is a conjunction of four plain quantities, evaluated per target and per horizon, at the teacher's pooled level:
- **W** logged weeks (weeks with at least one logged session, since the first log);
- **S8** sessions logged in the last 8 weeks;
- **R12** ratings (V-IMP) or intensity answers (V-HEAVY) in the last 12 weeks (not used for V-USE);
- **F** freshness: at least one session in the current or the previous calendar week of the teacher's activity window (a week with no sessions in any class, followed by later sessions, is a school break and does not count; v5 stale rule with 2 weeks instead of 3). Fixed a priori, F = 2 weeks.
Dose-claim data (separate from the forecast rule, fixed a priori, not tuned): at least 12 dose-answered ratings at "little" and at least 12 at "most" in the teacher's history, in addition to the forecast rule.
Cell-level targets use the same four quantities for the cell, derived by the same procedure.

### 5.1 Selection window and learning-curve study (procedure; run by the coder on dev seeds only)
Dev worlds 7001-7003 (180 teachers), dev null 7099. Origins:
- Selection window: o in {16, 20, 24, 28}, h in {4, 8} (h = 8 needs o + 8 <= 40), evaluated on units meeting a provisional floor W >= 8, S8 >= 15, R12 >= 10, F = 2 (the floor only prevents degenerate units from driving model selection).
- Learning-curve origins: o in {8, 10, 12, ..., 32}, both horizons, all three pooled targets, with the selected model of section 4 and the calibrated baselines.
Study steps:
1. **Natural curves**: for each natural dev unit compute W, S8, R12, F, the exact log-score difference d_u = LS(model) - LS(best calibrated baseline), the randomised PIT, and the reliability inputs. Report d, coverage and ECE in bins of W (8-9, 10-11, 12-13, 14-17, 18-23, 24+), of S8 and of R12, with teacher-cluster bootstrap CIs.
2. **Controlled thinning (diagnostic only)**: for each dev teacher and origin, make variants of the training history by (i) keeping only the last W' in {6, 8, 10, 12, 16, 24, all} weeks and (ii) deleting each session independently with probability 1 - q, q in {1, 0.6, 0.4, 0.25} (seed = hash of world, teacher, origin, variant), while the target block stays untouched. This separates "more data" from "later in the year" and draws smooth curves of d, coverage and width against W, S8, R12. These artificial units are NOT used to choose the rule; they check monotonicity (does skill and calibration improve with data) and where the knee is.
3. **Rule search on natural units**: grid W in {8, 10, 12, 14, 16, 20, 24}; S8 in {10, 15, 20, 30, 40, 60}; R12 in {10, 15, 20, 30, 40} (V-IMP, V-HEAVY only); F = 2. For each horizon and target, a grid point is **feasible** if, over the natural dev units (pooled over the three worlds and all learning-curve origins) that meet it: (a) at least 150 units from at least 60 different teachers; (b) observed-outcome 80% coverage in [0.74, 0.86] and 95% coverage in [0.92, 0.98]; (c) mean d >= 0 and the cluster-bootstrap lower bound of d >= -0.01. Among feasible points choose the one with the smallest cost = W/12 + S8/30 + R12/30 (R12 term omitted for V-USE); ties go to the larger W.
4. **One-step safety**: each of the three chosen thresholds is moved up by one grid step (capped at the grid maximum). This offsets the winner's curse of picking the loosest feasible point on 180 teachers. The result is the frozen rule. If no grid point is feasible for a target and horizon, the rule is "never": that target and horizon is DROP by design and is still evaluated descriptively on the registered seeds.
5. **Rule checks** (reported, not used to choose): coverage and d of dev units BELOW the rule (expected worse); the share of dev teachers who unlock by week 12, 16, 20, 24, 32 (reachability); the dev null world: share unlocked and d, coverage.
6. **Power note**: from dev, the standard error of d on the shown units, and the d that the registered run could detect with 500 teachers (SE x 1.96 + 0.00 for LB > 0; ADOPT also needs d >= 0.02). Reported; it never changes a threshold.
Frozen outputs: `results_v6/dev/mindata_rule.json` and `docs/20c_V6_MINDATA_RULE.md` (tables and figures), hashed in Amendment M.

### 5.2 Expectations for the rule (written before the study, so surprises are visible)
Rough guesses, NOT fixed values: V-USE h=4: W about 12, S8 about 40; V-IMP h=4: W about 14-16, S8 about 40, R12 about 25-30; V-HEAVY needs similar answers; h=8 rules 2-4 weeks later than h=4. About half of dev teachers unlock V-USE by week 16 and 60-70% of those still logging by week 24. If the rule for V-IMP lands above W = 24 or R12 = 40, the effect forecast is practically unreachable for a single teacher in a school term, and that is the finding.

## 6. Evaluation design (registered run)
- Worlds: 7101-7105 (100 teachers each), null 7199 (450 teachers). Origins o in {16, 20, 24, 28, 32}; horizons 4 and 8 (rolling-origin backtests; the 4-week target blocks at h = 4 tile weeks 17-36). Forecast at origin o uses weeks <= o only.
- Analysed set: the **shown set** U* = units meeting the frozen minimum-data rule of their (target, horizon). All verdicts use U*. Also reported (descriptive): all evaluable units; units below the rule.
- Models scored per unit: the chosen model of each target, the other candidates, the four calibrated baselines. Hyperparameters, c, rules: frozen from dev; nothing is re-tuned on registered data.
- One registered run (`analyze --v6 --final`); a bug fix means re-running the whole registered evaluation once with disclosed before/after numbers (as docs/10c, 14b section 8), never tuning.

### 6.1 Metrics
Primary (decide the verdicts):
- **M1 exact discrete log score**. Usage and heavy: `log BetaBin(y | n_B, alpha', beta')` for closed-form models, `log mean_b Binom(y | n_B, p_b)` for ensembles, per block unit. Impressions: log of the Dirichlet-multinomial probability of the observed sequence of ratings (no multinomial coefficient) or `log mean_b prod_j P_bj^c_j` for ensembles, divided by R_B (per rating). Skill d = score(model) - score(best calibrated baseline) on the same units, in nats per unit (units weigh equally), higher is better.
- **M2 observed-outcome coverage**: randomised probability-integral transform for discrete outcomes: u = F(y - 1) + V * p(y), V ~ Uniform(0,1) from a seeded generator; the central 80% interval covers if 0.10 <= u <= 0.90, the 95% interval if 0.025 <= u <= 0.975. For V-IMP, coverage is computed on the marginal count of "helped" and on the marginal count of "in the way" (both must satisfy the bands). Latent-truth coverage (synthetic only) is a secondary descriptive.
- **M3 reliability**: five equal-count bins on the predicted mean share (V-USE: block share of student-AI sessions; V-IMP: P(helped); V-HEAVY: P(most)); ECE = size-weighted mean of |predicted - observed share|; calibration slope = weighted logistic recalibration of observed counts on logit(predicted).
Secondary (reported with cluster CIs; no verdict role): **M4 CRPS** of the predictive distribution of the block SHARE (exact discrete: sum over k of (F(k) - 1[k >= y])^2 times the step 1/n_B); **M5 MAE** |predictive mean share - observed share| and |predictive mean - true latent| (synthetic); **M6** width of the 80% band; **M7** dose-claim and level-claim power and precision; **M8** compute (Python reference seconds per teacher-origin; JS time under 4x CPU throttle, as v5 P6, for the app's chosen model).
Uncertainty: **teacher-cluster bootstrap** (cluster = world x teacher, pooling all five worlds, 2000 resamples, seed 7200, 95% percentile interval) carries every pass test; per-world values and a t-interval over 5 worlds are shown for continuity.

## 7. Null world 7199 (no trend, no effect), criteria
Null world: usage flat at class-specific p, f(x) = 0, g(t) = 0, no shocks, teacher bias sd 0.15, u_c = 0 (A1), observation layer and dropout as structured worlds. **450 teachers (1,350 cells).**
Forecast criteria (at the frozen rule, h = 4 and 8, origins 16-32, all targets):
- **NF1 no harm**: mean d vs best calibrated baseline >= -0.01 and cluster-bootstrap lower bound >= -0.02.
- **NF2 null calibration**: coverage within the bands of K1 (section 8).
- **NF3** share shown in null: reported only (a flat forecast is a true statement).
Claim criteria. Three claim types (each defined in section 9). For each, the null event is a teacher-origin that would receive that claim. The independent unit is the teacher at the FINAL origin (o = 32); origins 24 and 28 are reported with the cluster bootstrap. A claim type passes the null test if, among teachers eligible (min-data rule plus the claim's own data requirement) at o = 32: point false-claim rate <= 0.05 AND the exact (Clopper-Pearson) one-sided 95% upper bound <= 0.08, AND the number of eligible teachers is >= 200. Why testable: with n = 200 eligible and a true false-claim rate of 0.02, the probability of passing is about 0.99 (0.85 at n = 300 for the stricter 'upper bound <= 0.05' that v5's limit implied); with v5's 65-115 units a true 3% rate would fail by chance about 1 time in 3, which is what happened. 450 null teachers are chosen so that about 200 or more are eligible for level and trend claims; if fewer than 200 are eligible, that claim type is **untestable and is DISABLED in the app** (the forecast verdict is unaffected).
- **NC-TREND**: false "heading up / down" claims (V-USE, V-IMP, V-HEAVY separately).
- **NC-LEVEL**: false "looks helpful / looks in the way" labels (teacher pooled level, V-IMP).
- **NC-DOSE**: false "more AI goes with better / worse impressions" claims (teachers with at least 12 dose-answered ratings at little and at most).
Also reported: how many claims fire in the null world at origins 24, 28, 32 (counts and rates with CIs).
Dev null 7099 (150 teachers) is only a sanity check of claim calibration (it cannot test a 5% limit).

## 8. Pass criteria and verdicts (per target x horizon; U* = shown set)
- **S1 skill (ADOPT)**: d >= +0.02 with the cluster lower bound > 0, and d > 0 in at least 4 of 5 worlds.
- **S2 non-inferiority (KEEP-EXPERIMENTAL)**: d >= 0 and the cluster lower bound >= -0.01, and d >= -0.01 in at least 4 of 5 worlds.
- **K1 calibration (required for ADOPT and KEEP)**: pooled 80% coverage in [0.73, 0.87]; 95% coverage in [0.91, 0.985]; and in every one of the 5 worlds the 80% coverage is in [0.68, 0.92]; for V-IMP both marginals.
- **R1 reliability (required for ADOPT)**: ECE <= 0.05 and calibration slope in [0.8, 1.2].
- **U1 size**: at least 250 units from at least 100 teachers in U*; if lower, the verdict cannot exceed KEEP-EXPERIMENTAL.
- **N**: NF1 and NF2.
Verdicts:
- **ADOPT**: S1, K1, R1, U1, NF1, NF2 all pass. Meaning: the calibrated forecast beats naive calibrated recent averages by a margin, with an honest band.
- **KEEP-EXPERIMENTAL**: K1, NF1, NF2 and S2 pass but S1, R1 or U1 does not. Meaning: an honest band, but no demonstrated advantage over a naive calibrated recent average. The product is then described as "recent weeks, carried forward", not as a model.
- **DROP-FORECAST**: otherwise (including K1, NF1 or NF2 failing, or the rule being "never").
Verdict is given separately for h = 4 and h = 8. h = 8 may be shown only if h = 4 of the same target has a verdict at least as good. No failed claim type changes a forecast verdict.
Claim types are enabled per claim and per target only if: that target and horizon 4 is ADOPT; the claim's null test (section 7) passes; and **precision** in structured worlds is adequate: among claims issued on U* at origins 24-32, the share that agree with the generator's truth is >= 0.85 (trend: sign of the truth change of the pooled latent rate between the last 6 observed weeks and the block; level: sign of the pooled latent net N_true of the block, when |N_true| > 0.05 counted as agreeing, otherwise wrong; dose: sign of the rating-weighted mean over the teacher's classes of f(0.85) - f(0.15) at the time of the claim, >= 0.80 required). A claim type that is enabled is still only text under the honesty strip.
Model choice is reported separately from the verdict: dev selection result, then registered results of the other candidates.

## 9. Claims (all permutation-calibrated; constants fixed here)
Permutations use mulberry32 seeded by FNV-1a of the data summary (so Python and JS give the same numbers); 4999 permutations; p-value = (1 + number of permuted statistics at least as extreme) / 5000.
- **Trend claim** ("heading up" / "heading down"), per target: statistic T = share in the last 6 weeks minus share in the preceding 6 weeks (pooled counts; V-IMP: net score). Null by permuting the 12 weekly (n_t, y_t) pairs (week-exchangeability). Claim if two-sided p <= 0.02 AND |T| >= 0.05 (V-IMP: 0.10) AND the forecast median at h = 4 moves in the same direction by at least 0.03. Otherwise "steady".
- **Level claim** ("looks helpful" / "looks in the way"), V-IMP: statistic N = (helped - in the way) / (R + 10) over the last 12 weeks (shrunk to 0). Null by independently swapping helped and in the way with probability 1/2 for each rating (sign-flip). Claim if one-sided p <= 0.02 AND |N| >= 0.10. Otherwise "unclear".
- **Dose claim** ("more AI goes with better / worse impressions"), V-IMP: statistic = stratified mean score difference "most" minus "little" (score: in the way 0, same 1, helped 2), strata = cell x 4-week block, over all history. Null by permuting dose labels within strata. Claim if two-sided p <= 0.01 AND |difference| >= 0.15 score points. Otherwise "no clear pattern". Shape words are not used.
M3's fitted ensemble supplies the forecast, not the claims; claims are the closed-form statistics above (cheap, testable by permutation in the null world, same in JS).

## 10. Secondary and descriptive analyses (reported, uncorrected, no verdict)
- Skill, coverage and d by usage curve family (S-curve, S-curve plus shock, double-bump, flat) and by dose family, using truth tables; by recorded vs unrecorded policy shock; by dropped vs retained teachers; by origin.
- Pooling value: M2b minus M1 on units with W <= 14 (the cold-start stratum), and M2a minus M1 overall.
- Rule validation: d and coverage on shown vs not-shown units; reachability of the rule by week (share of active teachers unlocked).
- Cell-level targets V-USE-C, V-IMP-C: own verdicts by the same rules (separate U1: >= 250 units from >= 100 teachers).
- v5 reference: how the v5 models would score on the same units, only after verdicts are written (optional).
- A confounded-dose stress variant is NOT run (it would need a generator change); the generator's independence of dose from class effects flatters dose claims, stated as a caveat.

## 11. Confounds and caveats registered in advance
1. Generator, candidates and baselines come from one author. The S-curve, double-bump, shock, dropout and cliff families are stress tests, not proofs. A good result here says nothing about real classrooms.
2. Teacher impressions are biased by construction and stable class/teacher effects make them easier to forecast than they would be in life (partly circular). A forecast of impressions is not a forecast of learning.
3. Association, not causation; dose independent of class effect in the generator.
4. Unrecorded policy shocks are invisible; the band is only as honest as the dev-calibrated phi_h allows. Coverage under shocks is reported by family.
5. Survivor bias: only teachers still logging get a forecast.
6. 500 structured teachers in 5 worlds; the world is the unit of replication for consistency checks, the teacher for bootstrap.
7. Minimum-data numbers come from synthetic teachers who log more regularly than real ones are likely to; for real use they are a lower bound and must be re-derived in a pilot.
8. Calibration transfer from three dev worlds to five registered worlds is an assumption that K1 tests; if it fails the verdict is DROP.

## 12. Expectations written in advance (so surprises are visible)
Rough probabilities, my own judgement before any code, not derived from data:
- V-USE (pooled): d vs calibrated baselines about 0.00 to +0.02; P(at least KEEP-EXPERIMENTAL) 0.70 at h = 4 and 0.55 at h = 8; P(ADOPT at h = 4) 0.15.
- V-IMP (pooled): d about +0.01 to +0.03 (learned teacher level helps, partly circular); P(at least KEEP) 0.65 at h = 4, 0.50 at h = 8; P(ADOPT at h = 4) 0.30.
- V-HEAVY: P(at least KEEP) 0.45; ADOPT 0.10.
- Cell-level targets: P(at least KEEP) 0.30; ADOPT 0.05.
- M3 beats M1 on dev for V-IMP: 0.35; M2a beats M1: 0.25; M2b beats M1 in the thin stratum: 0.55 but selected as product only 0.20.
- Claim types enabled: trend 0.35, level 0.30, dose 0.15 (v5 shape recovery was poor).
- The minimum-data rule exists (feasible) for V-USE h=4: 0.90; for V-IMP h=4: 0.75; for h=8: 0.65 and 0.50.
- **Chance that all pooled and cell targets at both horizons are DROP-FORECAST: about 0.10** (failure modes are correlated: dev calibration failing to transfer, or null no-harm failing, would drop everything). Chance that nothing is ADOPT: about 0.45. Chance that V-IMP (the "effect" forecast) is DROP at both horizons: about 0.30. If V-IMP is DROP the app says plainly that it cannot forecast the effect and shows usage forecasts, if any.

## 13. Reporting
`docs/26_V6_RESULTS.md` must contain: SYNTHETIC banner; verdict table per target x horizon with every criterion value, CI and pass/fail; dev selection, calibration constants and the minimum-data rule as frozen; learning-curve figures; null results (including claim counts with CP bounds); coverage and reliability plots; breakdowns of section 10; unexpected findings; integrity record (sha256 of `src/`, of this file, of `selection.json`, `mindata_rule.json`, the run command and wall time); deviations (none allowed except disclosed bug fixes with a full re-run). Also what the app may show per verdict (section 14).

## 14. What the app may show per verdict (binding; constants set from verdicts after the run)
Applies per target x horizon, REAL data. The minimum-data rule and freshness must also hold; otherwise the screen shows only the progress display (section 5 quantities with the unlock thresholds) and the descriptive history.
- **ADOPT**: forecast band for the next 4 weeks (and 8 weeks if its own verdict is ADOPT or KEEP) with the headline share and the 80% band, "recent weeks, carried forward" subtitle, honesty strip ("impressions, not test scores", "research prototype"); trend words, level labels and dose words ONLY for claim types enabled by section 8.
- **KEEP-EXPERIMENTAL**: band only, permanent "EXPERIMENTAL" ribbon, no trend arrow, no level or dose words, no horizon beyond its own verdict.
- **DROP-FORECAST**: no forecast of any kind on real data; the screen says it is not available and shows what has been logged (history, mix) and the unlock progress is hidden for that target (nothing to unlock).
SYNTHETIC DEMO (generated sandbox data, never touches real storage): the forecast visual may be drawn for any verdict, always with the SYNTHETIC ribbon; if the target's verdict is DROP-FORECAST the demo also carries the tag "illustration, model not validated" and uses the chosen model's code path with the frozen constants, so it never looks more trustworthy than it is. No causal wording anywhere; "impressions, not test scores" stays visible.

## 15. Amendments
(none yet; the frozen text above, sections 0-15, is unedited by any later change)

### 15.1 Amendment M (pre-announced; to be appended by the coder/reviser BEFORE `generate --v6 --final`)
Contains only: sha256 of `results_v6/dev/selection.json` and `results_v6/dev/mindata_rule.json`; the chosen model per target; (H, kappa, kappa_p or kappa_s, phi_4, phi_8) per model and target; c for M3; the minimum-data thresholds (W, S8, R12, F) per target and horizon; the sha256 of all `src/` files and of `synth_v5.py`; the date; evidence that no registered seed has been generated (no `data_v6/eval`, no `seed_710x` or `null_seed_7199` directory, CLI refusal). Nothing else may change. Any other amendment needs a dated reason, is appended below, is made before the registered seeds are generated, and may not alter thresholds or rules in sections 6-9.

### 15.2 Amendment M (dated 2026-12-02; appended by the coder BEFORE `generate --v6 --final`, as pre-announced in 15.1)

Contains only the numbers fixed from development seeds 7001-7003 / 7099 (selection window and learning-curve study of sections 4 and 5.1, run by `python -m rcl.cli analyze --v6 --dev --calibrate` and `--learning`). No threshold, rule or constant of sections 6-9 is changed. Full tables: `results_v6/dev/selection.json`, `results_v6/dev/mindata_rule.json`, `docs/20c_V6_MINDATA_RULE.md`.

Evidence that no registered seed has been generated or analysed at the time of this amendment: no directory `data_v6/eval`, no `seed_710x` or `null_seed_7199` directory under data_v6 or results_v6 (check: {"registered_dirs_found": [], "data_v6_eval_exists": false}); the CLI refuses seeds 7101-7105 and 7199 without `--final`, and `--final` refuses to run unless this amendment exists and the two JSON hashes below match.

```json
{
  "baseline_phi": {
    "V-HEAVY": {
      "AllMean": {
        "phi4": 16.0,
        "phi8": 8.0
      },
      "LinTrend12": {
        "phi4": 8.0,
        "phi8": 8.0
      },
      "Persist3": {
        "phi4": 32.0,
        "phi8": 32.0
      },
      "Trail6": {
        "phi4": 64.0,
        "phi8": 16.0
      }
    },
    "V-IMP": {
      "AllMean": {
        "phi4": 64.0,
        "phi8": 64.0
      },
      "LinTrend12": {
        "phi4": 8.0,
        "phi8": 8.0
      },
      "Persist3": {
        "phi4": 32.0,
        "phi8": 32.0
      },
      "Trail6": {
        "phi4": 32.0,
        "phi8": 32.0
      }
    },
    "V-USE": {
      "AllMean": {
        "phi4": 16.0,
        "phi8": 8.0
      },
      "LinTrend12": {
        "phi4": 16.0,
        "phi8": 8.0
      },
      "Persist3": {
        "phi4": 64.0,
        "phi8": 16.0
      },
      "Trail6": {
        "phi4": 32.0,
        "phi8": 16.0
      }
    }
  },
  "chosen_model": {
    "V-HEAVY": "M2b",
    "V-IMP": "M2b",
    "V-USE": "M2a"
  },
  "freshness_weeks": 2,
  "minimum_data_rule": {
    "V-HEAVY": {
      "4": null,
      "8": null
    },
    "V-IMP": {
      "4": {
        "R12": 15,
        "S8": 15,
        "W": 10
      },
      "8": {
        "R12": 15,
        "S8": 15,
        "W": 10
      }
    },
    "V-USE": {
      "4": null,
      "8": null
    }
  },
  "parameters": {
    "V-HEAVY": {
      "M1": {
        "H": 3.0,
        "kappa": 6.0,
        "phi4": 64.0,
        "phi8": 16.0
      },
      "M2a": {
        "H": 3.0,
        "kappa": 6.0,
        "kappa_p": 30.0,
        "phi4": 64.0,
        "phi8": 16.0
      },
      "M2b": {
        "H": 3.0,
        "base": "M1",
        "kappa": 6.0,
        "kappa_s": 40.0,
        "phi4": 64.0,
        "phi8": 16.0
      }
    },
    "V-IMP": {
      "M1": {
        "H": 12.0,
        "kappa": 20.0,
        "phi4": 64.0,
        "phi8": 64.0
      },
      "M2a": {
        "H": "inf",
        "kappa": 20.0,
        "kappa_p": 30.0,
        "phi4": 64.0,
        "phi8": 32.0
      },
      "M2b": {
        "H": 12.0,
        "base": "M1",
        "kappa": 20.0,
        "kappa_s": 40.0,
        "phi4": 64.0,
        "phi8": 64.0
      },
      "M3": {
        "c": 1.25
      }
    },
    "V-USE": {
      "M1": {
        "H": 3.0,
        "kappa": 2.0,
        "phi4": 32.0,
        "phi8": 16.0
      },
      "M2a": {
        "H": 3.0,
        "kappa": 2.0,
        "kappa_p": 3.0,
        "phi4": 32.0,
        "phi8": 16.0
      },
      "M2b": {
        "H": 3.0,
        "base": "M2a",
        "kappa": 2.0,
        "kappa_p": 3.0,
        "kappa_s": 40.0,
        "phi4": 32.0,
        "phi8": 16.0
      }
    }
  },
  "sha256_mindata_rule_json": "249db7b30fd0bc4be663679d6caf43f56d65c0d61637a516021ffd2554526681",
  "sha256_selection_json": "4865fe32535097417487d7522153156d5a1695ee2d55de2bf8319299fa6765cd",
  "sha256_src": {
    "__init__.py": "2f29bf074583409f6f2973d3633e0db50c0401f573929cf28303712b0628adf9",
    "arr.py": "f6d4b96144edbe7309c798fe54815ff284dbb4769a1a6ffa93c3ab317ac589aa",
    "arr_ext.py": "8df7ee792647e92a5b95ee7444ccefda80c2f836570e270ce61bb52f4604f0c3",
    "arr_real.py": "2959dc384917b6cf1b87da89c1259aa8c7e28f599904cd5e65a3fc66065942bf",
    "baselines.py": "f012ddb252bfd772765a6494667c7bc9052fadde654521b418b9142589ef0f9d",
    "cli.py": "aba59dfdb2b860ef25594315ced1973655980108aef0427ddac643096bc3fba4",
    "devstudy_v6.py": "f5f9b36cfda54f24c76c16f96b397750f7d0eed763b7f142e3b181fbac0116c2",
    "evaluate.py": "9c76125a6bb0c43f7010f0f89001d83fc23e810bf36e707156a975d12efbd3f1",
    "evaluate_ext.py": "728cbad7291d7c177c11b9b6fef33212579a8b1c085acc7734826448950d50b9",
    "evaluate_v4.py": "e9332fd1287ae1feb4c3496c889ce058a6d927d8ce217356361d13e080e624c0",
    "evaluate_v5.py": "d1d13713683c9ff7b27ff5dfea317a51aa6132f8db62f73fcf818417f308432d",
    "evaluate_v6.py": "04ee044fea48dfa0edbcd3adc996cbc0b87bae5d157f56612a7d43636d37dbae",
    "forecast_v5.py": "73341cf0d1a80569e82dac891ec67fae5a4cfa036228b2de11f95b0c5ddeed79",
    "forecast_v6.py": "5eebc97f7a52dc24660175a623b7388b8deb4193b8f0babb05d833c2422c17f7",
    "generate.py": "8a43c7fa1779546607c05bc77e5e2c3a6fd43bcd0732f50241fc6ad233f09a11",
    "ingest.py": "76525fadc87d8cdbe4578da3e19bd1f3ebfaea6dcdd4cf19705b37bfcc7ab907",
    "ingest_ext.py": "8eed1b7cb7fe9daf5db1e41874e9be6fb8d34099455a5fa5cf958d3c09295398",
    "pipeline.py": "7b4b91a34c1ac9580466145717dc453bcf627eaa17907d01f6f182886773f502",
    "pipeline_ext.py": "367cebb27639e788d7a4d03539522f5ea76fac36dcaa28b5ae52ea928aabe89a",
    "pipeline_real.py": "84313e001fb8d6f4026afad2dd6312f98d17ee3b5e3654aea2a17336e839c8fe",
    "pipeline_v4.py": "26372c58834f07cfa68260e23c3815b0615c98f6c7b8883fc62618e847ee14df",
    "portfolio_ext.py": "e8203ece9b0d8a5d25007c7f90d14d28975010ca3c528996ebef6c75b1db1253",
    "portfolio_real.py": "7f8f53eb514fbd2f822eff487465e1842438c87b152871616748dcafc9756054",
    "portfolio_v4.py": "621a102e6370f64ea17e801f0374a61cd67881d1a0bb2b82e58a0283a241ee53",
    "prioritize.py": "e068e656bef2febf14b654df94146ce3f787af0501ca4e799754d9bbcf554589",
    "resilience.py": "e99d5aa9a32b12962d7b4095e3dbfff1b480ef7c06b47bc61006998ecb065b67",
    "resilience_ext.py": "8b53812d1b90e9cc97185c4a75214d9ea82670555b1ee79f88e158d1f1ecff89",
    "resilience_real.py": "f06b58c754dec747399dd49306ec336fa885704fa8a6e847e1b903ec8141b223",
    "schema.py": "c45ab0255be9ab6c6f2587b93d9c3cb0091fb6d9720b70cfec827e2a664017f0",
    "synth.py": "d4cf14b6676ca80aaf5712dd5df119b6aa0a46211b43f666d1f51b2ccb96fcd4",
    "synth_ext.py": "573268294b4c2293f3fb260afca5386e3257cfd1d4651dd6307e1aa2718ba204",
    "synth_v5.py": "c14872f4544c873f2be4d4f792d838ca2e62ab60fcf36847351d2966ef259158",
    "synth_v6.py": "a2faea052c4cd4078e352558de0eb2da20d2c3a1bd9eddece046a137ca666c38",
    "viz.py": "68cc3cb5247455d121e8ebb81d3a1513abf9c48ccf33c6a54fd4be586fa3ce28"
  },
  "sha256_synth_v5": "c14872f4544c873f2be4d4f792d838ca2e62ab60fcf36847351d2966ef259158"
}
```

### 15.3 Amendment A4 (dated 2026-12-02; decided by the lead, written BEFORE the dev selection and the learning-curve study are re-run and BEFORE any registered seed is analysed)

Allowed by section 15.1: a dated amendment made before the registered seeds are analysed that does not alter thresholds or rules of sections 6-9. A4 changes only the candidate set of section 4.

**Reason (stated without hindsight softening).** On the dev seeds (7001-7003 / 7099) the frozen selection of Amendment M ended with the calibrated baseline Trail6 (a flat 6-week window) ahead of the selected models on two targets: V-USE by 0.060 nats (M2a, -2.948 vs Trail6 -2.888) and V-HEAVY by 0.074 nats (M2b, -2.212 vs -2.138) on the dev selection window. The cause is that the pre-registered M1 grid has no short enough half-life (the best H sat at the lowest grid value, H = 3). With that grid the minimum-data search returns "never" for both targets at both horizons, so they would be DROP-FORECAST by design. The dev numbers were seen before A4 was written, so A4 is a response to dev results and not a blind choice; dev seeds are never evidence of performance, and the registered seeds were not used to motivate it.

**The change (the only one).** The half-life grid of M1 is extended from H in {3, 6, 12, inf} to H in {3, 6, 12, inf, 1, 2, "win6"}:
- (a) **shorter half-lives**: H = 1 and H = 2 weeks (same weights 0.5^(k / H) as section 4);
- (b) **a hard-window member** "win6": weight 1 for lag k = 0..5 (the six most recent weeks, the same trailing weeks as the baseline Trail6) and weight 0 for older weeks, with M1's own calibration: reference share pi_all from all history, prior strength kappa in {2, 6, 20}, concentration cap phi_4 and phi_8 from {8, 16, 32, 64, 128, inf}, all exactly as for the other H values.
M2a and M2b are defined in section 4 as using "M1's H and kappa", so their H grid is extended in the same way and by the same three values; nothing else about M2a, M2b (kappa_p and kappa_s grids, base choice) changes. M3 is unchanged. The new values are listed AFTER the old ones, so the section 4 tie rule (ties go to the first listed value) keeps the old value on an exact tie. The selection procedure is run again unchanged on the same dev worlds and the same selection window: joint choice of (H, kappa, [kappa_p, kappa_s]) with phi_4, phi_8 chosen separately by mean exact log score; simplicity order M1, M2a, M2b, (M3); a more complex candidate replaces a simpler one only if better by more than 0.005 nats with a cluster-bootstrap lower bound above 0; the learning-curve study and the rule search of section 5.1 (grids, feasibility tests, cost, tie rule, one-step safety, "never" when nothing is feasible) are run again unchanged on the newly selected models. The new `selection.json` and `mindata_rule.json` supersede those of Amendment M (15.2); the text of 15.2 stays as written and its archived JSON files are kept in `results_v6/dev/amendment_m_archive/`. Re-running with the original grid reproduces the old `selection.json` byte for byte (sha256 4865fe32...), checked.

**What does NOT change.** The evaluation design (section 6: seeds, origins, horizons, units, metrics), the null world and its criteria (section 7), the pass margins, the K1, R1, U1, N criteria, the verdict logic and the per-horizon rule (section 8), the claim definitions and their constants (section 9), the baselines (Persist3, Trail6, AllMean, LinTrend12 and their calibration), the definition of "best baseline" (the baseline with the highest mean log score on the same units, so a selected hard-window member is still compared against Trail6 and the others), the minimum-data search procedure, the dev seeds, the app permissions of section 14. The generator and the v5 files are untouched.

**An honest consequence, stated in advance.** A hard-window member is essentially the Trail6 baseline: it counts the same six weeks and differs only by the prior of kappa pseudo-sessions at the all-history share and by its own (jointly chosen) caps. For any target where it is selected, the skill d against the best calibrated baseline is therefore about 0 by construction. The S1 margin of section 8 (d >= +0.02 with lower bound > 0) cannot be met in that case, so **ADOPT is unattainable by construction for a target where the hard-window member is selected**; the best possible verdict is **KEEP-EXPERIMENTAL via non-inferiority (S2)**, and only if K1, NF1, NF2 and the minimum-data rule also hold; otherwise it stays DROP-FORECAST. Consequently no claim type (trend, level, dose), which needs ADOPT, can be enabled for such a target. The same holds, with a small chance of exceeding the baseline, for very short half-lives (H = 1, 2), which are close to a short hard window. What the product shown to users is in that case: a **"simple recent-average forecast"** (the share of the last six weeks, carried forward) with a calibrated band, and the app must label it exactly so ("simple recent-average forecast"; never "model", never "AI", never a trend arrow or an effect word), under the permanent EXPERIMENTAL ribbon of section 14. This is a smaller promise than a forecasting model and is not presented as one. The registered run can still end in DROP-FORECAST for these targets.

**Evidence that no registered seed has been analysed (checked at the time of A4).** `data_v6/eval/` exists (975 files, seeds 7101-7105 and null 7199, generated once between 2026-12-02 00:23:59 and 00:24:07 by `generate --v6 --final` after Amendment M, as announced there; gitignored, deterministic) with manifest sha256 `cb8285080f7b65c13bab3e12a5bae83593e0b72ab28aed320ba6e11fe499e1e7` (SHA-256 over sorted file paths and file hashes). No file under `results_v6/`, `docs/`, `tests/`, `scripts/` or `src/` that refers to those seeds or was written from them exists; no `m3_*`, `rows_*` or summary file for seeds 71xx exists; `results_v6/` was last committed before the registered data were generated (git 711afc7 at 00:23:21, 4883abe at 00:30:41) and git history holds no result for a 71xx seed; no file in `data_v6/eval` has a modification time later than the generation burst. The coder's build notes record that the registered files were generated and never opened. The CLI refuses those seeds without `--final`.

### 15.4 Amendment A4 frozen numbers (dated 2026-12-02; supersede the numbers of 15.2)

Numbers of the dev selection and the learning-curve study re-run with the candidate set of 15.3 (the A4 text), dev seeds 7001-7003 / 7099 only, same procedure. `results_v6/dev/selection.json` and `mindata_rule.json` below replace the two files of 15.2 (archived in `results_v6/dev/amendment_m_archive/`; the text of 15.2 is unchanged). `--final` (CLI and `analyze_final`) refuses to run unless these two hashes match the files on disk and the v5 frozen files are unchanged.

**A4 outcome on the dev seeds (7001-7003 / 7099 only; same selection window and procedure as 15.2; nothing here is evidence of performance).** Mean exact log score per unit on the selection window (1173 / 1133 / 1126 units; V-IMP per rating):

| target | chosen model (A4) | parameters | score | best calibrated baseline | chosen minus best baseline | at 15.2 |
|---|---|---|---|---|---|---|
| V-USE | M1 | H = 2, kappa 2, phi_4 64, phi_8 16 | -2.9352 | Trail6 -2.8883 | -0.0469 | M2a, H 3: -0.060 |
| V-IMP | M2b (base M1) | H 12, kappa 20, kappa_s 40, phi_4 64, phi_8 64 | -1.0493 | AllMean -1.0545 | +0.0053 | unchanged |
| V-HEAVY | M2b (base M1) | H = 2, kappa 6, kappa_s 40, phi_4 32, phi_8 16 | -2.2069 | Trail6 -2.1378 | -0.0691 | M2b, H 3: -0.074 |

- **The hard-window member was not selected for any target, and the A4 hard-window member is not essentially Trail6.** The text of 15.3 says its skill against the best baseline would be about 0 by construction; the dev numbers show otherwise: under M1's calibration the prior of kappa pseudo-sessions at the ALL-HISTORY share is not neutral when the last six weeks hold few sessions (the all-history share is stale under a rising usage curve), so the best win6 setting scores -2.9408 (V-USE, kappa 2) and -2.2488 (V-HEAVY, kappa 20), i.e. about 0.05 and 0.11 nats below Trail6. The consequence stated in 15.3 for a SELECTED hard-window member (no ADOPT, at best KEEP-EXPERIMENTAL, label "simple recent-average forecast") remains the rule should it ever be selected; it was not selected here.
- **Minimum-data rule (same search and one-step safety): V-USE "never" at h = 4 and 8; V-HEAVY "never" at h = 4 and 8; V-IMP unchanged: h = 4 and h = 8 each W 10, S8 15, R12 15** (feasible before the safety step: W 8, S8 10, R12 10; n 1855 / 1759 units, d +0.007 / +0.008, lower bounds +0.005 / +0.005). For V-USE and V-HEAVY the best grid points have d against the best baseline of -0.017 (V-USE h = 4), -0.021 (h = 8), -0.011 (V-HEAVY h = 4), -0.029 (h = 8), all below the requirement d >= 0, so no point is feasible. Consequently V-USE and V-HEAVY remain DROP-FORECAST by design after A4, unless a further amendment changes the candidate set before the registered run.
- **Dress rehearsal of the registered procedure on the dev worlds (descriptive only):** V-USE h = 4 and 8: DROP-FORECAST (rule never); V-HEAVY h = 4 and 8: DROP-FORECAST (rule never); V-IMP h = 4: KEEP-EXPERIMENTAL (d +0.0035, LB +0.0013, S2 K1 R1 U1 N pass, S1 fails) and h = 8: KEEP-EXPERIMENTAL (d +0.0038, LB +0.0019). Below the rule (not shown) the chosen models score d -0.041 (V-USE h = 4), -0.048 (h = 8), -0.020 (V-HEAVY h = 4), -0.080 (h = 8) against the best baseline.
- Claims, the null world and the verdict logic are those of sections 7-9, unchanged. Re-running the selection with the original grid (A4 off) reproduces the 15.2 `selection.json` byte for byte. Full tables: `results_v6/dev/selection.json`, `mindata_rule.json`, `calibration_grid.csv`, `rule_search_grid.csv`, `docs/20c_V6_MINDATA_RULE.md`, `docs/22_V6_BUILD_NOTES.md` section 10.
- **Open point for the lead (not decided here):** if a usable usage forecast is wanted, a member with a flat (Beta(1,1)) reference, which is exactly Trail6 with its own phi, would have d = 0 and could at best reach KEEP-EXPERIMENTAL by S2; it needs its own amendment (A5) made before the registered seeds are analysed.
- The frozen JSON below carries the hashes that `--final` checks (it supersedes the hashes of 15.2): `sha256_selection_json`, `sha256_mindata_rule_json`, the chosen model and parameters per target, baseline phi, the rule, and the sha256 of every `src/rcl` file and of `synth_v5.py`.


```json
{
  "baseline_phi": {
    "V-HEAVY": {
      "AllMean": {
        "phi4": 16.0,
        "phi8": 8.0
      },
      "LinTrend12": {
        "phi4": 8.0,
        "phi8": 8.0
      },
      "Persist3": {
        "phi4": 32.0,
        "phi8": 32.0
      },
      "Trail6": {
        "phi4": 64.0,
        "phi8": 16.0
      }
    },
    "V-IMP": {
      "AllMean": {
        "phi4": 64.0,
        "phi8": 64.0
      },
      "LinTrend12": {
        "phi4": 8.0,
        "phi8": 8.0
      },
      "Persist3": {
        "phi4": 32.0,
        "phi8": 32.0
      },
      "Trail6": {
        "phi4": 32.0,
        "phi8": 32.0
      }
    },
    "V-USE": {
      "AllMean": {
        "phi4": 16.0,
        "phi8": 8.0
      },
      "LinTrend12": {
        "phi4": 16.0,
        "phi8": 8.0
      },
      "Persist3": {
        "phi4": 64.0,
        "phi8": 16.0
      },
      "Trail6": {
        "phi4": 32.0,
        "phi8": 16.0
      }
    }
  },
  "chosen_model": {
    "V-HEAVY": "M2b",
    "V-IMP": "M2b",
    "V-USE": "M1"
  },
  "freshness_weeks": 2,
  "minimum_data_rule": {
    "V-HEAVY": {
      "4": null,
      "8": null
    },
    "V-IMP": {
      "4": {
        "R12": 15,
        "S8": 15,
        "W": 10
      },
      "8": {
        "R12": 15,
        "S8": 15,
        "W": 10
      }
    },
    "V-USE": {
      "4": null,
      "8": null
    }
  },
  "parameters": {
    "V-HEAVY": {
      "M1": {
        "H": 2.0,
        "kappa": 6.0,
        "phi4": 32.0,
        "phi8": 16.0
      },
      "M2a": {
        "H": 2.0,
        "kappa": 6.0,
        "kappa_p": 30.0,
        "phi4": 32.0,
        "phi8": 16.0
      },
      "M2b": {
        "H": 2.0,
        "base": "M1",
        "kappa": 6.0,
        "kappa_s": 40.0,
        "phi4": 32.0,
        "phi8": 16.0
      }
    },
    "V-IMP": {
      "M1": {
        "H": 12.0,
        "kappa": 20.0,
        "phi4": 64.0,
        "phi8": 64.0
      },
      "M2a": {
        "H": "inf",
        "kappa": 20.0,
        "kappa_p": 30.0,
        "phi4": 64.0,
        "phi8": 32.0
      },
      "M2b": {
        "H": 12.0,
        "base": "M1",
        "kappa": 20.0,
        "kappa_s": 40.0,
        "phi4": 64.0,
        "phi8": 64.0
      },
      "M3": {
        "c": 1.25
      }
    },
    "V-USE": {
      "M1": {
        "H": 2.0,
        "kappa": 2.0,
        "phi4": 64.0,
        "phi8": 16.0
      },
      "M2a": {
        "H": 2.0,
        "kappa": 2.0,
        "kappa_p": 3.0,
        "phi4": 64.0,
        "phi8": 16.0
      },
      "M2b": {
        "H": 2.0,
        "base": "M1",
        "kappa": 2.0,
        "kappa_s": 40.0,
        "phi4": 64.0,
        "phi8": 16.0
      }
    }
  },
  "sha256_mindata_rule_json": "5d6211b3f0f7101f3e6c39b13fdc5f865166927b3d31bfbc392a72225617cdea",
  "sha256_selection_json": "cdfded475e2c6738f29369218ddcbb26fd61a4289e2d19d78f6c9e08051f9ddd",
  "sha256_src": {
    "__init__.py": "2f29bf074583409f6f2973d3633e0db50c0401f573929cf28303712b0628adf9",
    "arr.py": "f6d4b96144edbe7309c798fe54815ff284dbb4769a1a6ffa93c3ab317ac589aa",
    "arr_ext.py": "8df7ee792647e92a5b95ee7444ccefda80c2f836570e270ce61bb52f4604f0c3",
    "arr_real.py": "2959dc384917b6cf1b87da89c1259aa8c7e28f599904cd5e65a3fc66065942bf",
    "baselines.py": "f012ddb252bfd772765a6494667c7bc9052fadde654521b418b9142589ef0f9d",
    "cli.py": "c2e7e7187c9d388f071116d0b1f56c8eddf8ce706b041a2fe489c91da6f0dad7",
    "devstudy_v6.py": "3cfa4caca91675dfa70c00b7868201ad347d4bb11828ec2f79a2b045eb5dbb58",
    "evaluate.py": "9c76125a6bb0c43f7010f0f89001d83fc23e810bf36e707156a975d12efbd3f1",
    "evaluate_ext.py": "728cbad7291d7c177c11b9b6fef33212579a8b1c085acc7734826448950d50b9",
    "evaluate_v4.py": "e9332fd1287ae1feb4c3496c889ce058a6d927d8ce217356361d13e080e624c0",
    "evaluate_v5.py": "d1d13713683c9ff7b27ff5dfea317a51aa6132f8db62f73fcf818417f308432d",
    "evaluate_v6.py": "04ee044fea48dfa0edbcd3adc996cbc0b87bae5d157f56612a7d43636d37dbae",
    "forecast_v5.py": "73341cf0d1a80569e82dac891ec67fae5a4cfa036228b2de11f95b0c5ddeed79",
    "forecast_v6.py": "d963e4686a00edec3b3e4dbca02e8f20f71cd28bd4a6ad744d2a3bd150d38047",
    "generate.py": "8a43c7fa1779546607c05bc77e5e2c3a6fd43bcd0732f50241fc6ad233f09a11",
    "ingest.py": "76525fadc87d8cdbe4578da3e19bd1f3ebfaea6dcdd4cf19705b37bfcc7ab907",
    "ingest_ext.py": "8eed1b7cb7fe9daf5db1e41874e9be6fb8d34099455a5fa5cf958d3c09295398",
    "pipeline.py": "7b4b91a34c1ac9580466145717dc453bcf627eaa17907d01f6f182886773f502",
    "pipeline_ext.py": "367cebb27639e788d7a4d03539522f5ea76fac36dcaa28b5ae52ea928aabe89a",
    "pipeline_real.py": "84313e001fb8d6f4026afad2dd6312f98d17ee3b5e3654aea2a17336e839c8fe",
    "pipeline_v4.py": "26372c58834f07cfa68260e23c3815b0615c98f6c7b8883fc62618e847ee14df",
    "portfolio_ext.py": "e8203ece9b0d8a5d25007c7f90d14d28975010ca3c528996ebef6c75b1db1253",
    "portfolio_real.py": "7f8f53eb514fbd2f822eff487465e1842438c87b152871616748dcafc9756054",
    "portfolio_v4.py": "621a102e6370f64ea17e801f0374a61cd67881d1a0bb2b82e58a0283a241ee53",
    "prioritize.py": "e068e656bef2febf14b654df94146ce3f787af0501ca4e799754d9bbcf554589",
    "resilience.py": "e99d5aa9a32b12962d7b4095e3dbfff1b480ef7c06b47bc61006998ecb065b67",
    "resilience_ext.py": "8b53812d1b90e9cc97185c4a75214d9ea82670555b1ee79f88e158d1f1ecff89",
    "resilience_real.py": "f06b58c754dec747399dd49306ec336fa885704fa8a6e847e1b903ec8141b223",
    "schema.py": "c45ab0255be9ab6c6f2587b93d9c3cb0091fb6d9720b70cfec827e2a664017f0",
    "synth.py": "d4cf14b6676ca80aaf5712dd5df119b6aa0a46211b43f666d1f51b2ccb96fcd4",
    "synth_ext.py": "573268294b4c2293f3fb260afca5386e3257cfd1d4651dd6307e1aa2718ba204",
    "synth_v5.py": "c14872f4544c873f2be4d4f792d838ca2e62ab60fcf36847351d2966ef259158",
    "synth_v6.py": "a2faea052c4cd4078e352558de0eb2da20d2c3a1bd9eddece046a137ca666c38",
    "viz.py": "68cc3cb5247455d121e8ebb81d3a1513abf9c48ccf33c6a54fd4be586fa3ce28"
  },
  "sha256_synth_v5": "c14872f4544c873f2be4d4f792d838ca2e62ab60fcf36847351d2966ef259158"
}
```

### 15.5 Amendment A5 (dated 2026-12-02; decided by the lead, written BEFORE the dev selection and the learning-curve study are re-run and BEFORE any registered seed is analysed)

Allowed by section 15.1: a dated amendment made before the registered seeds are analysed that does not alter thresholds or rules of sections 6-9. A5 changes only the candidate set of section 4, for V-USE and V-HEAVY.

**Reason (without hindsight softening).** Amendment A4 did not rescue V-USE or V-HEAVY. On the dev seeds (7001-7003 / 7099) the hard-window member "win6" of A4, calibrated like M1, was never selected: its prior is the all-history share, which is stale when the last six weeks hold few sessions, and the best win6 setting scored -2.9408 (V-USE) and -2.2488 (V-HEAVY) against -2.8883 and -2.1378 for the calibrated baseline Trail6, i.e. about 0.05 and 0.11 nats lower. The dev numbers were seen before A5 was written, so A5 is a response to dev results and not a blind choice. The registered seeds were not used to motivate it.

**The change (the only one).** One candidate is added to the candidate sets of V-USE and V-HEAVY (not V-IMP): **F6, a flat recent-average member.** Its point forecast is exactly the point forecast of Trail6: Beta(1,1) prior (Dirichlet(1) for three categories) plus the counts of the last 6 weeks (hard window, weight 1 for lag 0..5, else 0), no reference prior from any longer history, no school prior. It has its own concentration cap phi_4, phi_8 chosen by the same calibration procedure as every other member (grid {8, 16, 32, 64, 128, inf}, separately per horizon, maximum mean exact log score on the dev selection window, ties to the first listed value). F6 is the simplest candidate. The existing champion-challenger chain M1 -> M2a -> M2b is run exactly as before; its winner then replaces F6 only by the usual rule (better by more than 0.005 nats AND a dev cluster-bootstrap lower bound above 0); otherwise F6 is selected. The selection procedure, the learning-curve study and the rule search of section 5.1 are run again unchanged on the newly selected models. The new `selection.json` and `mindata_rule.json` supersede those of 15.4 (archived in `results_v6/dev/amendment_a4_archive/`; the text of 15.2-15.4 stays as written). With A5 switched off the code reproduces the 15.4 `selection.json` byte for byte (sha256 cdfded47...), checked.

**What does NOT change.** The evaluation design (section 6: seeds, origins, horizons, units, metrics), the null world and its criteria (section 7), the pass margins, K1, R1, U1 and N, the verdict logic and the per-horizon rule (section 8), the claim definitions and constants (section 9), the baselines and their calibration, the definition of "best baseline" (the baseline with the highest mean log score on the same units), the minimum-data search procedure, the dev seeds, the app permissions of section 14, the generator and the v5 files.

**The honest consequence, in plain words.** When F6 is selected, the forecast IS the best simple baseline: it makes the same point forecast as Trail6 with the same dispersion rule. The margin d against the best baseline is therefore 0 by construction (exactly 0 when Trail6 is the best baseline on the evaluated units, and never above 0; it is slightly below 0 only if another baseline happens to beat Trail6 on them). The S1 criterion of section 8 (d >= +0.02) is tautologically unmet, so **ADOPT is impossible** for such a target. A verdict of KEEP-EXPERIMENTAL for it rests ONLY on the real criteria that remain testable: calibration and coverage (K1), reliability, the null world (no harm, no false claims), and the minimum-data rule being feasible. It shows that the band is honest; it is not evidence that anything was learned. Such a verdict must be reported as **"KEEP-EXPERIMENTAL (baseline product)"**. The app must label the product **"simple recent-average forecast"** and must never describe it as a model, AI, a learned pattern or evidence of skill, under the permanent EXPERIMENTAL ribbon of section 14. No claim type (trend arrow, level, dose) may be enabled for it unless the registered permutation claim rule of section 9 passes; that rule requires ADOPT, so in practice none is enabled. The registered run can still end in DROP-FORECAST for these targets (for example if calibration or the null criteria fail).

**Evidence that no registered seed has been analysed (checked at the time of A5, again after a container restart).** `data_v6/eval/` holds the files generated once between 2026-12-02 00:23:59 and 00:24:07; no file in it has a later modification time; `results_v6/final` does not exist; no result, `m3_*` or `rows_*` file for seeds 7101-7105 or 7199 exists; git history holds no such result (last commit 16b26f9, the A4 commit). The CLI refuses those seeds without `--final`, and the append functions for A5 refuse to run if `results_v6/final` exists.

### 15.6 Amendment A5 frozen numbers (dated 2026-12-02; supersede the numbers of 15.4)

Numbers of the dev selection and the learning-curve study re-run with the candidate set of 15.5 (the A5 text), dev seeds 7001-7003 / 7099 only, same procedure. `results_v6/dev/selection.json` and `mindata_rule.json` below replace the two files of 15.4 (archived in `results_v6/dev/amendment_a4_archive/`; the text of 15.2-15.4 is unchanged). `--final` (CLI and `analyze_final`) refuses to run unless these two hashes match the files on disk and the v5 frozen files are unchanged.

**A5 outcome on the dev seeds (7001-7003 / 7099 only; same selection window and procedure as 15.2 and 15.4; nothing here is evidence of performance).** Mean exact log score per unit on the selection window (1173 / 1133 / 1126 units; V-IMP per rating):

| target | selected (A5) | parameters | score | best calibrated baseline | selected minus best baseline | product label |
|---|---|---|---|---|---|---|
| V-USE | F6 | phi_4 32, phi_8 16 | -2.8883 | Trail6 -2.8883 | 0.0000 (by construction) | simple recent-average forecast |
| V-IMP | M2b (base M1) | H 12, kappa 20, kappa_s 40, phi_4 64, phi_8 64 | -1.0493 | AllMean -1.0545 | +0.0053 | recent weeks, carried forward (unchanged, no F6 candidate) |
| V-HEAVY | F6 | phi_4 64, phi_8 16 | -2.1378 | Trail6 -2.1378 | 0.0000 (by construction) | simple recent-average forecast |

- Selection of F6: the unchanged M1 -> M2a -> M2b chain ended in M2b (V-HEAVY) and M2a/M1 (V-USE); the winner would replace F6 only if better by more than 0.005 nats with a lower bound above 0. It was worse than F6 by -0.0469 (V-USE, M1 against F6, bootstrap upper bound -0.029) and by -0.0691 (V-HEAVY, M2b against F6, upper bound -0.043), so F6 is selected. F6's phi equals the calibrated Trail6 phi (same procedure and units), so its scores equal Trail6's exactly.
- **Minimum-data rule (same search, one-step safety), h = 4 and h = 8 alike:** V-USE W 10, S8 15 (feasible before safety W 8, S8 10; n 2000 / 1892; d 0.000, lower bound 0.000); V-HEAVY W 10, S8 15, R12 15 (feasible before safety W 8, S8 10, R12 10; n 1850 / 1756; d 0.000); V-IMP unchanged: W 10, S8 15, R12 15. The V-USE and V-HEAVY rules are feasible only because d = 0 satisfies the d >= 0 requirement; they are a coverage floor, not a skill threshold.
- **Dress rehearsal of the registered procedure on the dev worlds (descriptive only; no verdict is evidence of performance):** V-USE h = 4 and 8: **DROP-FORECAST**; V-HEAVY h = 4 and 8: **DROP-FORECAST**; V-IMP h = 4 and 8: KEEP-EXPERIMENTAL (d +0.0035 / +0.0038, S1 fails; unchanged). For the two F6 targets S2, K1 and U1 pass (d = 0.000, coverage 0.80 to 0.82 at 80%) but the verdict fails on N (in the dev null world another baseline beats Trail6, so the null no-harm criterion fails: d -0.002 at V-USE h = 4, -0.134 at V-HEAVY h = 4, -0.030 at V-HEAVY h = 8; the null coverage at V-USE h = 8 is 0.92, above the K1/N band) and on R1 (reliability slope 0.27 to 0.78, ECE 0.04 to 0.09). So the baseline product does not pass the registered null and reliability criteria on dev. Had they passed, the report label would be "KEEP-EXPERIMENTAL (baseline product)". No claim type is enabled for any target.
- Claims, the null world and the verdict logic are those of sections 7-9, unchanged. Running with A5 switched off reproduces the 15.4 `selection.json` byte for byte (sha256 cdfded47...). Full tables: `results_v6/dev/selection.json`, `mindata_rule.json`, `calibration_grid.csv`, `rule_search_grid.csv`, `docs/20c_V6_MINDATA_RULE.md`, `docs/22_V6_BUILD_NOTES.md` section 11, `tests/golden_v6/golden_a4_to_a5_diff.txt`.
- The frozen JSON below carries the hashes that `--final` checks (it supersedes the hashes of 15.4): `sha256_selection_json`, `sha256_mindata_rule_json`, the chosen model and parameters per target, baseline phi, the rule, the product label per target, and the sha256 of every `src/rcl` file and of `synth_v5.py`.


```json
{
  "baseline_phi": {
    "V-HEAVY": {
      "AllMean": {
        "phi4": 16.0,
        "phi8": 8.0
      },
      "LinTrend12": {
        "phi4": 8.0,
        "phi8": 8.0
      },
      "Persist3": {
        "phi4": 32.0,
        "phi8": 32.0
      },
      "Trail6": {
        "phi4": 64.0,
        "phi8": 16.0
      }
    },
    "V-IMP": {
      "AllMean": {
        "phi4": 64.0,
        "phi8": 64.0
      },
      "LinTrend12": {
        "phi4": 8.0,
        "phi8": 8.0
      },
      "Persist3": {
        "phi4": 32.0,
        "phi8": 32.0
      },
      "Trail6": {
        "phi4": 32.0,
        "phi8": 32.0
      }
    },
    "V-USE": {
      "AllMean": {
        "phi4": 16.0,
        "phi8": 8.0
      },
      "LinTrend12": {
        "phi4": 16.0,
        "phi8": 8.0
      },
      "Persist3": {
        "phi4": 64.0,
        "phi8": 16.0
      },
      "Trail6": {
        "phi4": 32.0,
        "phi8": 16.0
      }
    }
  },
  "chosen_model": {
    "V-HEAVY": "F6",
    "V-IMP": "M2b",
    "V-USE": "F6"
  },
  "freshness_weeks": 2,
  "minimum_data_rule": {
    "V-HEAVY": {
      "4": {
        "R12": 15,
        "S8": 15,
        "W": 10
      },
      "8": {
        "R12": 15,
        "S8": 15,
        "W": 10
      }
    },
    "V-IMP": {
      "4": {
        "R12": 15,
        "S8": 15,
        "W": 10
      },
      "8": {
        "R12": 15,
        "S8": 15,
        "W": 10
      }
    },
    "V-USE": {
      "4": {
        "S8": 15,
        "W": 10
      },
      "8": {
        "S8": 15,
        "W": 10
      }
    }
  },
  "parameters": {
    "V-HEAVY": {
      "F6": {
        "phi4": 64.0,
        "phi8": 16.0
      },
      "M1": {
        "H": 2.0,
        "kappa": 6.0,
        "phi4": 32.0,
        "phi8": 16.0
      },
      "M2a": {
        "H": 2.0,
        "kappa": 6.0,
        "kappa_p": 30.0,
        "phi4": 32.0,
        "phi8": 16.0
      },
      "M2b": {
        "H": 2.0,
        "base": "M1",
        "kappa": 6.0,
        "kappa_s": 40.0,
        "phi4": 32.0,
        "phi8": 16.0
      }
    },
    "V-IMP": {
      "M1": {
        "H": 12.0,
        "kappa": 20.0,
        "phi4": 64.0,
        "phi8": 64.0
      },
      "M2a": {
        "H": "inf",
        "kappa": 20.0,
        "kappa_p": 30.0,
        "phi4": 64.0,
        "phi8": 32.0
      },
      "M2b": {
        "H": 12.0,
        "base": "M1",
        "kappa": 20.0,
        "kappa_s": 40.0,
        "phi4": 64.0,
        "phi8": 64.0
      },
      "M3": {
        "c": 1.25
      }
    },
    "V-USE": {
      "F6": {
        "phi4": 32.0,
        "phi8": 16.0
      },
      "M1": {
        "H": 2.0,
        "kappa": 2.0,
        "phi4": 64.0,
        "phi8": 16.0
      },
      "M2a": {
        "H": 2.0,
        "kappa": 2.0,
        "kappa_p": 3.0,
        "phi4": 64.0,
        "phi8": 16.0
      },
      "M2b": {
        "H": 2.0,
        "base": "M1",
        "kappa": 2.0,
        "kappa_s": 40.0,
        "phi4": 64.0,
        "phi8": 16.0
      }
    }
  },
  "product_label": {
    "V-HEAVY": "simple recent-average forecast",
    "V-IMP": "recent weeks, carried forward",
    "V-USE": "simple recent-average forecast"
  },
  "sha256_mindata_rule_json": "cb1606c158d46051fbbe688aedaf0c983fa970d11e6efa4ae0e50cf520c5c816",
  "sha256_selection_json": "abc35b7305c1e9cf11c8dce48a6bc65375ac9bdaf9698e20305c4488e6435212",
  "sha256_src": {
    "__init__.py": "2f29bf074583409f6f2973d3633e0db50c0401f573929cf28303712b0628adf9",
    "arr.py": "f6d4b96144edbe7309c798fe54815ff284dbb4769a1a6ffa93c3ab317ac589aa",
    "arr_ext.py": "8df7ee792647e92a5b95ee7444ccefda80c2f836570e270ce61bb52f4604f0c3",
    "arr_real.py": "2959dc384917b6cf1b87da89c1259aa8c7e28f599904cd5e65a3fc66065942bf",
    "baselines.py": "f012ddb252bfd772765a6494667c7bc9052fadde654521b418b9142589ef0f9d",
    "cli.py": "1a943ff7094a98ed2b7e49f8bcda030d53a349ddd2b3a84a2abfb964666d1231",
    "devstudy_v6.py": "881cd55d023be19f4368b86ec941597dc6fd28254c1ee44d8f06cbe0bd3a0a4f",
    "evaluate.py": "9c76125a6bb0c43f7010f0f89001d83fc23e810bf36e707156a975d12efbd3f1",
    "evaluate_ext.py": "728cbad7291d7c177c11b9b6fef33212579a8b1c085acc7734826448950d50b9",
    "evaluate_v4.py": "e9332fd1287ae1feb4c3496c889ce058a6d927d8ce217356361d13e080e624c0",
    "evaluate_v5.py": "d1d13713683c9ff7b27ff5dfea317a51aa6132f8db62f73fcf818417f308432d",
    "evaluate_v6.py": "f033d37b388a5501a237626397c06e795ce7daee5d36c65243387ae7a379b93c",
    "forecast_v5.py": "73341cf0d1a80569e82dac891ec67fae5a4cfa036228b2de11f95b0c5ddeed79",
    "forecast_v6.py": "0d09a3eca6a3151836146d5a6f1b9af90b58205275f2d51d5d29c30abf6de887",
    "generate.py": "8a43c7fa1779546607c05bc77e5e2c3a6fd43bcd0732f50241fc6ad233f09a11",
    "ingest.py": "76525fadc87d8cdbe4578da3e19bd1f3ebfaea6dcdd4cf19705b37bfcc7ab907",
    "ingest_ext.py": "8eed1b7cb7fe9daf5db1e41874e9be6fb8d34099455a5fa5cf958d3c09295398",
    "pipeline.py": "7b4b91a34c1ac9580466145717dc453bcf627eaa17907d01f6f182886773f502",
    "pipeline_ext.py": "367cebb27639e788d7a4d03539522f5ea76fac36dcaa28b5ae52ea928aabe89a",
    "pipeline_real.py": "84313e001fb8d6f4026afad2dd6312f98d17ee3b5e3654aea2a17336e839c8fe",
    "pipeline_v4.py": "26372c58834f07cfa68260e23c3815b0615c98f6c7b8883fc62618e847ee14df",
    "portfolio_ext.py": "e8203ece9b0d8a5d25007c7f90d14d28975010ca3c528996ebef6c75b1db1253",
    "portfolio_real.py": "7f8f53eb514fbd2f822eff487465e1842438c87b152871616748dcafc9756054",
    "portfolio_v4.py": "621a102e6370f64ea17e801f0374a61cd67881d1a0bb2b82e58a0283a241ee53",
    "prioritize.py": "e068e656bef2febf14b654df94146ce3f787af0501ca4e799754d9bbcf554589",
    "resilience.py": "e99d5aa9a32b12962d7b4095e3dbfff1b480ef7c06b47bc61006998ecb065b67",
    "resilience_ext.py": "8b53812d1b90e9cc97185c4a75214d9ea82670555b1ee79f88e158d1f1ecff89",
    "resilience_real.py": "f06b58c754dec747399dd49306ec336fa885704fa8a6e847e1b903ec8141b223",
    "schema.py": "c45ab0255be9ab6c6f2587b93d9c3cb0091fb6d9720b70cfec827e2a664017f0",
    "synth.py": "d4cf14b6676ca80aaf5712dd5df119b6aa0a46211b43f666d1f51b2ccb96fcd4",
    "synth_ext.py": "573268294b4c2293f3fb260afca5386e3257cfd1d4651dd6307e1aa2718ba204",
    "synth_v5.py": "c14872f4544c873f2be4d4f792d838ca2e62ab60fcf36847351d2966ef259158",
    "synth_v6.py": "a2faea052c4cd4078e352558de0eb2da20d2c3a1bd9eddece046a137ca666c38",
    "viz.py": "68cc3cb5247455d121e8ebb81d3a1513abf9c48ccf33c6a54fd4be586fa3ce28"
  },
  "sha256_synth_v5": "c14872f4544c873f2be4d4f792d838ca2e62ab60fcf36847351d2966ef259158"
}
```

### 15.7 Amendment F (integrity freeze; dated 2026-12-02; appended by the fixer BEFORE any registered seed is analysed; append-only)

This amendment is an INTEGRITY FREEZE. It changes no statistic, model, threshold, seed, criterion, verdict rule or analysis step; nothing in sections 1 to 14 or in Amendments M, A4 and A5 is altered, and `src/rcl/forecast_v6.py`, `synth_v6.py`, `evaluate_v6.py` and every other module that computes a number are byte-identical to the state frozen in 15.6. Its only purpose is to make silent edits impossible between the freeze and the registered run (test report 23-13, debug report 24 section 5).

What the guard now checks. `generate --v6 --final` and `analyze --v6 --final` read `results_v6/dev/freeze.json` and refuse unless all of these still match:
1. the SHA-256 of every `src/rcl/*.py` file (all v6 source files, and every v5 and earlier module in the same folder), including `cli.py` itself;
2. the SHA-256 of this document (`docs/20b_V6_PREREGISTRATION.md`) including this amendment (the hash cannot be written into this text; it lives in the freeze file);
3. the SHA-256 of `tests/golden_v6/golden_v6.json`;
4. the SHA-256 of the three page scripts `rcl6-constants`, `rclfore6-src` and `rclviz` of `starter/ai_class_log_v6_proposed.html` (the block `rcl6-registered` is the only part of the page that may change after the run, by design);
5. at analysis only: the listing of `data_v6/eval` (sorted relative paths and sizes, read from the directory listing, no file content) and the absence of a non-empty `results_v6/final` (a second registered run needs its own amendment);
6. as before: Amendment M, A4 and A5 text, and the hashes of `selection.json`, `mindata_rule.json` and the five frozen v5 files (section 15.6).
The data manifest already recorded in 15.3 (sha256 `cb8285080f7b65c13bab3e12a5bae83593e0b72ab28aed320ba6e11fe499e1e7`, over file paths and file hashes of the 975 files) is copied into the freeze file as a recorded value; it is not recomputed by the guard, because computing it reads the registered files and no registered file was opened for this amendment.

Any later edit to a pinned file requires a new dated amendment and a new freeze file; the numbers in 15.6 are not touched by this amendment. The changes made by the fixer around this amendment (page and test changes, docs/25) do not touch any registered number.
