# 14c V5 CODER NOTES (Python reference)

SYNTHETIC DATA. Research prototype, not validated. No real student data. No claim about real-world AI effects on learning.

Role: CODER step of docs/13 section 8. Scope: everything in the "Pipeline" row of the coder, nothing registered was run. Dev seeds 6001-6003 / 6099 were used for smoke only; they are NOT evidence. The registered seeds 6101-6105 / 6199 were never generated, loaded or scored (the CLI refuses them without `--final`).

## 1. Integrity record
- `sha256(docs/14b_V5_PREREGISTRATION.md)` = `72d55a9f4a7594b7d493e1e5aa7b53ed42b6f6e96380f386e056baf37f8fe57f` (checked before any `src/` code; the file was not edited and no amendment was appended).
- No registered constant was tuned. Every number in `FC` (forecast_v5.py) comes from docs/13-14b; the choices the documents left open are listed in section 3 and were fixed before looking at any result.
- Nothing was committed or pushed. Only the root `.gitignore` gained one line (`resilientclasslog/data_v5/`).

## 2. What was built
| File | Content |
|---|---|
| `src/rcl/ingest.py` (edited) | 22-column loader (header prefixes 11, 12-17 as before, 18, 22; 19-21 rejected), `V5_COLUMNS`, `FULL_COLUMNS_V5`, `SCHEMA_VERSIONS`, task types `quiz`/`project`, row rules, `week_index`, `weekly_table`. 11- and 18-column files give identical frames and issues to the previous loader (checked file by file on every loader-format file under `data*/`, see section 6). |
| `src/rcl/synth_v5.py` | longitudinal generator (14b section 1), truth files, per-teacher 22-column CSV, byte-deterministic |
| `src/rcl/forecast_v5.py` | constants block `FC`; mulberry32, FNV-1a, bootstrap weights; L-BFGS; models HLC, RW2, HOD, FRD, LIN-D with analytic gradients; MAP fit, weighted Bayesian bootstrap, forecasts, inflation, dose mix; baselines Persist/Trail/LinTrend; exact discrete log scores; gate G1-G4, claim rules, shape labels, own-history backtest (G2) |
| `src/rcl/evaluate_v5.py` | rolling-origin scoring, M1-M7 inputs, selection step, P1-P5, N1-N5, verdict rules, teacher-cluster bootstrap, driver `analyze` (stages select / confirm / all) |
| `src/rcl/cli.py` (edited) | `generate --v5`, `analyze --v5 [--select] [--final] [--workers N] [--boot-draws B] [--max-teachers N]` |
| `tests/test_v5_{loader,synth,forecast,evaluate}.py` | 35 tests |
| `scripts/v5_golden.py`, `tests/golden_v5/golden_v5.json` | JS parity golden file (535 KB) |
| `data_v5/dev/` | dev worlds 6001-6003 and null 6099 (gitignored, regenerable, ~14 MB, byte-identical on regeneration) |

Not built (assigned to later agents): `scripts/v5_figs.py`, figures, the registered run, `docs/16`.

### Run commands
```
export PYTHONPATH=src
python -m rcl.cli generate --v5                              # dev seeds 6001-6003 + null 6099 -> data_v5/dev
python -m rcl.cli analyze  --v5 --max-teachers 3 --boot-draws 20      # smoke on dev data (not evidence)
python -m rcl.cli generate --v5 --final                      # registered worlds -> data_v5/eval (refused without --final)
python -m rcl.cli analyze  --v5 --final --workers 4          # THE registered run, for the later agent (see section 5)
python -m rcl.cli analyze  --v5 --final --select --workers 4 # selection window only (writes selection.json)
python scripts/v5_golden.py                                  # regenerate tests/golden_v5/golden_v5.json
python -m pytest -q                                          # 77 existing + 35 v5 tests
```

