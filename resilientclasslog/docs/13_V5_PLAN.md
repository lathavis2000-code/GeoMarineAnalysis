# 13 V5 PLAN: a visual, forecasting AI Class Log

SYNTHETIC DATA. Research prototype, not validated. No real student data. No claim about real-world AI effects on learning. Everything so far (docs/06-12) was tested only on data we generated ourselves.

Read with: `docs/14_V5_DESIGN.md` (screens, charts), `docs/14b_V5_PREREGISTRATION.md` (frozen evaluation, written first). Builds on docs/08 (v2 app, Resilience tab), docs/09 (loader extension), docs/12 (pilot validation plan). Nothing in `src/`, `starter/` or `tests/` is edited by this planning step.

## 1. What v5 is, in one paragraph
A teacher keeps logging as now, plus a few optional one-tap answers. On the device, a small statistical model turns the log into (a) how much AI is used in the teacher's classes, and (b) how well it seems to help, both as pictures. When there is enough data and the model has earned trust on a pre-registered test, the app also draws a forecast with an uncertainty band; otherwise it says "not enough data yet" visually. The forecast predicts what the teacher will report, not what students learn.

## 2. Targets and data definitions
Unit of analysis: **cell** = subject x grade band (as in the app: 9 subjects x {6-8, 9-12}); week index t = whole calendar weeks since the teacher's first log. A teacher has about 2-8 cells.

### 2.1 AI USAGE (two targets)
- **U-A "AI in lessons"**: share of logged sessions in a cell-week with student AI use (ai_use in {students, both}). Observed y_ct = count of such sessions, n_ct = logged sessions (all sessions that week in the cell). Binomial.
- **U-B "heavy use"**: of the student-AI sessions that have an intensity answer, the share answered "most of the lesson". Observed counts m_ct, N_ct. Binomial.
- Descriptive only (charts, not forecast): teacher-only AI share; the mix none / teacher-only / students-little / students-half / students-most (the donut).
- "Usage index" for a one-number headline = P(student AI) x average intensity weight (little 0.15, half 0.5, most 0.85), shown as a percent of lesson time, always with the weights stated in the aria text. This is a convention, not a measurement.

### 2.2 AI EFFECT (two targets, two instruments)
- **E-IMP "how it seemed"**: for each student-AI session with an impression, category in {hindered (got in the way), same (no difference), helped}; "unsure" and blank are excluded (missing at random assumed; noted). Outcome probabilities P(helped), P(same), P(hindered) per cell-week and per dose. Summary: net N = P(helped) - P(hindered), in [-1, 1].
- **E-RES "result vs usual"**: for sessions whose task type is quiz, project or assessment, the teacher's one-tap comparison of the result with that class's usual: {worse, same, better}. It exists for AI-free sessions too, which gives a dose-zero anchor (the only way a dose-response can include "no AI"). A second tap records the basis: "vs my usual" or "vs an AI-free run". Probabilities P(better), P(same), P(worse); contrast Delta = (P(better) - P(worse)) at AI dose minus the same at dose 0, with its uncertainty.
- **Dose** x (how much of the lesson students used AI): little 0.15, half 0.5, most 0.85; AI-free 0 (E-RES only). The numbers are midpoints of intended meanings ("a little (under a quarter)", "about half", "most of it"), not measurements.
- Why two instruments: impressions are cheap but biased (docs/12 section 7); a result chip is closer to an outcome but still self-reported and sparser. The design keeps them on separate charts and never averages them.

### 2.3 Data size the model must handle
On the device: one teacher, <= 8 cells, <= 52 weeks, <= about 2,500 sessions per year; the model reads aggregated rows (cell, week, dose, category counts), so at most about 8 x 52 x 4 x 3 = 5,000 numbers. In research mode (Python only): 100-150 teachers pooled, about 15,000 sessions per world. All fits are on aggregated counts.

## 3. New log questions, taps, and the CSV

