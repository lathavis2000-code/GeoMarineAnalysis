# 04 DEBUG REPORT

SYNTHETIC DATA. Research prototype, not validated. No real student data. No claim about real-world AI effects on learning.

Debugger role: diagnosis only. `src/`, `tests/`, success criteria and `data/`/`results/` were not changed. Scratch diagnostics are in `debug/` (`d_c1.py`, `d_c1b.py`, `d_combo.py`, `d_c2.py`, `d_c2b.py`, `d_c5.py`, `d_c5b_c4.py`, `d_117.py`, `d_null.py`, `d_det.py`, `c4_c5_multiseed.csv`). They import the pipeline from `src/` and call `generate()` in memory. Held-out checks use seeds 101-120 (structured) and 201-210, 301-320 (null), never the five reported seeds, so alternatives are not tuned on the reported seeds. Total runtime was under a minute and no background processes were left.

## 0. Cross-cutting checks

| check | result |
|---|---|
| Truth leakage into the pipeline | None. `grep` shows truth files are read only in `pipeline.py` after `classify_arr`, `components` and `practice_table` have run, and only passed to `evaluate.py`. No rule uses a truth-derived column. |
| Determinism | `generate(11)` gives identical row hashes under `PYTHONHASHSEED` 0, 1 and 777. The csv on disk equals the regenerated data. Re-running `run_analysis` on seed_11 reproduces the stored metrics (macro-F1, Spearman, naive gain) exactly to 1e-12. |
| Off-by-one / aggregation | None found. K = ceil(0.3*196 - 1e-9) = 59. Shrinkage uses the per-metric non-missing counts (`n_time`, `n_uc`). The z-scores use testable cells. `check_representation` matches `select_portfolio`. Missing `time_saved` is treated as "consistent" in the avoidance rule, which is harmless. |
| Missing-data handling | Reasonable. Missingness is MNAR-ish by design (higher at high testing pressure). It reduces effective n but does not bias the rule features beyond the intended confounder. |
| Code bugs | No code bug explains any of C1, C2, C4 or C5. Every failure traces to the generator or ground-truth definition, to rule or score design, or to criterion specification. |
| Seed luck | The five reported seeds are at the low end. On 20 held-out seeds the unchanged ARR rules give macro-F1 0.682 (reported: 0.627) and F1 A/R/Rec of 0.71/0.72/0.61 (reported: 0.64/0.72/0.52). The C1 gap is real but smaller than reported. |

## 1. C1 ARR recovery (macro-F1 0.627 vs 0.70; recovery F1 0.52 vs 0.60)

Verdict: not a code bug. Rule design is too strict and uses evidence the generator makes scarce, (a)-design plus (b) for part of avoidance. Precision is about 0.9-1.0 and recall is the problem. A gate-by-gate accounting of every true positive (5 seeds, `d_c1.py`):

| label | true n | detected | why missed |
|---|---|---|---|
| Avoidance | 161 | 83 | ban-district exclusion 43 (27% of true avoiders sit in ban districts); n_foundational < 4: 20; contrast < 0.30: 12; A_score < 0.70: 3 |
| Resistance | 152 | 88 | n_assessment < 4: 38; hold test fails: 23; redesign_share < 0.60: 3 |
| Recovery | 143 | 51 | zero observed episodes: 62 (43%); failure-log rate < 0.60: 16; trial rate < 0.20: 10; median days > 10: 4 |

Findings by label:

- **Recovery (largest loss).** 43% of true recoverers have no `bad_episode` entry, because the expected episode count is only about 1 per classroom (`p = 0.10*(1.3-theta)` per AI entry). The rule requires at least one episode, so these are unidentifiable under the rule. But the planted signal also lives in other observables. `new_workflow_trial` (0.35 vs 0.06) gives AUC 0.925 for the recover flag across all classrooms, and `median_days` gives AUC 0.989 where observed. The rule discards the trial signal when there is no episode. Among classrooms with at least one episode, recall is 0.63. The `log_rate >= 0.60` gate then makes 2-episode classrooms need 2 of 2 logged (1 of 2 = 0.5 is below 0.60), a small-n quirk.
- **Resistance.** The "learning holds with student AI" test (`hold_gap >= -0.30`) falsely rejects 15% of true resisters. It compares understanding on student-AI entries with other entries within the classroom, so it is confounded by task mix and noise. The generator only zeroes harm on redesigned assessments, so "holds" is not a planted property of resisters. Dropping the hold test on held-out seeds lifts resistance recall 0.57 to 0.74 at precision 0.99. Separately, 48% of held-out classrooms have fewer than 4 assessment entries (assessment has task weight about 0.12), so the evidence floor `n_assessment >= 4` is itself a recall limiter (b/c).
- **Avoidance.** The 43 missed ban-district avoiders are mostly unidentifiable, not a rule error. Their A_score is about 0.95, but non-avoiders in ban districts are also about 0.8 AI-free, which creates a floor effect and no contrast. The truth label `avoid` ignores policy, while the design's own text says ban-forced AI-free work is not deliberate. The truth and the rule therefore disagree about what Avoidance means (b). On non-ban truth the reported F1 is 0.48-0.94. Seed 22 is the weakest (non-ban F1 0.48), consistent with low evidence, though I did not isolate the cause.
- **Multi-label and primary label.** `arr_primary` margins are not used by the C1 metrics, so there is no effect on C1.

Exploratory alternatives on the 20 held-out seeds (not tuned on seeds 11-55; each cuts precision a little, with null flag rates still low):

| variant | A / R / Rec F1 | macro | null flag rate |
|---|---|---|---|
| current rules | 0.71 / 0.72 / 0.61 | 0.682 | A 0.031, R 0.001, Rec 0.001 |
| R: drop hold test | 0.71 / 0.84 / 0.61 | 0.723 | R about 0.001 |
| R: no hold test, n_assess >= 3 | 0.71 / 0.89 / 0.61 | 0.739 | R 0.006 |
| Rec: trial_rate >= 0.20 with >= 10 AI-reported entries, episodes optional | 0.71 / 0.72 / 0.74 | 0.724 | Rec 0.019 (combo) |
| both R and Rec changes | 0.71 / 0.89 / 0.74 | 0.781 | R 0.006, Rec 0.019 |

