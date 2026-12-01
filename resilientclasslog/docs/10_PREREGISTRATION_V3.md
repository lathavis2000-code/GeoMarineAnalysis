# 10 PRE-REGISTRATION V3 (written BEFORE any v3 generator or rule code existed)

SYNTHETIC DATA. Research prototype, not validated. No real student data. No claim about real-world AI effects on learning.

Timestamp: 2026-12-01T01:10Z. Code fingerprint at registration: sha256 over all `src/**/*.py` (sorted, contents concatenated) begins `8fcf08fa506f3787`. No v3 module exists yet. `seed 3101` regenerated with the unchanged `synth.py` is byte-identical to `data_v2/seed_3101/ai_class_log.csv` (checked); the v2 generator is not to be edited.

## 0. Question

The proposed v2 app (docs/08) adds fields the 11-column export lacks: `arr_tags` chips (`ai_free_by_design`, `redesigned_assessment`, `tried_new_workflow`), `concern_resolved` (yes/no after a concern), `tool_problem`, `task_type`, `assessment_mode`, several sessions per day, and minutes AND understanding recorded for every AI session. On the 11 columns the pipeline failed (docs/06, v2 CSV-only): ARR macro-F1 0.331 (target 0.70), C2 min Spearman 0.355 (0.60), C4 oracle overlap 0.439 (0.50). **Do the new fields let the pipeline recover Avoidance / Resistance / Recovery and the resilience score better, on synthetic data, under an assumed teacher reporting model?** This is a test of the pipeline against a generator we wrote. It says nothing about whether real teachers would tick the chips.

## 1. Hypotheses (directional, stated in advance)

- H1 (ARR): extended rules raise mean ARR macro-F1 over the CSV-only rules on the same worlds. Expected mechanism: avoidance from `ai_free_by_design`, resistance from redesigned assessments, recovery from `tried_new_workflow` and `concern_resolved`.
- H2 (resilience): the composite score tracks theta better because understanding is available for every AI session, minutes for every AI session, and recovery R uses `concern_resolved`. Expected: modest gain; W and S stay weak.
- H3 (portfolio): scoring every cell on both axes (minutes and understanding) improves overlap with the oracle both-axis portfolio.
- H4 (dependence): any gain shrinks as the chip reporting rate falls and as wrong tags rise; at 0% reporting (chips absent) the gain from the non-chip fields alone is small.
- H0: no gain. Recorded expectation: H1 supported at rate >= 0.5, H2 weak or unsupported, H3 supported only against the both-axis oracle, and C1/C2/C4 still not all reaching the original thresholds. If the result differs, that is the result.

## 2. Fixed design

**Evaluation data (fresh, never generated or analysed before):** structured seeds 4101, 4102, 4103, 4104, 4105; null 4199. Development/smoke seeds (NOT evaluation seeds): 9101, 9102, 9103 and null 9199. The v1 seeds (11-55, 99, 101-320), v2 seeds (3101-3105, 3199, 9001-9003, 9098, 9099) are not used.

**Same-world pairing.** For each seed one latent world is generated (classroom types, theta, sessions, true events). The reporting layer (what the teacher ticks) is a separate, seeded stage, so the world is identical across all grid cells and across the two pipelines. Two views of the same world are written:
- **CSV-only view** (`data_v3/core/seed_<n>/`): exactly what the v2 app's core 11-column export writes: first session per class and date only, minutes blank without teacher use, understanding blank without student use. The EXISTING pipeline (`pipeline_real`, `arr_real`, `resilience_real`, `portfolio_real`, `ARRParamsReal`/`ResParamsReal`/`PrioParamsReal` unchanged) is run on it. It is the comparator and is byte-identical across grid cells.
- **Extended view** (`data_v3/<grid cell>/seed_<n>/ai_class_log_extended.csv`): the extended export (11 + 7 columns), all sessions, minutes and understanding for every AI session. The NEW extended rules are run on it.

**Primary comparison:** extended rules (extended view) vs existing rules (CSV-only view), same seeds, CSV file only (no context file), primary grid cell (section 4). Secondary (no verdict): both with the optional context file.

**Truth.** Per-class truth `avoid/resist/recover/theta/district_policy` as in v2. Per-cell truth: `true_roi` = 0.5 z(true_time) + 0.5 z(true_delta), z within side (teacher/student) among all cells, on BOTH axes for all 306 cells (extended world gives every cell a time and an understanding effect). `true_bleached` as in v2 (student cell, true_delta <= -0.2, true use >= 0.30). The original C4 uses this both-axis truth for BOTH pipelines. A diagnostic single-axis ROI (v2 definition) is also written and reported without pass/fail.

## 3. Criteria