Principles kept from v2: one tap each, optional, class- or session-level, no student identifiers, shown only when relevant, "No AI" stays one tap.

| # | Question (wording is a candidate; visuals in 14) | Shown when | Answers | Feeds | Added taps |
|---|---|---|---|---|---|
| Q1 | "How much of the lesson did students use AI?" | ai_use is students or both | a little / about half / most | dose x in E-IMP and E-RES; U-B target; the donut | +1 on student-AI sessions (about 30-40% of AI sessions) |
| Q2 | Task type adds **quiz/test** and **project** to the existing chips | always (existing task-type row) | 2 new chips | defines which sessions get Q3; the quiz/project effect lens | 0 (same row, same tap) |
| Q3 | "Result compared with usual?" | task in {quiz/test, project, assessment}, any ai_use | better / same / worse | E-RES outcome | +1 on assessed sessions (about 12-20% of sessions) |
| Q4 | "Compared with: my usual / an AI-free run" | after Q3 is answered | 2 chips | basis shift in E-RES; the "vs AI-free" chart is drawn only from rows with this basis | +1 after Q3 |
| Q5 | "School AI rule changed today" (in Setup; also an icon on the day row) | rarely; teacher-initiated | ban / neutral / mandate (the new rule) | shock covariate in the usage model; explains breaks in the line | 0 per session; about 2 per year |

Expected added burden: 0 taps on no-AI and teacher-only sessions; +1 on student-AI sessions; +2 on assessed sessions; about 0.4-0.7 taps per session averaged. Unmeasured with real teachers (docs/08 still applies); the pilot must measure it.
Considered and rejected (reason): student-level anything (privacy); "did AI cause this?" (invites causal storytelling and is unanswerable); a 1-10 learning score (false precision); number of students using AI (burden, and class-size dependent); device availability each session (already a class context field; adds taps); time-on-AI minutes (burden, and inconsistently recalled).

### 3.1 Extended-CSV schema v5
New columns appended AFTER the existing 18 (11 core + 7 v2 extension), order fixed:
19 `ai_intensity` (little|half|most; blank unless ai_use is students or both)
20 `result_vs_usual` (better|same|worse; blank unless task_type in quiz, project, assessment)
21 `result_basis` (usual|ai_free; blank unless result_vs_usual present)
22 `policy_change` (blank, or ban|neutral|mandate = the new rule effective this date; at most one non-blank per class per date)
`schema_version` stays column 18; its value becomes `v5-proposed-1`. `task_type` vocabulary gains `quiz` and `project` (existing seven kept). The core 11-column CSV and the context CSV are unchanged.