Avoidance does not move: dropping the ban exclusion gives 0.72, so that part of the loss is evidence-limited, not rule-limited. The thresholds above are my diagnostic choices (the design's stated 0.20 trial threshold is reused), and in a real log such separation could not be checked.

## 2. C2 Spearman(score, theta) 0.27-0.47 vs 0.60

Verdict: (b)/(c). The composite score includes components the generator does not tie to theta, and the one component that carries theta (U) is confounded by district pressure. Not a code bug. Per-component Spearman with theta (`d_c2.py`):

| seed | score | U | S | W | R | U adjusted for grade, subject, IEP, pressure |
|---|---|---|---|---|---|---|
| 11 | 0.41 | 0.57 | 0.21 | 0.02 | 0.25 | 0.83 |
| 22 | 0.42 | 0.60 | 0.11 | -0.04 | 0.19 | 0.84 |
| 33 | 0.43 | 0.66 | 0.12 | 0.05 | 0.45 | 0.90 |
| 44 | 0.27 | 0.56 | -0.03 | -0.07 | 0.33 | 0.87 |
| 55 | 0.47 | 0.68 | 0.19 | -0.07 | 0.34 | 0.88 |

- **W (weight 0.20) is essentially independent of theta.** It is driven by the district prep deficit (rho -0.7 to -0.9 with W) and by time saved, and theta enters neither (rho(prep, theta) about 0). It adds only noise relative to the target.
- **S (weight 0.25) is nearly unidentifiable.** The planted stability signal is a slope of about -0.35*(1.2-theta) per pressure unit. The within-classroom pressure SD is only about 0.35, so with entry noise 0.55 and about 30 entries the slope standard error (about 0.25) exceeds the theta-driven slope difference (about 0.14). The sd term is mostly entry noise.
- **R is weak** because 31-53% of classrooms have no observed episode and receive the cohort mean.
- **U is the only real signal but is confounded.** Rho is 0.55-0.68 raw. Residualising entry-level understanding on grade, subject, IEP share and pressure index lifts it to 0.83-0.90. The district-pressure term is the big confounder, and the score's U does not adjust for it.
- Score variants (rank-z weighting, diagnostic only): dropping W gives 0.55-0.66; U + R gives 0.57-0.72; adjusted-U alone gives 0.55-0.73 when pressure is not adjusted. None of these is a validated fix.
- The null dataset gives rho 0.29 and is not a null test for C2, as the build notes already say.

So the criterion "score tracks theta at >= 0.60 in every seed" is mis-specified relative to a score that by its own definition (weights 0.20 on workload) measures things other than theta. The honest reading is that the composite as defined does not recover the planted latent factor well. The 0.60 target is reachable only with an adjusted-U-dominant score, not by changing the threshold.

## 3. C4 beats naive time-only in 3/5 (need 4)

Verdict: (c) plus (b), with an honest small-n component; not a code bug.

- **Time and ROI are strongly coupled by the generator.** Across cells, corr(true_time, true_delta) is about 0.65 and corr(true_time, true_roi) is about 0.91. Ranking by the *true* time alone captures 0.94 of oracle gain. Naive time-only is therefore close to the ceiling, and any pipeline margin is small by construction.
- **The comparator is not like-for-like.** The pipeline is representation-constrained and the naive baseline is unconstrained. The pipeline's own unconstrained ablation beats naive in 4 of 5 reported seeds (gain 0.901 vs 0.865 mean), and the constrained pipeline beats the fair counterpart `time_only_constrained` in 5 of 5 (0.889 vs 0.837) and in 20 of 20 held-out seeds. The representation constraint costs a few ROI points by design (design section 5).
- **The 3 of 5 verdict is within sampling noise.** Over 20 held-out seeds the constrained pipeline beats unconstrained naive in 16 of 20 (80%), with mean gain difference +0.034 (sd 0.07). The two reported losses are 0.007 and 0.007. With p of about 0.7-0.8 per seed, "at least 4 of 5" passes only about 55-74% of the time.
- **Fragility under sparse data.** Held-out seed 117 has 91 of 140 classrooms in ban districts (random district draw) and only 104 testable cells. The forced stratum picks then include a truly harmful planted cell, and gain falls to 0.61 (pipeline) vs 0.81 (naive). This is a robustness weakness of "best eligible cell in every stratum" with noisy cell estimates, and a real finding.

## 4. C5 recall (seeds 11 and 44 below 0.60; mean 0.626)

Verdict: (a)/(b) rule-proxy mismatch. The flag uses the wrong observable for the planted `r`. Not a code bug, since the code implements the stated rule.

- Pooled over the five seeds, 146 cells are truly bleached (120 planted at -0.6, 26 natural) and 49 testable ones are missed (37 planted, 12 natural). In 41 of the 49 missed testable cells, `ai_use_share < threshold`, while `uc_shrunk` is clearly negative (about -0.7 to -1.0 for planted cells). Only 12 miss on understanding.
- The reason: `ai_use_share` is student-involved entries over ALL entries, i.e. roughly `p_any * r`, where `p_any` varies with district policy, device access and avoiders. The planted truth `r` is student involvement *given* AI use (>= 0.5). The relative 65th-percentile threshold (0.23-0.32 here) flags only the heaviest-adoption cells. Planted cells average share 0.35, and K-2 foundational cells are diluted because avoiders and ban districts use little AI there.
- Natural bleached cells (true_delta -0.2 to -0.6, mean -0.33) are weakly detectable: recall 0.40 vs 0.67 for planted cells (-0.6). Shrinkage to the global mean (k=5) pulls them above the -0.4 threshold.
- Alternative observable (diagnostic): `r_hat` = student-involved share among AI-reported entries >= 0.5 (the truth definition), with the same `uc_shrunk <= -0.4`. Recall rises 0.626 to 0.90 on the five seeds and to 0.87 on 20 held-out seeds, and precision is unchanged (0.95). The current rule's held-out recall is 0.56 (below 0.60 in 12 of 20 seeds).
- Precision false positives are few (5 in 5 seeds); they are plausible-noise cells.

## 5. Null seed 99: 5 avoidance flags and 1 bleached cell

Verdict: (d) honest, expected statistical false positives, plus a minor design point on the small-n rule.

- **Avoidance.** All 5 flags have n_foundational 4-9 (three with n=4), none in ban districts (excluded), and Fisher exact p of 0.03-0.19. Among the 110 testable null classrooms, about 5.5 would be expected below p < 0.05 by chance. Across 10 further null seeds the rate is 0.031 per classroom (43 of 1400), consistent. The threshold rule (point estimate with n >= 4) offers no multiplicity or small-n control, so a binomial/exact test or n >= 6 would tighten it. It still passes C6 (<= 0.10).
- **Bleached cell.** One flag (feedback x arts x 3-5, n_ai 10, share 0.24 vs threshold 0.20, uc_shrunk exactly about -0.40, i.e. at the boundary). Across 20 other null seeds the mean is 1.7 flagged cells (0.87% of cells; range 0-4). So 1 of 196 is the normal null level, below the 5% criterion.
- This also reconfirms the null split-half Jaccard of 0.19 (random expectation) and zero resistance/recovery flags: the pipeline does not invent much structure.

## 6. Other observations

- C6 structured split-half Jaccard passes by 0.002 (0.402). It is a noisy statistic; seeds 11 and 22 are individually below 0.40. Treat as marginal.
- C3 passes comfortably (Dirichlet is a mild perturbation); it does not show the score is valid, only stable.
- The naive baseline's "bleached" contamination (1.7% in some seeds) is real but small.

## 7. Recommendations, ranked by honesty

1. **Report C1, C2 and C4 as failed as pre-registered.** Do not edit the thresholds or the criteria text. Add the diagnostics above as supporting evidence, not as replacements.
2. **Fix the instruments, not the thresholds, and re-evaluate on fresh seeds only (for example 101-120), reporting the original result alongside.**
   - Recovery: allow classification from `new_workflow_trial` rate (with a minimum number of AI-reported entries) when no episode exists; use failure-log and `median_days` as supporting evidence when episodes exist.
   - Resistance: remove or redesign the hold test (task-adjusted gap, or assessment-only); lower the evidence floor with an exact binomial test.
   - Avoidance: replace the point thresholds with an exact/beta-binomial test of foundational vs other AI-free share and a minimum n of about 6; also decide explicitly whether ban-district avoiders are "Avoidance" in the truth label (the rule and the truth disagree).
   - Bleached: use the student-involved share among AI entries (`r_hat`) as the proxy for `r`, and keep the `uc_shrunk <= -0.4` rule.
   - Resilience score: adjust U for district pressure, grade, subject and IEP before comparing classrooms; state that W (and probably S) are not latent-resilience measures, or drop them from any claim that the score tracks theta.
3. **Fix the generator/criteria specification only where it is a defined flaw, and label it a new version.** Make S identifiable (more within-classroom pressure variation) or stop expecting it to track theta; remove the near-collinearity of time and delta if a time-only baseline test is meant to be informative; decide the Avoidance truth in ban districts; consider giving every classroom enough episodes/assessments to be identifiable.
4. **Make C4 like-for-like.** Add the constrained-vs-constrained comparison and a many-seed sign test (for example the 20-seed result, 16/20 vs unconstrained naive) as a documented secondary criterion in addition to the original 4-of-5 rule, not instead of it.
5. **Do not over-read single seeds.** Report seed-level variability (the 5 seeds sit below the held-out averages on C1 and C5) and sparse-data failure cases such as seed 117.

## 8. Items needing no change

Determinism, leakage, representation check, shrinkage arithmetic, K and the null checks are sound. C3 passes and the null does not invent structure (flag rates 0-0.036).