## 3. Interpretations and deviations (decided before any result)
Pre-registered text that needed an interpretation, in order of consequence. None changes a registered number.
1. **EXT_COLUMNS not extended.** docs/13 3.2 says `EXT_COLUMNS` gets the 4 names; that would turn `REAL_COLUMNS + EXT_COLUMNS` (used by synth_ext and 3 tests) into 22 columns. The new names live in `V5_COLUMNS`; `FULL_COLUMNS_V5` is the 22-column header.
2. **Header prefixes.** 12-17-column files were accepted before (test_header_prefix_variants); they stay accepted so old behaviour is unchanged. Only 19, 20, 21 (and >22) are rejected. `schema_version` is validated against `SCHEMA_VERSIONS` only in 22-column files (warning, value kept).
3. **Per-teacher files.** The CSV has no teacher column, so each world is 60 files `teachers/T###.csv`; `weekly_table` and `week_index` are per file (= per teacher). Evaluation week index: week 1 = the teacher's first-log ISO week (practically always school week 1).
4. **Policy shock incidence.** 14b 1.1 gives both "S-curve plus policy shock 0.20" (a class family) and "probability 0.35 per district" (an event). Read literally: 20 districts of 3 teachers, an event per district with p = 0.35 that shifts only the classes of the shock family (about 7% of classes carry a shock; about 5% recorded). The teacher records it with p = 0.70 as one `policy_change` on his/her first session on/after the event week. `z_ct` in HLC is teacher level (any recorded change at or before t), one shared `delta` (sign free; prior N(0,1)), held at its last value in the forecast. Unrecorded shocks are invisible by construction.
5. **Generator details the registration left open**: class level `u_c ~ N(0, 0.5^2)`, `rho` per class, impressions with the teacher bias, result stream without `u_c` and without bias (literal `eta_R = 0.8 f(x) + g(t)`) with a -0.3 basis shift; result basis "AI-free run" P = 0.35 for student-AI sessions, 0.10 otherwise; second same-day session 0.20; testing pressure per district uniform 1..5; task mix quiz 0.06, project 0.05, assessment 0.07 (assessed about 18%); teacher-only share of non-student sessions 0.25, "both" 0.40 of student sessions; class-week missed with p = 0.08; dropout hazard `1 - 0.75^(1/23)` per week over weeks 8-39 (25% stopped by week 30, geometric). Double-bump = three logistic steps (rise, dip, rise). P(most|student) rises logistically (k = 0.2) with its own class midpoint; little:half split constant per class.
6. **Dose and basis in the tables.** Dose of an impression = the answered `ai_intensity`; student-AI sessions without an intensity answer are kept in `imp_nodose_*` / `res_nodose_*` (scored, but not used by the dose models). Result dose 0 = no student AI (ai_use none or teacher). Blank result basis is treated as "usual" (reference) by E-RES.
7. **Effect models fitted per target, separately**: E-IMP and E-RES have their own cell levels, drifts, cutpoints and dose parameters (E-RES adds `omega`); HOD/FRD/LIN-D share priors. FRD: reference = lowest dose, other levels N(0,1). LIN-D: beta ~ N(0, 1.5^2) (same as the Hill beta; not specified).
8. **RW2 details**: penalty `lambda * sum (second difference)^2` with lambda = 4 (no 1/2), level prior N(-1, 5^2) on every s_ct, un-logged weeks interpolated by the penalty, forecast `s_last + slope_last * sum_{i<=j} 0.9^i`. With <= 30 bootstrap iterations RW2 refits are not converged; the ensemble spread of RW2 is therefore narrower than a converged bootstrap would give (spec as written).
9. **Dose mix for effect forecasts.** P(most) per cell comes from the paired U-B (HLC) ensemble draw when the cell has >= 20 intensity answers, else a trailing 8-week fraction `(most+1)/(N+3)`; little:half ratio `(little+1)/(little+half+2)` over the trailing 8 weeks. E-RES adds P(dose 0) = `(free+1)/(n+2)` over the trailing 12 weeks (not trended) and a basis mixture `q = (ai_free+1)/(answered+2)`. Drift in the forecast is `clip(s_c (t_f - t_ref)/10, -1.5, 1.5)` with `t_ref` = last logged week.
10. **Block summaries**: block rate = n-weighted (usage) or rating-weighted (effect) mean of the weekly draws when the observed per-week counts are known (evaluation), equal weights otherwise (display). Usage log score is `log mean_b Binom(y | n, p_b)` per BLOCK unit (literal 14b M1), effect score is per rating averaged within the unit; every unit has the same weight in the mean. Inflation `c` is applied to the block draws: logit scale for usage; multinomial-logit components (helped and hindered relative to same) for effect.
11. **Baselines**: Persist/Trail windows are calendar weeks (3, 6 usage; 4, 8 effect). LinTrend usage = Newton/IRLS binomial GLM on the last 12 calendar weeks with ridge 0.1 on both coefficients (time centred at the origin), Wald-normal on logit; the predictive ensemble uses the B normal quantiles `Phi^-1((b+0.5)/B)` (perfectly correlated across the block weeks, so slightly conservative). LinTrend effect = weighted OLS of +1/0/-1 on week, evaluated at the block's mean week, mapped to categories keeping the window's smoothed "same" share, floor 0.02.
12. **G1 details**: "stale" = the cell has no session in one of the last 3 calendar weeks of the table, unless that week is a break week (no session in ANY of the teacher's cells AND some later week with sessions exists). Horizon cap uses distinct logged weeks of the cell. G2: three inner origins (W-3-4, W-3-2, W-3 with W = t_now+1), a 3-week block, `B_INNER = 50` draws (not specified in 13: set once for cost), dose mix from trailing data (no U-B pairing), a valid inner origin needs >= 8 training weeks, a cell needs >= 1 valid origin with data in its block. G2 is computed for the designated primary model only (HLC / HOD) and used as the gate of every candidate on that unit. G3 width = 80% interval width of the block rate (usage) or of P(helped)/P(better) (effect). G4: `FC["VERDICT"][target]` (None until the registered run decides; None counts as pass for the research evaluation).
13. **Gated analysis** = G1 and horizon cap (h <= min(8, weeks/3)) and G2 (ADOPT margin 0.01) and G4. G3 never hides a fan, it only flags it. Because of the horizon cap, h = 8 is gated only from about origin 28 (needs >= 24 logged weeks); P2 uses h = 4 anyway.
14. **Dose-response claims** (N2): "more helps" if P(f(0.85) > f(0.15)) >= 0.90 (with the sub-label "levels off" when the half-dose already gets more than about two thirds of the way), "more hurts" if P(f(0.85) < f(0.15)) >= 0.90, "best in the middle" if P(f(half) > both) >= 0.90. Evaluated on E-IMP only, for teachers with >= 8 ratings in each of the three doses.
15. **Shape recovery (M6/P5)**: the model's f is teacher level while truth is per class; the truth curve is the f of the DOMINANT class (>= 50% of the teacher's rated sessions), teachers without a dominant class are skipped. Labels (flat, rising, plateau, rise-then-fall, falling) are computed from f at the three doses with tolerance 0.15 logits (rules in `forecast_v5.shape_label`). P5 is evaluated at origin 28, families `hill` and `threshold_harm`. These label rules are not in 14b; they were fixed here before any result.
16. **Selection ties**: "within 0.005 nats keep the primary" is `gain <= 0.005` keeps. Candidate and baseline units must have all models present (pivot with dropna) before a mean difference is formed; the "best baseline" is the baseline with the highest mean on the same unit set.
17. **P2 as coded**: gated d >= 0.02, gated lower bound > 0, and gated d >= ungated d - 0.01. **P1 world rule**: d > 0 in at least 4 of 5 worlds at BOTH horizons. **P4** is not required for E-RES (descriptive), per 14b. The verdict function treats "any N1-N4 False" as DROP; N3 is evaluated for both effect targets, N2 for E-IMP only.

