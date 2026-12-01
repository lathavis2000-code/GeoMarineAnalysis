# 11 PRE-REGISTRATION V4: practice portfolio (written BEFORE any v4 portfolio code existed)

SYNTHETIC DATA. Research prototype, not validated. No real student data. No claim about real-world AI effects on learning. Ideas are borrowed from a coral-reef conservation-planning preprint (Zawada et al., EcoEvoRxiv: per-ecoregion integer linear program with a fixed 30% budget; blended value; spatial cohesion; life-history representation with square-root diminishing returns; risk penalty from ensemble uncertainty; skill-gating against a mean-only null; spatiotemporal blocked holdouts). **Nothing here replicates that paper**; only the planning ideas are reused, translated to a different problem with different data.

Timestamp: 2026-12-01T01:55Z. Code fingerprint at registration: sha256 over all `src/**/*.py` (sorted, contents concatenated) begins `a9420d7c7313f320`, identical to the v3 hand-off value: no `src/` file has changed since v3 and no v4 module exists. The only new file before this document is the diagnostic script `scripts/v4_diagnostic.py` (outside `src/`, section 1) and its output `results_v4/diagnostic_prior_seeds.json`. `synth_ext.py`, `synth.py`, `portfolio_real.py`, `portfolio_ext.py`, `prioritize.py`, `baselines.py`, `evaluate.py` and every existing threshold are not to be edited, so all earlier seeds stay byte-identical.

## 0. Question

v3 (docs/10, results docs/10c) gave every practice cell both axes (minutes and understanding) and still failed the portfolio: paired oracle-Jaccard gain +0.012 (CI -0.039..+0.062, 3/5 seeds), status DROP; absolute oracle Jaccard 0.380 against the original C4 threshold 0.50. **Question: can a different portfolio method, using the same observable columns, recover materially more of the oracle ROI portfolio, and abstain where the data cannot tell?** This is a test of a method against a generator we wrote, on that generator's own truth definition. A gain would be "conditional on our generator"; no gain is evidence about the limits of the 11+7-column export under these data volumes.

## 1. Diagnosis of the v3 failure (existing seeds only)

Diagnostic script `scripts/v4_diagnostic.py` (run once; output `results_v4/diagnostic_prior_seeds.json`) uses ONLY previously exposed worlds: v3 evaluation seeds 4101-4105 and v3 dev seeds 9101-9103, primary reporting cell (the portfolio does not read chips, so all cells give the same portfolio). It refuses seeds 5100-5199. It does not touch the v4 development seeds (9201-9203) or the v4 evaluation seeds. All 8 worlds below, means unless stated.

**1a. The v3 result is reproduced.** Oracle Jaccard of the v3 portfolio: 0.375 (range 0.314-0.426; the five v3 evaluation seeds alone: 0.373, 0.405, 0.394, 0.363, 0.363, mean 0.380 as in docs/10c). A random portfolio with the same representation constraint: 0.183. Gain captured (sum true ROI of selected / sum for oracle set): 0.53. 305 of 306 cells are testable (>= 5 AI sessions), so the shortfall is not lack of coverage; the oracle selects an untestable cell in 0.1 of 8 worlds on average.

**1b. What the observable columns can and cannot identify (v3 estimate vs truth, Spearman over testable cells, by side and axis).**

| side / axis | v3 estimator (all sessions listing the purpose) | side-matched sessions only | split-half reliability (classroom halves, Spearman-Brown, side-matched; mean, min over 8 worlds) |
|---|---|---|---|
| teacher cells, minutes | 0.82 | 0.83 | 0.89, 0.84 |
| teacher cells, understanding | 0.12 | 0.18 | 0.31, 0.08 |
| student cells, minutes | 0.20 | 0.31 | 0.21, -0.08 |
| student cells, understanding | 0.44 | 0.44 | 0.57, 0.35 |

The true ROI of a cell is `0.5 z(true_time) + 0.5 z(true_delta)` within side. Half of every cell's oracle ROI is therefore on an axis the log barely identifies: teacher-cell understanding (truth SD 0.10 against session-level noise SD about 0.55 on a latent scale and a 4-category impression) and student-cell minutes (student-only sessions only; bucketed). Teacher minutes and student understanding are identifiable. Reasons beyond sampling noise (v3 estimator): (i) cross-side contamination: a "both" session's minutes come from the teacher purposes and its understanding from the student purposes, yet v3 credits them to every listed purpose of both sides; side-matched attribution raises student-minutes Spearman from 0.20 to 0.31; (ii) multi-purpose sessions average several purposes' effects (v3 credits the full outcome to each); (iii) classroom level (theta) variation is left in the cell means; (iv) shrinkage is toward the global mean, not toward the same purpose's effect in neighbouring strata, although a purpose + grade + subject additive model explains 70% (teacher) and 85% (student) of true-ROI variance (code alone: 63% and 80%).

