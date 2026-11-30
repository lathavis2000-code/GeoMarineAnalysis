# 01 DESIGN: AI ResilientClassLog

SYNTHETIC DATA. Research prototype, not validated. No real student data. No claim about real-world AI effects on learning.

Because the generator encodes our assumptions, any "finding" only shows that the pipeline recovers structure we planted. It says nothing about real classrooms. Success below means "recovers planted structure and does not hallucinate structure under a null", nothing more.

## 1. Data schema (the "AI Class Log")

One row = one logged class period/task. Teacher-side, private. File: `data/<dataset>/ai_class_log.csv`.

| column | type | notes |
|---|---|---|
| log_id | int | unique |
| classroom_id | str | one teacher/class; unit of resilience scoring |
| district_id | str | unit of policy/pressure |
| week | int 1..36 | school week |
| grade_band | K-2, 3-5, 6-8, 9-12 | fixed per classroom |
| subject | math, ELA, science, social_studies, arts, SPED_inclusion, CTE | fixed per classroom |
| class_size | int | |
| iep_share | float 0..1 | share of students with IEP / inclusion |
| ai_user | none, teacher, student, both | AS REPORTED (can be under-reported in ban districts) |
| task_type | lesson_prep, differentiation, practice_generation, brainstorming, feedback, assessment, foundational_skill_work | |
| time_saved_min | float >= 0, may be NaN | teacher minutes saved |
| understanding | int 1..5, may be NaN | perceived student understanding |
| understanding_change | int -2..+2, may be NaN | perceived change vs baseline (own pre-AI norm) |
| district_policy | ban, neutral, mandate | |
| testing_pressure, prep_deficit, device_access | int 1..5 | systemic pressures; vary by week |
| assessment_mode | traditional, redesigned, NaN | only on assessment tasks |
| bad_episode | bool | an AI tool episode that visibly hurt learning |
| failure_logged | bool | on episodes: teacher wrote up what failed |
| days_to_recover | float, NaN | on episodes: days until class back to norm (back-filled; ~20% missing) |
| new_workflow_trial | bool | teacher tried a new AI workflow this entry |
| data_origin | "SYNTHETIC" | constant, in every file |

Ground truth is written to SEPARATE files never read by the pipeline except `evaluate.py`: `truth_classrooms.csv` (avoid/resist/recover flags, latent resilience `theta`), `truth_practices.csv` (per task x subject x grade cell: true time, true understanding delta, true student-AI rate, true ROI, true bleached), `meta.json`.

## 2. Generative model (seeded; planted ground truth)

Everything uses `numpy.random.default_rng(seed)`. Several seeds (11,22,33,44,55) plus one NULL dataset (seed 99).

**Classrooms** (default 140, balanced: 5 per subject x grade-band stratum). Districts (14): policy ~ {ban .25, neutral .45, mandate .30}; base testing pressure 1-5; base prep deficit = testing +/-1; device access 1-5.

**Planted archetypes** (independent Bernoulli .22 each, so overlaps occur): `avoid`, `resist`, `recover`. Latent resilience `theta = clip(0.35 + .12*avoid + .15*resist + .15*recover + N(0,.12), .02, .98)`.

**Practice cells** (7 tasks x 7 subjects x 4 grades = 196). True parameters when AI is used: `true_time = BASE_TIME[task]*GRADE_TIME[grade]*SUBJ_TIME[subject]*exp(N(0,.25))`; `true_delta = BASE_DELTA[task] + GRADE_DELTA[grade] + subject offset + N(0,.12)` (understanding shift in latent units); `r` = P(student involved | AI used), by grade (.15,.35,.55,.65). Planted harm: foundational_skill_work x {K-2,3-5,6-8}; assessment x {ELA, social_studies} x 9-12; practice_generation x math x 3-5 get `true_delta = -0.6`, `r = .9`. Truth "bleached" = `true_delta <= -0.2 and r >= 0.5` (naturally also catches e.g. 9-12 foundational). `true_roi = 0.5*z(true_time) + 0.5*z(true_delta)` over all cells.