### 3.2 Loader changes needed (planned, not implemented now)
1. `ingest.EXT_COLUMNS` gets the 4 new names; the header check accepts exactly the prefixes of lengths 11, 18 and 22 (not arbitrary prefixes), so v2 files still load.
2. `TASK_TYPES` adds `quiz`, `project`; `SCHEMA_VERSIONS` accepts `v2-proposed-1` and `v5-proposed-1`.
3. Row validation: `ai_intensity` in {little, half, most, blank}, else issue; drop-with-warning when present but ai_use has no student use; `result_vs_usual` in {better, same, worse, blank} and only with task_type in {assessment, quiz, project} (else warn and drop); `result_basis` in {usual, ai_free, blank}, only with a result; `policy_change` in {ban, neutral, mandate, blank}.
4. Missing columns in older files default to blank; `week_index` derived (ISO week of date minus the teacher's first-log week).
5. Duplicate key stays (class, date, session_id). New helper `weekly_table(df)` returns the aggregated rows the models read (class, cell, week, n sessions, student-AI count, intensity counts, impression counts by dose, result counts by dose and basis). Both the Python and JS models read this exact shape.
6. Formula-injection guard unchanged; `policy_change` row must not break the apostrophe stripping for class names.
7. App side (done later by the app coder): `HEAD_NEW`, exporter, validator mirror, v2-to-v5 data migration (old entries get blanks), backup/restore, and the new chips.

## 4. Models

### 4.1 Usage: hierarchical logistic S-curve (HLC), primary candidate
For cell c, week t (weeks since first log), recorded rule-change indicator z_ct = 1 if a rule change has been recorded at or before t:
`y_ct ~ Binomial(n_ct, p_ct)`, `p_ct = sigmoid( logit( lo_c + (hi_c - lo_c) * sigmoid(k_c (t - m_c)) ) + delta * z_ct )`
with lo_c = sigmoid(a_c), hi_c = sigmoid(b_c), k_c = exp(r_c); m_c is the midpoint week. Reading: starting level, saturation level, adoption speed, adoption midpoint, plus a shift when the school rule changes. It is a diffusion (Bass-like) curve: the Bass cumulative-adoption curve is a logistic with a start offset, which lo_c supplies. A decline (hi < lo) is allowed so a backlash is representable.
Partial pooling: a_c, b_c, m_c, r_c are drawn from cell-population normals with means (mu_a, mu_b, mu_m, mu_r) estimated and scales fixed at tau_a = 1.0, tau_b = 1.0, tau_m = 8 weeks, tau_r = 0.4. Fixed scales are deliberate: with <= 8 cells, estimating a variance is hopeless, and a joint MAP of a hierarchical scale has the known collapse at zero. Priors: mu_a ~ N(-1.5, 1.5^2), mu_b ~ N(-0.5, 1.5^2), mu_m ~ N(15, 12^2), mu_r ~ N(log 0.15, 0.7^2), delta ~ N(0, 1). The same family fits U-A and U-B (U-B has its own parameters; fitted only when >= 20 intensity answers).
Why not unconstrained curves: a logistic curve extrapolates to a plateau, the correct qualitative behaviour for adoption; linear trends run off the page. Why not a Bass fit with innovation/imitation parameters p, q: the logistic with floor is the same shape with parameters teachers can read ("starts at, ends at, midpoint"), and p and q are poorly identified from < 1 year of one teacher's data.

### 4.2 Usage alternative: RW2 local trend (flexible, "no S-curve assumed")
`logit p_ct = s_ct`, with second-difference penalty `lambda * sum_t (s_{c,t+1} - 2 s_ct + s_{c,t-1})^2` (lambda = 4, fixed) plus a weak level prior; unobserved weeks are interpolated; forecasts extrapolate the last smoothed level and slope with slope damped by phi = 0.9 per week. Penalised binomial likelihood, same optimiser. It is the "does the S-curve assumption earn its keep" competitor.

### 4.3 Effect: hierarchical ordinal logit with dose-response
Rows are (cell c, week t, dose x_i, category y_i in {0 hindered, 1 same, 2 helped}). Cumulative logit: `P(Y <= j) = sigmoid(theta_j - eta)`, j = 0, 1, with `theta_1 = theta_0 + exp(psi)`, and
`eta = u_c + f(x) + s_c * (t - t_ref)/10 (+ omega * 1[basis = ai_free] for E-RES)`.
- u_c: cell level now (t_ref = last logged week), u_c ~ N(mu_u, 0.8^2), mu_u ~ N(0, 1).
- s_c: cell drift per 10 weeks, ~ N(mu_s, 0.4^2), mu_s ~ N(0, 0.3^2); the drift contribution used in forecasts is capped at +-1.5 logits.
- Cutpoints: theta_0 ~ N(-1, 1.5^2), psi ~ N(0, 1); E-RES has its own cutpoints and omega ~ N(0, 0.5^2).
- **HOD (primary)** dose-response `f(x) = beta * x^h / (x^h + s^h) - zeta * x^2`: a saturating Hill curve (threshold when h is large) minus an optional harm term at high intensity. Priors: beta ~ N(0, 1.5^2), log h ~ N(log 2, 0.5^2), log s ~ N(log 0.4, 0.5^2), zeta ~ half-normal (sd 2), implemented as zeta = softplus(z), z ~ N(-1, 1.5^2). This captures saturation, threshold and harm at high use with 4 numbers. Honest note: with 3 observed doses in E-IMP (4 in E-RES), the shape parameters are only weakly identified, so shape claims are gated (6.4).
- **FRD** free dose-level effects: f_x = free for each dose level, ~ N(0, 1), reference = lowest dose (no assumed shape; more variable).
- **LIN-D** f(x) = beta x (linear; the ablation).
E-IMP uses doses {0.15, 0.5, 0.85}; E-RES uses {0, 0.15, 0.5, 0.85}.
Forecast of an effect quantity: need a dose mix pi(t+h) over {little, half, most}; take the U-B-style trend for P(most), and the trailing 8-week ratio of little : half. Then P(helped at t+h) = sum_x pi_x P(helped | eta_x(t+h)). Ensemble draws propagate both usage and effect uncertainty jointly.

### 4.4 Baselines (also give predictive distributions, so scoring is fair)
Usage: Persist (last 3 weeks, Beta(1,1)), Trail (last 6 weeks, Beta(1,1)), LinTrend (logit-linear GLM over the last 12 weeks, ridge 0.1, normal predictive). Effect: Persist (last 4 weeks, Dirichlet(1)), Trail (last 8 weeks), LinTrend (OLS of +1/0/-1 on week over the last 12, mapped to categories, floor 0.02). Predictive distributions for counts use Beta-binomial / Dirichlet-multinomial.

### 4.5 Fitting algorithm (exact; identical in JS and Python)
1. Parameters are stacked in one unconstrained vector (transforms above). Objective: `F(theta) = -[ log lik + log prior ]` (negative log posterior), analytic gradient (derived by hand, shipped as a test that compares to central finite differences within 1e-5 relative on random inputs).
2. Optimiser: L-BFGS, memory 8, first step 1/||g||, backtracking Armijo (c1 = 1e-4, shrink 0.5, <= 20 shrinks), curvature-skip when s'y <= 1e-10; stop when max|g| < 1e-6 * max(1, |F|), or step < 1e-12, or 200 iterations (MAP) / 30 (bootstrap refit).
3. Deterministic multi-start for the S-curve (non-convex): three starts with m_c initialised at 0.25, 0.5, 0.75 of the observed span, other parameters at prior means; keep the lowest F. Ordinal models are started at prior means (single start).
4. Posterior approximation by weighted-likelihood (Bayesian) bootstrap: draw w_i = -log(U_i) normalised to mean 1 (Dirichlet(1) weights on aggregated row-units, expanded to the row counts by weighting each row's log likelihood), refit warm-started from the MAP for <= 30 iterations, prior kept unweighted; B = 200 draws; RNG mulberry32 seeded from a hash of (teacher data summary, target), so the picture is reproducible and identical in Python. Predictive draws for a count: sample p from the ensemble, then Binomial(n_future, p) with n_future = median weekly n over the last 6 weeks x block length (for the display, the band is on the rate p itself, which is what a teacher can interpret).
5. Interval inflation c (fixed by 14b section 5) scales ensemble deviations from the median on the logit scale.
6. Reference comparisons (Python only, descriptive): Laplace approximation using a finite-difference Hessian; blockwise adaptive Metropolis for a random subset, as a gold-standard check on bootstrap calibration.
7. Ranking of candidates is by pre-registered backtest (14b), not by in-sample fit.

### 4.6 Cost at the app's data size (estimates, to be measured by the P6 test)
One objective + gradient evaluation touches at most about 8 cells x 52 weeks = 416 binomial terms (usage) or about 1,200 aggregated rows (effect): roughly 20-80 microseconds in JS. A MAP fit with three starts is about 3 x 60 evaluations: well under 50 ms. A B = 200 bootstrap is about 200 x 30 x 1.3 evaluations, about 8,000 evaluations: about 0.2-0.6 s on a desktop, perhaps 1-3 s on a mid-range phone. The bootstrap runs in an inline Blob Web Worker (no network), shows the picture from the MAP first, then redraws as draws arrive (progress ring), and results are cached in memory keyed by a data hash. If a worker is unavailable it runs in chunks of 10 refits per animation frame. No libraries: L-BFGS, the RNG, the special functions (exp, log1p, lgamma for the Binomial log pmf) are about 300 lines of plain JS.

### 4.7 Decision
- **Usage: HLC is the designated primary** (hierarchical logistic S-curve with floor and ceiling, optional recorded-rule shock), compared with RW2 and three baselines. **Effect: HOD is the designated primary** (hierarchical ordinal logit, Hill-plus-harm dose-response, cell level and drift), compared with FRD, LIN-D and three baselines.
- Reasons: the S-curve and the Hill curve are the standard parsimonious non-linear forms for adoption and for saturating or threshold dose-response; they have few, readable parameters; they extrapolate sensibly; partial pooling copes with thin cells; and the whole thing is a smooth, low-dimensional MAP problem that L-BFGS solves in milliseconds in plain JS.
- The final pick per target is made by the pre-registered selection window (14b section 5). If the primary is within 0.005 nats of the best alternative it stays. A target whose model does not beat the best baseline by the margin on confirmation is DROP-FORECAST: the app then shows only the descriptive picture.

## 5. Python reference and parity
- `src/rcl/forecast_v5.py`: the same models, objective and gradient, L-BFGS, bootstrap RNG (a port of mulberry32 and the -log(U) weights), predictive samplers, baselines, gate. Pure numpy; scipy is allowed only for tests (e.g. cross-checking the objective minimum with `scipy.optimize`), never in the reference path, so the algorithm is the same.
- Parity test: a set of at least 30 fixed weekly tables (thin, rich, null-like, S-curve, with and without rule events, with missing doses) fitted by Python and by the shipped HTML (`window.RCLFore` in headless Chromium). Tolerances: objective at MAP 1e-8 relative; parameters 1e-5; ensemble median and 10th/90th quantile of p at h = 4 and 8 within 1e-4 (same RNG and same refit algorithm); gate decision identical; claim labels identical. A deliberate mutation (change the RNG seed rule or the inflation) must fail the test.

## 6. Gate and claim rules (what the app may show; constants live in one block `FC` in the HTML and in `forecast_v5.py`)
### 6.1 Data gate G1 (per cell and target)
- U-A: >= 12 distinct logged weeks AND >= 40 sessions in the cell AND logged in each of the last 3 calendar weeks of the teacher's activity window (not stale; a break week with no school does not count against).
- U-B: the same plus >= 20 intensity answers.
- E-IMP: >= 30 rated sessions in the cell AND >= 10 weeks with a rating; the dose-response panel needs >= 8 ratings in each of at least 2 doses (3 for curve shape).
- E-RES: >= 20 result answers in the cell with >= 6 at each of >= 2 doses, one of which may be AI-free.
- Horizon cap: h <= min(8, floor(weeks logged / 3)).
### 6.2 Backtest gate G2 (own-history, per cell and target)
Rolling-origin on the teacher's own data: three origins at W - 3 - 4, W - 3 - 2, W - 3 (W = weeks logged; each needs >= 8 training weeks), horizon 3 weeks; mean log-score gain of the model over Trail must be >= +0.01 nats per unit (x2 = +0.02 for a KEEP-EXPERIMENTAL target). Also G3: the 80% interval for the forecast block must be narrower than 0.5 in probability units, else the fan is drawn hatched with the "very uncertain" icon (still shown, never hidden into false precision). G4: the research verdict for the target (from 14b) must be ADOPT or KEEP-EXPERIMENTAL; with DROP-FORECAST the forecast is disabled in the constants and the screen shows the target as not available.
G2 is noisy on short histories; its pass rates in structured and null worlds are reported in the results (14b N5).
### 6.3 Trend claims
"Rising" / "falling" arrow only if the ensemble P(rate at h > rate now) >= 0.90 or <= 0.10 AND the median change > 0.03 (usage) or > 0.05 (net effect). Otherwise "steady". No arrow without the gate.
### 6.4 Effect level label (per cell)
"Looks helpful" if P(N > +0.10) >= 0.80; "Looks in the way" if P(N < -0.10) >= 0.80; else "Unclear". Dose shape words ("more helps", "more hurts", "levels off", "best in the middle") only if >= 3 dose levels pass G1 and the ensemble probability of the stated contrast is >= 0.90 (e.g. "more hurts": P(f(most) < f(half)) >= 0.90). Always accompanied by the tiny honesty strip "teacher impressions, not test scores" (an icon plus 3 words).
### 6.5 States shown visually
HIDDEN-THIN (ghost chart, progress ring, e.g. 7/12 weeks); DESCRIPTIVE ONLY (history plotted, no fan; gate failed); SHOWN; SHOWN-WIDE (hatched fan, "?" icon); NOT AVAILABLE (target dropped by verdict).

## 7. Honest limits (must be on the design as icons and short strips; never hidden)
1. Real forecasts need real longitudinal data from many teachers over at least a school year. One teacher's first term gives wide or no forecasts by design. Expected: most cells show DESCRIPTIVE ONLY for the first 2-3 months, and effect forecasts rarely pass G1 for one teacher in year one.
2. Few weeks or few sessions => wide fans or "not enough data"; the gate and the inflation exist so the app prefers silence to false precision.
3. Association, not causation. Adoption and outcomes may both follow a third thing (a new unit, a keen cohort, testing season). Dose-response is a pattern in what a teacher reported, not what AI did.
4. Teacher impressions are biased (halo, novelty, wanting it to work); the result chip is also self-reported and its "usual" is the teacher's memory. Neither is a test score.
5. A policy shock the teacher did not record is invisible to the model; the forecast would then be wrong in a confident-looking way until new data arrive. The Q5 control and the interval inflation mitigate but do not remove this.
6. Survivor bias: teachers who keep logging differ from those who stop.
7. Everything validated so far is synthetic, from our own generator; priors are generic and weak on purpose, NOT fitted to synthetic data (that would be circular).
8. Forecasts are never used to evaluate teachers, students or schools, or to justify bans (docs/12 section 8 applies).

## 8. Pipeline for the downstream agents
Order: planner/designer (this step) -> coder -> app coder -> tester -> debugger -> fixer -> reviser/publisher -> summary writer. Every agent reads 00_BRIEF, 13, 14, 14b first. Nobody edits 14b or the thresholds in it (amendments only, appended). No commit or push (the lead does that). SYNTHETIC banner on every output. Honesty rule from 00_BRIEF: failures reported faithfully, thresholds and tests not loosened to pass.

| Agent | Files it creates or edits | Interface it must provide | Must deliver (docs) |
|---|---|---|---|
| Coder (Python) | `src/rcl/synth_v5.py` (generator per 14b section 1), `src/rcl/forecast_v5.py` (models, L-BFGS, bootstrap, baselines, gate), `src/rcl/ingest.py` + `schema.py` extension (22-column loader, `weekly_table`), `src/rcl/evaluate_v5.py` (backtest, metrics, verdicts, cluster bootstrap), `src/rcl/cli.py` (`generate --v5`, `analyze --v5 [--select|--final]`), `scripts/v5_figs.py` | `generate_world(seed, null)`, `write_world(root, world)`, `weekly_table(df)`, `fit_usage(table, model)`, `fit_effect(table, model)`, `forecast(fit, h, B, seed)` returning ensemble arrays, `gate(table, target)`, `backtest(world, origins, h)`, constants `FC` | `docs/14c_V5_BUILD_NOTES.md` (sha256 of 14b, constants, run commands, benchmark, dev seeds used, known gaps) |
| App coder | `starter/ai_class_log_v5_proposed.html` (copy of v2 proposed; originals untouched), `app_tests/` fixtures | New chips Q1-Q5; v2-to-v5 migration; extended CSV v5 export; `window.RCLFore` (same API as forecast_v5); `RCLViz` (svgDonut, svgStack, svgHeat, svgFan, svgDose, svgRing, svgSpark, ariaFor); Resilience ("Now") and Forecast screens per 14; Web Worker bootstrap; synthetic sandbox extended to v5 worlds (never touches real storage) | `docs/14d_V5_APP_NOTES.md` |
| Tester | `tests/test_v5_*.py`, `app_tests/parity_v5.mjs`, `parity_ref_v5.py`, `e2e_v5.mjs`, `visual_v5.mjs` | see test list below | `docs/15_V5_TEST_REPORT.md` |
| Debugger | read-only on code; reproduces failures | minimal failing cases | `docs/15b_V5_DEBUG_REPORT.md` |
| Fixer | the minimal source fixes | each fix with a regression test; no threshold or test loosening | `docs/15c_V5_FIX_LOG.md` |
| Reviser/publisher | runs the single registered evaluation (`analyze --v5 --final`), fingerprint of `src/` before and after, sets app constants from the verdicts, publishes the demo page (artifact or file) | `docs/16_V5_RESULTS.md` (as-run, per 14b section 8) | the published link or file path |
| Summary writer | `docs/17_V5_SUMMARY.md` (plain language, <= 1 page; updates the status of 07) | | |

### 8.1 Test list
Python (`pytest`): generator determinism and byte-identity; truth-file columns; null world has flat p and f = 0; loader accepts 11, 18, 22 columns and rejects 19-21; each new validation rule (intensity without student use, result with the wrong task, basis without result, bad policy_change) and the v2 file default fill; `weekly_table` sums equal raw counts; objective gradient vs central finite differences (all models); L-BFGS recovers known parameters on noise-free data; prior-only fit when data are empty returns the prior mean; monotonic improvement of F; bootstrap reproducibility (same seed, same draws) and reduction of spread with more data; baselines produce normalised pmfs; predictive pmfs sum to 1; log score implementation vs scipy; gate rules edge cases (11 vs 12 weeks, stale logging, one dose only); claim rules (P just below and above 0.90); no forecast emitted when gate is closed; CLI smoke; disclaimer strings present.
JS parity (`app_tests/parity_v5.mjs`): at least 30 tables, tolerances in section 5, mutation check.
App end to end (`app_tests/e2e_v5.mjs`, Chromium 390x844 plus 1280): chips appear only when relevant and add the stated taps; v1 and v2 data migrate (original keys byte-identical); extended v5 CSV exports and loads through the extended Python loader with 0 issues; empty, thin, rich, and null sandbox states; every chart has an aria summary and a data-table fallback; no console errors; zero non-file network requests; no horizontal scroll at 390px; forecast never appears when the gate is closed; sandbox never writes localStorage.
Visual (`visual_v5.mjs`): screenshots light, dark, 390px and 1280px, plus a colour-vision simulation pass (protan, deutan, tritan) with a pass/fail check that effect categories stay distinguishable by lightness and by glyph, and a contrast check (>= 3:1 for graphical marks, >= 4.5:1 for text).
Performance: P6 benchmark under 4x CPU throttle.
Evaluation (not tests, the registered run): as 14b.

## 9. Open decisions for the owner (flagged, not decided here)
Whether per-session intensity and result chips are acceptable to teachers (burden); the dose midpoints (0.15, 0.5, 0.85); whether the result chip should compare with "usual" at all (memory-based); whether to show the pooled district view to anyone (small-cell and ethics rules, docs/08); ethics review before any real use.