**1c. Ceilings (all Jaccard against the v3/original oracle: global selection with the stratum/subject/grade representation rules, true ROI, bleached cells excluded).**

| bound | Jaccard | meaning |
|---|---|---|
| v3 as run | 0.375 | |
| random + representation | 0.183 | floor |
| **oracle-with-noise from measured reliabilities** | **0.47 (worlds 0.42-0.53)** | est = rho z_true + noise, rho = sqrt(split-half reliability) per side x axis, selection with the v3 rules. A per-cell reader cannot exceed this on average. **This is the stated noise ceiling.** |
| same, per-stratum design (5/6 per stratum) | 0.45 | simulation of the v4 selection structure under the same noise (8 worlds, 40 draws each) |
| same, global K=92 with per-stratum bounds 3..8 | 0.48 | |
| teacher and student minutes perfectly observed, understanding as measured | 0.60 | what better time data alone would buy |
| selection by an additive code + grade + subject fit of true ROI (no cell residual) | 0.59 | structure-only reader with perfect knowledge of main effects |
| all axes at correlation 0.9 | 0.67 | |
| independent sampling noise from actual cell n (optimistic; ignores contamination and classroom clustering) | 0.655 | loose upper bound |
| per-stratum oracle (top 5-6 per stratum by truth) vs global oracle | 0.73 | **structural cap of a strict per-stratum budget against the global oracle** |

Reading: v3 sits about 0.095 below the per-cell-reader noise ceiling and about 0.12-0.15 above random-with-constraints headroom. The original C4 target (0.50) is **above** the per-cell-reader ceiling (0.47) and above the strict per-stratum design ceiling (0.45). It can be reached only by a method that borrows strength across cells (pooling across strata for the same purpose, classroom adjustment, side-matched attribution) so that its effective reliability exceeds the split-half reliability of raw cell means, and only if the structure explains most of the oracle (section 1b iv says up to 0.59 for a structure-only reader).

**1d. Verdict of the diagnosis.** The v3 failure is not a coverage failure and is not mainly random sampling error in the usual sense. It is (a) a half-unidentifiable target (two of four side x axis combinations have reliability <= 0.3), (b) an estimator that mixes sides and purposes and does not pool, and (c) an evaluation oracle that is global while the selection rule has no explicit stratum structure. A well-built estimator can plausibly raise Jaccard from 0.38 into the 0.42-0.50 range; reaching 0.50 is possible only if pooling beats the reliability ceiling. **The portfolio may be partly unfixable**: the unidentifiable half of the target (teacher-cell understanding and student-cell minutes) comes from effect sizes our generator invented (`T_DELTA`, `S_TIME`; docs/10 section 7), and for real data nobody knows whether such effects exist or whether teachers can report them.

## 2. Fixed design

**Evaluation data (new, never generated for analysis or analysed):** structured seeds 5101, 5102, 5103, 5104, 5105; null seed 5199. **Development / smoke seeds (not evaluation):** 9201, 9202, 9203 and null 9299. All previous seeds (v1, v2, v3 including 4101-4105, 4199, 9101-9103, 9199) are used only in section 1. The generator is `synth_ext.generate_world` unchanged; the portfolio is computed on the primary extended view (chip rate 0.5, wrong rate 0.10; the portfolio reads no chip, so the choice is immaterial). Truth files are written with the data but are read only by the evaluation module after selection.

**Same-world pairing.** On each seed, one dataset, five selectors with the same K = ceil(0.30 * 306) = 92 and the same bleached rule: (1) **v4** (section 3); (2) **v3** (`portfolio_ext.practice_table_ext` + `select_portfolio`, unchanged); (3) **random** (200 uniform draws from the testable, non-bleached pool with the stratum/subject/grade representation rules, `baselines.random_masks`, constrained); (4) **naive time-only** (top K by raw mean minutes, unconstrained, `baselines`); plus diagnostic variants (section 6).