**Entry process** (36 weeks x 2 slots per classroom). Logging probability `p_log = clip(.78 - .09*(testing-1) - .05*(prep-1), .2, .9)`, times .7 in testing-season weeks (10-12, 24-26): high-pressure districts log less (MNAR confounder; they also have lower understanding). Task drawn from grade/subject/archetype-weighted probabilities (avoid: foundational x2; resist: assessment x2). AI use probability per classroom (~N(.6,.15)) x policy multiplier (ban .45, neutral 1, mandate 1.25) x device factor; avoid classrooms use AI on only 8% of foundational entries. AI use is student-involved with prob `r`. **Misreporting confounder:** in ban districts 30% of true AI use is logged as `none`.
- time saved: `none` ~ max(0,N(0,2)); teacher/both ~ `true_time*lognormal(0,.35)`; student-only 30% of that.
- understanding delta applied: none 0 (foundational AI-free +.05); teacher .4*true_delta; student/both true_delta; negative deltas are zeroed on **redesigned** assessments (planted Resistance).
- latent understanding: `2.2 + 2.0*theta + grade/subject offsets - .5*iep_share + 1.5*delta - .35*(pressure-3)*(1.2-theta) - episode_penalty + N(0,.55)`, rounded and clipped 1..5. Low-theta classrooms are more pressure-sensitive (planted stability signal).
- `understanding_change = round(clip(2*delta + N(0,.6) - episode, -2, 2))`.
- Bad episodes on AI-using entries with p = `.10*(1.3-theta)`; recovery days lognormal, median 5 (recover) vs 15 (else), scaled by theta; failure logged w.p. .85 (recover) vs .25; new workflow trial w.p. .35 on AI entries (recover) vs .06. Episodes depress later entries linearly over the recovery window.
- assessment_mode redesigned w.p. .85 (resist) vs .10.
- Missingness (rising with testing pressure): understanding .04+.02*(t-1), understanding_change .06+.02*(t-1), time_saved .04+.01*(t-1).

**NULL dataset**: all archetype flags False, `theta ~ N(.45,.15)`, practice cells identical (true_time const, true_delta 0, r .35), no planted bleached. Same noise, missingness, confounders. Used to check the pipeline does not invent structure.

## 3. ARR classification rules (classroom level, from observables only)

Multi-label (a classroom may be A, R, Rec, several, or none). Parameters in `ARRParams`; all adjustable.
- **Avoidance (refugia):** n_foundational >= 4; `A_score` = share of foundational entries that are AI-free AND consistent (ai_user none and time_saved < 10 min, so suspected unreported use does not count); `contrast = A_score - share_none_elsewhere`. Rule: `A_score >= .70 and contrast >= .30 and policy != ban`. Rationale: AI-free work forced by a ban is not deliberate; contrast requires foundational work to be *more* AI-free than the classroom's other work. Known limit: ban-district avoiders are missed by design.
- **Resistance:** n_assessment >= 4; `redesign_share` of assessments `redesigned`; learning holds with student AI: if >= 5 student-involved entries, `understanding(student AI) - understanding(other) >= -0.30`. Rule: `redesign_share >= .60 and holds`. Teacher-side AI prep is reported as a feature, not used in the v1 rule (limitation).
- **Recovery:** >= 1 bad episode; `failure_log_rate >= .60`; `trial_rate` (trials per AI-reported entry) `>= .20`; median observed days_to_recover `<= 10` when observed.
- Primary label = satisfied rule with largest margin (score/threshold); else `none`.

## 4. Resilience score (classroom level, 0-100)

`Score = 100 * (wU*U + wS*S + wW*W + wR*R)`, each component in [0,1].

| comp | definition | default weight | rationale |
|---|---|---|---|
| U understanding level | `(mean understanding - 1)/4`, shrunk to grand mean with 5 pseudo-entries | **0.35** | the outcome we ultimately care about; largest weight |
| S stability under pressure | `1 - (0.5*clip(sd/1.2) + 0.5*clip(max(0,-slope vs pressure index)/0.5))`; slope needs >= 8 entries, else sd only | **0.25** | holds up when testing/prep pressure rises |
| W workload sustainability | `0.5*clip(mean time saved/20) + 0.5*(1 - (mean prep deficit-1)/4)` | **0.20** | a practice that burns teachers out is not resilient |
| R recovery speed | per episode `0.5^(days/7)` (half-life 7 d); shrunk to cohort mean with 1 pseudo-episode; no episodes -> cohort mean | **0.20** | recovery after a bad-tool episode |