**3a. Original C1-C7, definitions and thresholds unchanged** (docs/01 section 7; `evaluate.seed_criteria / aggregate / null_criteria` reused as is; no threshold touched): C1 mean macro-F1 >= 0.70 and each label F1 >= 0.60; C2 min Spearman(score, theta) >= 0.60 and mean top-30% precision >= 0.50; C3 median Dirichlet Spearman >= 0.90 and Jaccard >= 0.70; C4 representation 5/5, min gain >= 0.60, beat naive time-only >= 4/5, above random p95 5/5, mean oracle Jaccard >= 0.50, truly bleached in portfolio <= 0.05; C5 mean bleached precision and recall >= 0.60; C6 structured split-half >= 0.40, null flag rates <= 0.10, null bleached fraction <= 0.05, null split-half <= 0.30; C7 pytest passes and disclaimers present. They are computed for the extended pipeline and, on the same seeds, for the CSV-only pipeline. SECONDARY S1-S4 (05c) are reported without verdict. Known context: the CSV-only pipeline failed C1, C2, C4(oracle) and null split-half (0.305) on seeds 3101-3105; those v2 facts stand and are not re-labelled.

**3b. Paired-difference criteria (new, labelled P1-P3).** Per structured seed i, d_i = extended minus CSV-only (same seed, same grid cell):
- P1 ARR macro-F1 (mean of avoidance, resistance, recovery F1): mean d >= +0.10 AND lower bound of the two-sided 95% t-interval over the 5 seeds (df = 4, t = 2.776, mean +/- 2.776 sd/sqrt(5)) > 0.
- P2 composite resilience score, Spearman(score, theta): mean d >= +0.05 AND CI lower bound > 0.
- P3 portfolio overlap with the oracle (Jaccard of selected cells, both-axis truth): mean d >= +0.03 AND CI lower bound > 0.
Per-seed values, signs (number of seeds with d > 0) and CIs are reported. The CI is over seeds (worlds) only; with n = 5 it is wide and descriptive, and is not a population claim. Reported without verdict: per-label F1 differences, S2 (Spearman of adjusted understanding), gain captured, bleached precision and recall, ARR flag counts.

**3c. Null-seed false-positive limit (extended pipeline, null 4199 and, per cell, its reporting layer).** Every extended ARR label flag rate <= 0.05 in the primary cell and <= 0.10 in every grid cell; null flagged-bleached fraction <= 0.05; null split-half Jaccard <= 0.30 (original). Breach of the flag-rate limit disqualifies that label's extended rule (it cannot be called ADOPT or KEEP-EXPERIMENTAL regardless of F1).

## 4. Reporting-model assumptions and sensitivity grid

**The generator's model of what teachers report is ASSUMED, not estimated. No real teacher has used the v2 app. Every extended-field result is conditional on this model and is an upper-bound style statement ("if teachers behave like this, the pipeline can do this"), not a forecast.** Assumed and fixed in advance:

- **Tick rate r** (grid): probability that a true event is ticked/answered "yes": chips `ai_free_by_design` (a deliberately AI-free session), `redesigned_assessment` (a session with an assessment of redesigned type), `tried_new_workflow` (a session with a planted novel-purpose exploration), and `tool_problem = yes` (a bad-tool episode, true event on 75% of bad episodes plus 2% background). An unticked event looks identical to no event.
- **Wrong rate w** (grid): each ticked event is replaced by a different chip with probability w (a swap, so a fraction w of event-linked tags is wrong); `assessment_mode` and `concern_resolved` answers are flipped with probability w; additionally each session gets a spurious random chip with probability 0.1 * w * (that class's propensity), so null classrooms can acquire false tags.
- **Chip-use bias:** class tick propensity r_c = clip(r * exp(0.45 z_c - 0.10), 0, 0.99), z_c = 0.6 standardised theta + 0.8 N(0,1) (enthusiastic, higher-theta teachers tag more; unit variance). At r = 0 nobody ticks anything.
- **Missingness (not in the grid):** `task_type` recorded 85% of sessions; `assessment_mode` recorded 85% of recorded assessment sessions; `concern_resolved` answered 80% of eligible good-after-concern sessions; `tool_problem` is "no" 50% and blank 50% when there was no problem; 20% of logged slots have a second same-day session and 4% a third.
- **Label noise in latent events:** a by-design AI-free session also occurs at 4% of non-planted none sessions (background, not tagged by planted avoiders only); 12% of sessions are assessments; 10% of assessments are redesigned for non-resistors vs 80% for resistors; ban-district teachers still log 30% of real AI use as "none" (v2 confounder, never tagged).
- Teacher-only sessions have an understanding impression and student-only sessions have a minutes value generated from small cell effects (assumed). Whether teachers can give those numbers meaningfully is not tested.

**Sensitivity grid (fixed now):** r in {0.2, 0.5, 0.8} x w in {0, 0.10, 0.20}, plus an ablation cell r = 0, w = 0 (chips absent; shows what the non-chip fields alone add). **Primary (confirmatory) cell: r = 0.5, w = 0.10.** All other cells are descriptive sensitivity, not corrected for multiplicity. Reported per cell: P1-P3, C1/C2/C4 values, ARR label F1s, null flag rates; plus the lowest r (at each w) at which P1 holds.

## 5. Drop and verdict rules (applied to the primary cell; sensitivity shown beside it)

Per component (avoidance rule, resistance rule, recovery rule, resilience score, portfolio ROI), status:
- **DROP:** paired difference of the component's metric (label F1 for the three rules; Spearman; oracle Jaccard) has CI lower bound <= 0 or mean d <= 0 in the primary cell, OR the null limit (3c) is breached for it.
- **KEEP-EXPERIMENTAL:** not dropped, but its original threshold is not met (label mean F1 < 0.60; min Spearman < 0.60; oracle Jaccard < 0.50).
- **ADOPT-CONDITIONAL:** not dropped and its original threshold is met in the primary cell (always "conditional on the assumed reporting model").
Overall:
- **V-A Target reached (conditional):** P1-P3 pass and C1, C2, C4 all pass for the extended pipeline.
- **V-B Improves, below target:** P1-P3 pass, but at least one of C1, C2, C4 fails.
- **V-C Partial:** some but not all of P1-P3 pass.
- **V-D No demonstrated gain / drop the extension:** none of P1-P3 passes, or the extended pipeline is worse than CSV-only on mean macro-F1.
Robustness label: **robust** if P1 passes in all grid cells with r >= 0.5; **fragile** if P1 passes only in the (0.8, 0) corner or fewer; otherwise **moderate**. If P1 fails in the best-case cell (r = 0.8, w = 0) the ARR extension is dropped for every assumed reporting level.
No criterion, threshold, rule or parameter is to be changed after seeing results on these seeds. Any change needs new seeds and a new pre-registration.

## 6. Extended rules, frozen before evaluation (implemented in new modules only; existing rules untouched)

- **Avoidance (`arr_ext`)**: tagged share of the class's AI-free sessions (`ai_free_by_design` among ai_use=none) tested one-sided against peers (grade band, plus policy with context): beta-binomial with MAD overdispersion (the `arr_real` machinery), peer share = median, floored at 0.01; needs >= 3 tagged sessions, >= 20 sessions, gap over peers >= 0.10. Combined with the existing none-run permutation test: p = min(1, 2 min(p_tag, p_run)); flag at alpha 0.05.
- **Resistance**: share of sessions that are redesigned assessments (`assessment_mode = redesigned` OR chip `redesigned_assessment`), beta-binomial vs peer median floored at 0.01, >= 3 events, gap >= 0.03; OR the existing teacher-only share test (gap >= 0.15, >= 10 AI sessions); p = min(1, 2 min(.)); AND outcomes stable (hindered share over ALL scored AI sessions not significantly above peers at 0.05; <5 scored counts as stable).
- **Recovery**: Bonferroni over four tests: (1) `tried_new_workflow` rate vs peers (>= 3 events, gap >= 0.05); (2) share of answered concern_resolved that are "yes" vs peers' pooled share (>= 2 answers); (3) after a `tool_problem = yes` session, share followed within 4 later sessions by a good flag or concern_resolved = yes, vs peers (>= 2 problems); (4) the existing concern -> good resolution test (>= 2 concerns). p = min(1, 4 min p). Veto: >= 3 answered concern_resolved with majority "no", or the existing unresolved-concern veto.
- **Resilience score**: same four components and weights (0.35/0.25/0.20/0.20): U and S from the understanding impression of every AI session (teacher or student side), W from minutes of every AI session, R from concern_resolved (yes counts as resolved, no as unresolved; sequence fallback when unanswered).
- **Portfolio**: every cell scored on both axes (shrunk mean minutes, shrunk mean understanding, k = 5), ROI = 0.5 z(time) + 0.5 z(und), same selection, K = 92, same bleached rule (student purposes: r_hat >= 0.30 and shrunk contrast <= -0.25), same baselines.
Parameter values not stated above (e.g. overdispersion floors) are taken from `ARRParamsReal`/`ResParamsReal`/`PrioParamsReal` unchanged. Dev seeds 9101-9103 and 9199 may be used to debug and smoke-test; if any rule constant is changed after looking at dev results it must be listed in `docs/10b_V3_BUILD_NOTES.md` BEFORE the evaluation is run.

## 7. Known limitations recorded in advance

The same author wrote the generator and the rules, so extended rules are matched to the generator's field semantics: this favours the extension. The 5 structured seeds and one null are a small sample. Chips are ticked by teachers whose motives, accuracy and burden are unknown. Understanding remains a teacher impression with four categories. Adding fields adds teacher burden (not modelled; burden would lower r). The ethics and privacy review in docs/08 still applies before any real use.