**Truth and oracle (unchanged from v3).** `truth_practices.csv` both-axis `true_roi`, `true_bleached`; oracle = `select_portfolio(true_roi)` over non-bleached cells with the v3 representation rules (global K). Diagnostic second oracle: the per-stratum oracle (top 5, plus two 6th slots by truth), reported because a per-stratum design cannot match the global oracle exactly (cap 0.73, section 1c).

## 3. The v4 method (new modules only; `portfolio_v4.py` and companions)

All constants below are fixed now. Constants may be changed only after the dev-seed smoke on 9201-9203 and only if listed in `docs/11b_V4_BUILD_NOTES.md` before the evaluation is run (same rule as docs/10b); any other change needs new seeds and a new registration.

**3.0 Strata and budget.** Stratum = subject x grade band (9 x 2 = 18). Each stratum holds the 17 purpose cells (8 teacher, 9 student). Fixed budget per stratum b_s = floor(0.30 * 17) = 5, and the 2 remaining slots of K = 92 go to the two strata with the largest marginal objective of a 6th practice (ties by stratum order). A stratum with fewer eligible cells than its budget selects all eligible and is reported **"not enough evidence"** for the unspent slots; the budget is NOT re-allocated to other strata (primary). The portfolio can therefore hold fewer than 92 cells.

**3.1 Observations and attribution.** Each AI session lists teacher codes T and student codes S ("other" ignored). A session contributes to a side's model only where the outcome belongs to that side by field semantics: **teacher minutes** from `teacher` and `both` sessions (teacher codes); **student minutes** from `students`-only sessions (student codes); **student understanding** from `students` and `both` sessions (student codes); **teacher understanding** from `teacher`-only sessions (teacher codes). Within a session each listed code of the model's side gets weight 1/|codes of that side| (equal attribution). Minutes enter as log(minutes); understanding as the loader's `und_score`. (Semantics-based, not generator-based; the diagnostic in 1b shows the contamination this removes.)