Weights are assumptions, not estimates; they sum to 1. **Sensitivity analysis:** (a) 1000 Dirichlet draws around the weights (concentration 50): Spearman vs baseline ranking, top-30% Jaccard, per-classroom top-30% selection frequency; (b) leave-one-component-out and +/-50% one-at-a-time; (c) recovery half-life 3.5 / 7 / 14 days.

## 5. 30x30 portfolio selection

Unit = practice cell (task x subject x grade). K = ceil(0.30 * 196) = 59.
- Per-cell metrics from AI-using entries: mean time saved, mean understanding_change, both shrunk toward the global mean with k=5 pseudo-entries (empirical Bayes). `ai_use_share` = student-involved share of all entries in the cell.
- `roi = 0.5*z(time_shrunk) + 0.5*z(understanding_shrunk)` (z over cells). Pareto front also flagged.
- **Eligible** = >= 5 AI-using entries and not bleached.
- **Bleached-zone rule:** `ai_use_share >= max(.20, 65th percentile of cells)` AND `understanding_shrunk <= -0.4` -> flagged for targeted professional development (PD), not bans; excluded from the portfolio.
- **Representation constraint (greedy):** (1) best eligible cell in every subject x grade stratum; (2) per-subject and per-grade deficits filled up to `ceil(0.5 * 0.30 * group size)` (5 per subject, 8 per grade band); (3) remaining slots by global ROI rank. Verified by `check_representation`.

## 6. Fair baselines (same K, same data)

1. random top-30% from the same eligible pool (1000 draws);
2. random with the same representation constraint (isolates scoring from constraint);
3. naive time-only: raw mean time saved, top K, unconstrained (the brief's baseline);
4. time-only with the representation constraint (fair counterpart);
5. understanding-only, unconstrained;
6. pipeline without representation constraint (ablation).

## 7. Success criteria (fixed BEFORE coding; evaluated on seeds 11,22,33,44,55 and the null)

Truth-based metrics come only from `evaluate.py`. Failures are reported, thresholds are not loosened after seeing results.

- **C1 ARR recovery:** macro-F1 over {A,R,Rec} >= 0.70 averaged over seeds, and each label F1 >= 0.60 averaged.
- **C2 Resilience:** Spearman(score, theta) >= 0.60 in every seed; precision of the top-30% classroom set vs true top-30% by theta >= 0.50 on average.
- **C3 Sensitivity:** median Spearman vs baseline under Dirichlet weights >= 0.90 and median top-30% Jaccard >= 0.70.
- **C4 Portfolio:** representation satisfied in 100% of seeds; gain captured (`mean true_roi of selected / mean true_roi of oracle-constrained portfolio`) >= 0.60 per seed; pipeline > naive time-only in >= 4 of 5 seeds and above the 95th percentile of random draws in 5 of 5; Jaccard with oracle >= 0.50 on average; pipeline portfolio contains <= 5% truly-bleached cells.
- **C5 Bleached zone:** precision >= 0.60 and recall >= 0.60 against truth bleached cells (among testable cells, >= 5 AI entries), averaged over seeds.
- **C6 Null:** per-label ARR flag rate <= 0.10; flagged bleached cells <= 5% of cells; split-half (odd vs even weeks) portfolio Jaccard <= 0.30 (random expectation about 0.18), while structured seeds have split-half Jaccard >= 0.40.
- **C7 Engineering:** pytest passes; every report, figure and CSV README carries the disclaimer.

Expected honest failures to watch: ban-district avoiders (missed by design), classrooms with zero logged episodes, sparse cells in high-pressure districts, and time-only baseline being decent because ROI weights time at 0.5.