## 4. Numerics (what the JS port must reproduce)
### RNG
- `mulberry32(seed)`: standard `a|=0; a=a+0x6D2B79F5|0; t=imul(a^a>>>15, 1|a); t=t+imul(t^t>>>7, 61|t)^t; return ((t^t>>>14)>>>0)/4294967296`. Checked against Node: `mulberry32(12345)` -> 0.979728267761, 0.306752264500, 0.484205421526, 0.817934412509.
- Seed of the bootstrap = FNV-1a (32 bit, offset 0x811C9DC5, prime 0x01000193) of the UTF-8 string `"<target>|<cell names joined by '/'>|<rows joined by ';'>"` where a usage row is `ci,t,n,y` and an effect row is `ci,t,lvl,b,c0,c1,c2` (integers, cells sorted by name, rows ordered by `(ci, t)` for usage and `(ci, t, lvl, b)` for effect, only rows with n > 0 / counts > 0, `t` = week index). Model name is NOT in the string, so rival models resample the same weights.
- Bootstrap: one RNG stream per fit; for draw b = 0..B-1, for each row i in row order, `u = rng()`; `u = 2^-32` if u = 0; `w_i = -log(u)`; divide by the mean of the row's weights. Row = one aggregated (cell, week) for usage, one aggregated (cell, week, dose level, basis) for effect. Refit from the MAP, <= 30 L-BFGS iterations, prior unweighted.
- Normal quantiles for the LinTrend ensemble: `statistics.NormalDist().inv_cdf` (Wichura AS241); the JS port should implement AS241 (golden values in `rng.inv_cdf`).
### Objective and optimiser
- Parameter vectors, transforms and priors are in the class docstrings and `FC`. Layouts: HLC `[mu_a, mu_b, mu_m, mu_r, delta, a_c.., b_c.., m_c.., r_c..]`; RW2 `s` flattened cell-major with `W = t_now + 1` weeks; ordinal `[mu_u, mu_s, th0, psi, (omega), dose params, u_c.., s_c..]` with dose params `[beta, log h, log s, z]` (HOD), `f_x` for levels 2..n (FRD), `[beta]` (LIN-D); `zeta = softplus(z)`; `theta1 = th0 + exp(psi)`.
- L-BFGS: memory 8; two-loop with `gamma = s'y / y'y`; first step `1/||g||` when memory is empty (also after a reset); Armijo `c1 = 1e-4`, shrink 0.5, at most 20 shrinks (21 trials), failure stops; skip pair when `s'y <= 1e-10`; stop when `max|g| < 1e-6 max(1,|F|)` (checked before each iteration), or `max|dx| < 1e-12`, or iteration cap 200 (MAP) / 30 (bootstrap). Non-descent direction resets memory.
- HLC multistart: `m_c = tmin_c + f (tmax_c - tmin_c)`, f in {0.25, 0.5, 0.75} (cell's own observed weeks); all other parameters at prior means; lowest F kept (first of ties). Floors: probabilities clipped at 1e-12; HLC `q` clipped to [1e-12, 1 - 1e-12].
- Forecast week indices: `weeks = t_now + h - 3 .. t_now + h` (block 4); the usage curve is evaluated at those indices with the last recorded `z`; ensemble quantiles use numpy linear interpolation (`np.quantile`); medians of even B are the mean of the two middle values.
- Gradient test: relative error vs central differences < 1e-5 for all nine model/target combinations, with and without weights.
### Golden file (`tests/golden_v5/golden_v5.json`)
Six cases (dev worlds only): the weekly table rows (`columns` + `table`), for every `target:model` the cell names, bootstrap seed, MAP vector `x` and objective `F`, the first three bootstrap parameter vectors (B = 40), block-rate / category-probability quantiles (10/50/90) at h = 4 and 8 with c = 1 and c = 1.5, p_now quantiles, baseline parameters, the gate booleans per cell, mulberry32 streams for 4 seeds, FNV hashes, boot weights for seed 777, and the whole constants block `FC`. Regenerate with `scripts/v5_golden.py`; a test fails if Python no longer reproduces it.

## 5. Cost and the registered run
Timings are Python 3.13, numpy 2.x, one core (this container has 4).
| Item | Measured |
|---|---|
| MAP fit, HLC, 8 cells x 52 weeks (416 rows, 3 starts) | 0.07 s |
| B = 200 bootstrap, same | 1.04 s (HLC), 0.60 s (RW2) |
| MAP + B = 200, HOD E-IMP, 8 cells x 52 weeks (637 rows) | 1.5 s |
| One teacher at one origin, everything (4 targets, 9 candidate fits with B = 200, baselines, scores for h = 4 and 8) | 9.2 s without G2, 11.9 s with G2 |
| 3 dev worlds-teachers smoke (B = 20, G2 on) | about 2.6 s per teacher-origin |

Estimated registered run on 4 workers: selection window (5 worlds x 60 teachers x 2 origins = 600 teacher-origins, about 9 s each, 4 inflation values scored from the same ensemble) about 25 min; confirmation (5 x 60 + 60 null) x 3 origins = 1,080 teacher-origins at about 12 s about 55 min. Total about 1.3 h with `--workers 4`, about 5 h on one core. Memory is small (< 1 GB per worker). These are Python reference numbers, not the P6 JS budget.

## 6. Checks run
- 77 existing tests pass unchanged; v5 tests pass. The earlier loader and the edited loader return identical DataFrames, issue tables and summaries on every loader-format CSV under `data*/` (82 files, 0 differences).
- Gradient, L-BFGS (quadratic, noise-free HLC and ordinal recovery, agreement with scipy L-BFGS-B), prior-only fit, bootstrap reproducibility and spread reduction, normalised predictive pmfs, log score vs scipy, gate edge cases, claim edges, no forecast when the gate is closed, golden regeneration, CLI refusal of registered seeds.
- Smoke on dev data only (3 teachers/world, B = 20): the pipeline runs end to end and writes `selection.json`, `summary.json`; the verdicts printed there (all DROP-FORECAST) come from 3 teachers and are meaningless.

## 7. Known risks and gaps
1. **Runtime.** The registered run is long in pure Python (section 5). Use `--workers 4`. Any interruption restarts a stage (no checkpointing).
2. **Gate G2 and the horizon cap make the gated sets small** (expected by 14b section 7). If the gated set is empty for a target, P2 is False by construction (reported as such, n = 0).
3. **HLC on double-bump and unrecorded shocks** will fail (by design); with a fixed `tau_m = 8` and 3-4 observed weeks of a rise, extrapolation can be confident and wrong; the inflation grid caps at 2.0 (registered).
4. **Teacher-level fits with 3 cells** (population normals over three cells, scales fixed) are what the app would do; the pooled 100-150-teacher research mode of 13 section 2.3 is not implemented (not needed by 14b).
5. **U-B and E-RES are sparse**; E-RES units mostly fail G1; expected DROP-FORECAST or KEEP-EXPERIMENTAL (14b section 7).
6. M2/M4 truth for effect uses the generator's class-week mixture over the TRUE dose mix and (for E-RES) true basis/dose-0 shares (`truth_classweeks.csv`); coverage is of the block mean of that quantity.
7. P6 (JS compute) is not testable here. M8 Python timings only.
8. Laplace and adaptive-Metropolis reference ablations (13 section 4.5 step 6, 14b section 2) are descriptive and NOT implemented in this pass; no registered criterion depends on them.
9. The `--final` flag also exists for v4 with the same name; `--v5 --final` only affects the v5 branch.