**3.2 Estimator, one model per (side x axis), four in all.** Ridge regression with classroom fixed effects (within-classroom demeaning of y and of the code-share columns, so classroom level and the classroom's theta drop out): coefficient blocks `mu_k` (purpose), `gamma_{k,grade}`, `beta_{k,subject}`, `delta_{k,stratum}`; a cell's axis value is `mu_k + gamma + beta + delta`. Penalties are fixed ratios (purpose : grade : subject : stratum = 1 : 3 : 8 : 20) times one multiplier chosen from {0.1, 0.3, 1, 3, 10} (per model) by 5-fold classroom-blocked cross-validation on held-out session MSE (folds stratified by stratum; deterministic assignment). This is partial pooling toward the same purpose in neighbouring strata, replacing v3's shrinkage toward the global mean.

**3.3 Common footing (explicit).** There is no natural exchange rate between minutes and an understanding impression. Both are put in units of **between-practice standard deviations within side**: z_a(cell) = (v_a - mean) / SD of the axis values over testable cells of that side, then multiplied by `w_a = sqrt(rel_a)`, the square root of the classroom-blocked split-half reliability (3.4) of that axis's cell values, so that z_a w_a is the best linear predictor of the true z on that axis (a noisy axis counts for less, not equally). Value `v = 0.5 w_time z_time + 0.5 w_und z_und`. Why: (i) the evaluation oracle and every prior registration define ROI as an equal-weight blend of within-side z scores (docs/01, 05c, 10), so this is the expected oracle ROI given the data; (ii) equal weights express no preference between saving minutes and building understanding, which only a school can set; (iii) the 0.7/0.3 present/future blend of the paper has no analogue here (no future data), so it is dropped, not mapped. Sensitivity (descriptive): weights 0.7/0.3 and 0.3/0.7 on time/understanding. **This choice is circular with the generator's truth definition**; with a different value judgement the oracle would differ.

**3.4 Skill / identifiability gating (two levels).**
- *Axis level (paper-style skill gate).* Repeat R = 6 random classroom splits (stratified by stratum, 4 + 4 classrooms per stratum); fit each model on both halves; skill_a = mean over splits of the squared Pearson correlation between the two halves' cell values over cells testable in both, i.e. the share of variance in one half's cell values that the other half predicts, against a mean-only null of 0. An axis is **used only if skill_a >= 0.10** (the paper's 10% margin, kept); otherwise its weight is 0 and the output says "not enough evidence on this axis". `rel_a` = Spearman-Brown correction of the mean correlation, clipped to [0, 1]. This measures reproducibility across disjoint classrooms, not validity (a reproducible confound would pass).
- *Practice level (permutation gate).* P = 100 null worlds: outcomes shuffled among sessions of the same classroom and the same session type (breaks the purpose-to-outcome link, keeps classroom effects, session mix and missingness), models refit with the same penalties, values computed with the same z constants and weights. Null distribution pooled per side. A practice is **eligible only if its risk-adjusted value u (3.5) exceeds the 95th percentile of the pooled null of its side**, i.e. it beats the null by its own sampling risk. Ineligible practices are labelled "not enough evidence".

**3.5 Uncertainty (risk term).** Cluster bootstrap over classrooms, B = 100 (resample classrooms with replacement, refit with the same penalties and z constants). `sd_b(v)` is the bootstrap SD of a cell's value; **risk-adjusted value u = v - 0.5 sd_b(v)** (kappa = 0.5, a moderately risk-averse lower-confidence bound; sensitivity kappa = 0 and 1 descriptive). This replaces the paper's ensemble-uncertainty penalty; the paper's "projected decline" term has no analogue (the generator has no drift) and is dropped.

**3.6 Exclusions.** Excluded from the portfolio: (i) v3 **bleached** cells (`practice_table_ext.bleached`: student cell, use share >= 0.30, shrunk understanding contrast <= -0.25; rule and thresholds unchanged); (ii) **watch** cells: student cells with bootstrap probability >= 0.80 that the student-understanding axis value is <= -0.25 (class-relative understanding units), whether or not use is high. Both lists are written for PD review, not bans.

**3.7 Per-stratum integer linear program (scipy.optimize.milp, HiGHS; no Gurobi).** For each stratum, binary x_i over its eligible cells maximising
`sum_i u_i x_i + gamma_rep * sum_f sum_j (sqrt(j) - sqrt(j-1)) y_{f,j}`
subject to `sum_i x_i <= b_s`, `sum_j y_{f,j} <= sum_{i in f} x_i`, `x, y` binary. f ranges over six **purpose families** fixed from code meaning, not data: teacher {plan, materials, differentiate}, {feedback, grading}, {comms, admin, learning}; student {explain, steps, study}, {draft, proofread, translate, copied}, {brainstorm, feedback}. The y variables linearise sqrt diminishing returns of the number of selected practices per family (each further practice in a family earns less), as the paper does for life-history representation. `gamma_rep = 0.10` (in value units; breaks near-ties toward diversity). Deterministic tie-break by cell index. The ILP is solved per stratum; the 6th-slot allocation uses one extra solve per stratum.

**3.8 Cohesion: dropped, with reasons.** The paper's cohesion rewards selecting spatially adjacent reefs (distance-decay kNN). The only concrete analogue here would be a bonus for choosing the same purpose in both grade bands of a subject (shared PD). It is dropped because: (i) the generator has no cross-practice dependence for it to detect, so any gain or loss would be an artefact of an assumed relatedness; (ii) it is a delivery-cost preference (a policy choice), not an estimate of value; (iii) it opposes the representation goal and would couple the otherwise separable per-stratum programs; (iv) the statistically useful form of "relatedness" (same purpose in neighbouring strata) is already used as partial pooling in 3.2.

## 4. Blocked validation (classrooms, not sessions)

R = 6 random classroom splits per dataset, stratified by stratum (4 + 4 per stratum, seeded). Hyper-parameters (penalty multipliers) are chosen once on the full dataset by classroom-blocked CV and reused (disclosed small leakage; no truth involved). Per split, every selector is run on half A (bootstrap B = 30 and permutations P = 20 inside a split):
- **Selection stability (split-half Jaccard):** Jaccard of the portfolio chosen on half A and on half B, mean over splits (both empty counts as 0 and is reported). The v3 split-half in docs/10c uses week parity of the same classrooms; the classroom-blocked version here is stricter, so v3 is recomputed on the same splits (paired).
- **Held-out-classroom ROI:** portfolios chosen on A are scored on B with a common, truth-free ruler: side-matched shrunk cell means in B (k = 5), z within side over B-testable cells (n >= 3), ROI_B = 0.5 z_time + 0.5 z_und; value = mean ROI_B over the selected cells testable in B. Same ruler for every selector, A-selection and B-measurement independent (no winner's-curse). Unit: SD of B's practice distribution. Truth version (mean true ROI of the A-selected set) reported as a diagnostic.

## 5. Criteria (fixed now; applied once, on seeds 5101-5105 and 5199)

Per structured seed i, d_i = v4 minus v3 on the same dataset. t-interval over the 5 seeds (df = 4, t = 2.776, mean +/- 2.776 sd / sqrt(5)), descriptive (5 worlds). Per-seed values, signs and CIs reported.

**Primary metrics and pass margins (CI lower bound > 0 and mean margin):**
- **Q1 oracle Jaccard** (global oracle): mean d >= +0.05.
- **Q2 captured-ROI fraction** = sum true ROI of selected / sum true ROI of the oracle's K cells (under-selection is penalised): mean d >= +0.05.
- **Q3 held-out-classroom ROI** (section 4, ruler SD units): mean d >= +0.05.
- **Q4 selection stability** (classroom split-half Jaccard): mean d >= +0.03.

**Absolute and baseline checks:**
- **B1** v4 oracle Jaccard and captured-ROI fraction above the 95th percentile of the constrained random draws on 5/5 seeds.
- **B2** v4 captured-ROI fraction above naive time-only on >= 4/5 seeds.
- **B3** truly bleached cells in the v4 portfolio <= 0.05 (fraction of selected).
- **A1** mean oracle Jaccard >= 0.50 (original C4, threshold unchanged; note it exceeds the stated noise ceiling for per-cell readers, section 1c).
- Filled share (selected / 92), number of "not enough evidence" strata, oracle-cells wrongly excluded by the watch rule, ILP solve time: reported without verdict.

**Null seed 5199 (v4):**
- **N1 false-select rate** = selected cells / 306 <= 0.05 (v3, random and naive select 0.30 by construction).
- **N2** classroom split-half selection Jaccard <= 0.30 (empty selections count as 0).
- N3 (descriptive): number of axes passing the skill gate; watch/bleached flags.

**Decision rules (applied to the single run):**
- **DROP:** Q1 fails, OR N1 fails, OR B1 fails. (v4 then offers no demonstrated advance over v3, which is itself DROP; the portfolio component stays DROP and further work needs new data or a different target, not new rules on these columns.)
- **KEEP-EXPERIMENTAL:** not DROP, but any of Q2, Q3, Q4, B2, B3, N2 fails, OR A1 fails (mean oracle Jaccard < 0.50).
- **ADOPT-CONDITIONAL:** none of the above fails (Q1-Q4, B1-B3, A1, N1, N2 all pass). Always "conditional on the generator".
Per component the report states, in the same table, the headroom captured: (v4 - v3) / (noise ceiling 0.47 - v3), with the ceiling labelled as an estimate from prior worlds.
No threshold, seed, rule or constant is changed after seeing results on 5101-5105 / 5199.

## 6. Descriptive variants (no verdict, same run)

v4 without the risk term (kappa 0); v4 without the permutation gate; v4 with gamma_rep 0; v4-flex (single MILP over all strata, K = 92, per-stratum bounds 3..8); v4 with 0.7/0.3 and 0.3/0.7 axis blend; v3 portfolio scored with the per-stratum oracle; each against the global and the per-stratum oracle. Not corrected for multiplicity.

## 7. Known limitations recorded in advance

1. **Circularity.** The same author wrote the generator and the method. The truth ROI definition, the equal-weight z blend, the log-minutes and equal-attribution assumptions and the purpose families all follow the generator's mechanics, so gains are conditional on this generator and say nothing about real classrooms.
2. **Half the target is invented.** Teacher-cell understanding and student-cell minutes effects come from made-up parameters (`T_DELTA`, `S_TIME`); an honest result there is "the data cannot tell", which the gates are designed to say.
3. **Five worlds, one null.** t-intervals over 5 seeds are descriptive; the null false-select rate rests on one null world.
4. **Reproducibility is not validity.** The skill gate and the reliability weights measure agreement across classroom halves; a stable confound would pass them.
5. **Per-stratum budgets** cap Jaccard against the global oracle at about 0.73 even with perfect knowledge (1c); this is a design cost accepted for fidelity to the per-ecoregion ILP and for guaranteed stratum coverage. The flexible variant in section 6 shows its size.
6. **Dev-seed smoke** may lead to constant changes (listed in 11b before evaluation). The dev worlds are then used up for tuning.
7. Small-sample hyper-parameter selection (penalty multipliers) uses the full dataset's sessions in CV without truth; the split-based metrics reuse the chosen multipliers.
8. The ethics and privacy review in docs/08 still applies before any real use; a portfolio that tells schools which practices to scale is a consequential output.
