# 22 V6 BUILD NOTES (coder, Python reference, dev study, Amendment M)

SYNTHETIC DATA. Research prototype, not validated. No real student data. Impressions, not test scores. Association, not causation.

**Update 2026-12-02 (Amendment A4): sections 3 (frozen outcome) and 9 (first bullet) are SUPERSEDED for V-USE and V-HEAVY by section 10 below; V-IMP is unchanged. The frozen files are now those of 20b section 15.4.**

Status when written: Python reference, evaluation code, dev study, Amendment M and the registered DATA are done; the JS port, the app and the registered ANALYSIS are not (the registered files were generated and never opened: no truth file, table or plot of seeds 7101-7105 / 7199 was read).

## 1. Integrity record
- `docs/20b_V6_PREREGISTRATION.md` sha256 at the start of the work, before any `src/` code: `9749572c148fd935440d400ccb7f5c27a0af8d4cadf270504a54d3f314b60d94` (identical to `20_V6_PLAN.md`). The only edit since is the appended section 15.2 "Amendment M" (git diff: 209 insertions, 0 deletions). A test (`test_real_preregistration_frozen_text_hash_is_recorded_prefix`) re-derives the original hash from the text above 15.2.
- v5 files unchanged (tests check): `synth_v5.py` c14872f4..., `forecast_v5.py` 73341cf0..., `evaluate_v5.py` d1d13713.... v6 imports them (generator, `Mulberry32`, `fnv1a32`, ordinal model, `inflate_probs`, `cluster_boot`, `reliability`) and never edits them. M3 sets the v6 priors by temporarily updating `forecast_v5.FC["EFF"]` inside a context manager (`v6_effect_priors`) and restoring it.
- Old seeds byte-identical: `tests/test_v6_eval.py::test_v5_generator_output_is_byte_identical_for_old_seeds` (sha256 of four v5 dev teacher files, also compared with `data_v5/dev` when present) and `test_v6_wrapper_writes_the_same_bytes_as_v5_generator`.
- Amendment M (dated 2026-12-01) appended with `python -m rcl.cli analyze --v6 --amend-m`. It carries sha256 of `results_v6/dev/selection.json` (`4865fe32...`) and `mindata_rule.json` (`249db7b3...`), the chosen model and parameters per target, the rule, and the sha256 of every file in `src/rcl/`. The two dev JSONs were re-derived from scratch with the final code in an empty directory and are byte-identical (determinism check).
- `generate --v6 --final` refused before Amendment M (guard `check_amendment_m`: Amendment present, two JSON hashes match, v5 frozen files unchanged) and ran after it. Registered data now exist in `data_v6/eval/` (5 x 100 teachers, null 450; 52 MB; gitignored; deterministic). Nothing in them was analysed. CLI test: `generate/analyze --v6 --seed 7101|7105|null 7199` without `--final` exits with "refusing registered seeds".
- Compute for the single registered run (not started): `python -m rcl.cli analyze --v6 --final --workers 4`. Expected about 25-30 min on 4 workers (M3 ensembles for 4750 teacher-origins are the cost, about 1 CPU-second each; everything else is seconds). Checkpoints per world (`m3_<world>.npz`, `rows_<world>.csv.gz`) so an interruption does not restart the run.

## 2. What was built (files)
| file | content |
|---|---|
| `src/rcl/forecast_v6.py` | constants block `FC6`; vectorised mulberry32 stream and Fisher-Yates permutations; weekly channel arrays `A (C,T,K)` from `ingest.weekly_table`; data volume, freshness, `unlocked`; closed-form Dirichlet-multinomial predictives M1, M2a, M2b (`model_alpha`, `predict`), the four calibrated baselines (`baseline_predict`), M3 ensemble (`m3_ensemble`, `m3_predict`), exact scores (`logscore`, `rpit`, `crps_share`, `share_quantiles`), claims (`trend_claim`, `level_claim`, `dose_claim`), `verdict`, `horizon_ok`, `app_permission`, `display_forecast` (the single gate the app must use) |
| `src/rcl/evaluate_v6.py` | world loading (truth arrays, school priors), unit rows for all models, skill / coverage / reliability, Clopper-Pearson, claims over a world with generator truth, breakdowns (section 10), `analyze_worlds` (the registered procedure, also run on dev as a rehearsal), `analyze_final` |
| `src/rcl/devstudy_v6.py` | calibration and model selection, learning-curve study (natural curves, controlled thinning, rule search, safety step, rule checks, reachability, power note), `20c` writer, Amendment M writer and checker |
| `src/rcl/synth_v6.py` | thin wrapper: seeds, teacher counts (dev 60/150, registered 100/450), `check_registered` |
| `src/rcl/cli.py` | `generate --v6 [--final]`, `analyze --v6 --dev --calibrate | --learning | --rehearse`, `--amend-m`, `analyze --v6 --final --workers N`; v5 `--n-teachers` default moved into the v5 call (`or 60`), behaviour unchanged |
| `tests/test_v6_forecast.py`, `test_v6_eval.py`, `test_v6_golden.py` | 50 tests (see section 7) |
| `scripts/v6_golden.py`, `tests/golden_v6/golden_v6.json` (225 KB) | golden file for the JS port |
| `results_v6/dev/` | `selection.json`, `mindata_rule.json`, `calibration_grid.csv`, `rule_search_grid.csv`, `natural_curves.csv`, `thinning.csv`, `reachability*.csv`, `figures/*.png`, `rehearsal/` (registered procedure run on DEV worlds), timings |
| `docs/20c_V6_MINDATA_RULE.md` | tables generated from `mindata_rule.json` |

## 3. Frozen outcome of the dev study (seeds 7001-7003, null 7099)
Selection window: origins 16, 20, 24, 28, h = 4 and 8, units with W >= 8, S8 >= 15, R12 >= 10 and fresh (1173 / 1133 / 1126 units, 162-165 teachers per target). Mean exact log score per unit (V-IMP per rating):

| target | M1 | M2a | M2b | M3 (c) | Persist3 | Trail6 | AllMean | LinTrend12 | chosen | chosen - best baseline |
|---|---|---|---|---|---|---|---|---|---|---|
| V-USE | -2.954 | -2.948 | -2.948 | - | -2.960 | **-2.888** | -3.307 | -3.263 | **M2a** | **-0.060** |
| V-IMP | -1.0568 | -1.0580 | -1.0493 | -1.0586 (c 1.25) | -1.0905 | -1.0771 | **-1.0545** | -1.1516 | **M2b** | +0.0053 |
| V-HEAVY | -2.242 | -2.244 | -2.212 | - | -2.209 | **-2.138** | -2.310 | -3.123 | **M2b** | **-0.074** |

Champion-challenger (margin 0.005 nats and cluster lower bound > 0): V-USE M2a replaces M1 (+0.0059, LB +0.0013), M2b does not replace M2a (+0.0005); V-IMP M2a no (-0.0012), M2b replaces M1 (+0.0075, LB +0.0053), M3 does not replace M2b (-0.0093, LB -0.0138); V-HEAVY M2a no, M2b replaces M1 (+0.0301, LB +0.0167). Expected-DROP-risk flag per 20b section 4: **the best baseline (Trail6) beats the chosen model on V-USE and V-HEAVY on the dev selection window**.

Frozen parameters (also in Amendment M):
| target | model | H | kappa | kappa_p | kappa_s | phi_4 | phi_8 | c |
|---|---|---|---|---|---|---|---|---|
| V-USE | M2a | 3 | 2 | 3 | - | 32 | 16 | - |
| V-IMP | M2b (base M1) | 12 | 20 | - | 40 | 64 | 64 | (M3: 1.25, not selected) |
| V-HEAVY | M2b (base M1) | 3 | 6 | - | 40 | 64 | 16 | - |

Baseline phi (phi_4 / phi_8): V-USE Persist3 64/16, Trail6 32/16, AllMean 16/8, LinTrend12 16/8; V-IMP 32/32, 32/32, 64/64, 8/8; V-HEAVY 32/32, 64/16, 16/8, 8/8. All candidates' own parameters are in `selection.json` (`spec`).

Minimum-data rule (learning-curve study, 5.1; one grid step added to each chosen threshold; F = 2 weeks fixed):
| target | h = 4 | h = 8 |
|---|---|---|
| V-USE | **never** (no feasible grid point) | **never** |
| V-IMP | W 10, S8 15, R12 15 (feasible point before safety: W 8, S8 10, R12 10; n 1855 units, 174 teachers, d +0.007, LB +0.005) | W 10, S8 15, R12 15 (same feasible point, d +0.008) |
| V-HEAVY | **never** | **never** |

Dose claims additionally need >= 12 dose-answered ratings at little and at most. Reachability on dev (share of active teachers unlocked for V-IMP): 74% at week 12, 78% at 16, 72% at 20, 74% at 24, 71% at 32.

What the dev study says in words (read before the registered run):
1. **V-USE and V-HEAVY are DROP by design.** The pre-registered M1 family (exponential decay, grid H in {3, 6, 12, inf}) and its pooling variants lose to a calibrated hard 6-week window (Trail6) by 0.04-0.07 nats at every data level (natural curves, thinning, null world excluded). The generator's S-curve and double-bump usage drifts reward a flat recent window over a long exponential tail; the best M1 sits at the lowest edge of the H grid (H = 3). The pre-registration forbids selecting a baseline and forbids changing the grid by the coder, so the rule search returns "never" and the registered run will most likely give DROP-FORECAST for both targets (they are still evaluated descriptively). If the lead wants a usage forecast, the honest options are a pre-registered amendment (a section 4 change is allowed before any registered seed is analysed, never to sections 6-9) that adds shorter half-lives or a hard-window member to M1, or accepting "no usage forecast". I changed nothing.
2. **V-IMP (the "how it seemed" forecast) is the only target with a rule.** The model is M2b (all-history reference pulled to the simulated school, H = 12, kappa = 20), better than AllMean by about +0.005 to +0.008 nats per rating, in every data bin (it is larger when data are thin: controlled thinning gives d +0.033 at q = 0.25 versus +0.008 untouched), with honest observed coverage (80%: 0.79, 95%: 0.95) and no harm in the dev null world (d +0.005). Because d is far below the ADOPT margin (0.02), the dev rehearsal of the registered procedure gives **KEEP-EXPERIMENTAL** for V-IMP at h = 4 and 8 (S2 K1 R1 U1 NF pass, S1 fails) and DROP-FORECAST for V-USE and V-HEAVY.
3. **The rule sits on the lowest corner of the grid** for V-IMP (feasible at W 8, S8 10, R12 10). Dev gives no "knee": the data-thin region below the grid is only touched by the controlled thinning, where the model still beats AllMean. The rule is a floor from a generator whose teachers log regularly (limitation 7 of 20b), not a measured threshold.
4. **M3 (repaired ordinal model) is worse than the closed forms** (-0.0093 against M2b, LB -0.0138; its best c is 1.25). It is computed for V-IMP in every registered unit and reported, never selected unless the registered data surprise us (the registered selection is frozen, so it stays a challenger).
5. **No claim type is likely to be enabled.** Claims need ADOPT, which V-IMP is unlikely to reach. Rehearsal numbers: level claims issued on 128 of 392 eligible structured teacher-origins with precision 0.97 and 1 of 97 null teachers (rate 0.010, CP upper 0.048); trend claims almost never issue (0 of 392: the forecast rarely moves 0.03 beyond the last 6 weeks); dose claims 5 of 238 (precision 1.0). The dev null world (150 teachers) cannot test the 5% limit (fewer than 200 eligible); that is what the 450-teacher registered null is for.
6. Without an external school aggregate the app cannot run M2b (`pi_school = None`); the code then falls back to the same formula with the all-history reference, which for the frozen V-IMP and V-HEAVY parameters is identical to M1 with the same (H, kappa, phi) (the dev M1 parameters equal the M2b ones). The registered summary reports the other candidates' skill and coverage (`targets[...]["others"]`), so M1 as the no-prior product can be judged from the same run.

## 4. Interpretations and deviations (all reversible, none changes a threshold)
1. **Origin convention** = v5: origin o = number of weeks of data (week indices 0..o-1), block weeks o+h-4 .. o+h-1, lag k = (o-1) - t. Matches "o + 8 <= 40" and the tiling of weeks 17-36 (1-based).
2. **Pooled count arrays** (`CH`, 17 channels): n, y, int_little/half/most, imp_hindered/same/helped (dose-answered plus no-dose impressions), imp_<dose>_<cat> (9). V-USE counts [y, n - y]; V-HEAVY [most, little + half]; V-IMP [hindered, same, helped]. The ordinal model M3 sees only dose-answered ratings (v5 `effect_data`); the observed block counts all ratings.
3. **M2a total concentration** = kappa + sum of the cell effective sizes (the registration says "sum of cell effective sizes"); adding kappa makes "M2a with kappa_p -> infinity equals M1" an identity (tested). Cell weights omega: share of units in the last 8 weeks (all-history share, then uniform, when none).
4. **M2b reference** = (C_j + 1 + kappa_s pi_school_j) / (N + J + kappa_s), i.e. the Laplace prior of pi_all is kept so that kappa_s = 0 is M1 exactly (the registration's literal formula has no +1 and would not equal M1 at kappa_s = 0). pi_school = (others' totals + 1) / (N + J) over weeks <= t_now of the other teachers of the school (index // 15), using their own week indices (generator first logs are within a week or two of each other; no data of the teacher itself, and no later-than-origin week of anybody else, except for a possible one-week offset of a teacher who started logging earlier).
5. **M2b base**: M1 or M2a, whichever won their comparison; grid H x kappa (x kappa_p) x kappa_s searched jointly (kappa_s = 0 is in the grid so M2b >= its base in-sample).
6. **Joint selection**: (H, kappa, kappa_p / kappa_s) are common to both horizons; phi_4, phi_8 are chosen separately by the mean log score at their own horizon; ties go to the first listed grid value. Mean log score is pooled over all units of both horizons (per-rating for V-IMP).
7. **LinTrend12**: binary targets: ridge-logistic GLM over the last 12 weeks, block mean and delta-method variance give a Beta with concentration mu(1-mu)/var - 1, floored at 1 and capped at phi (this is "the same dispersion calibration"); V-IMP: v5 weighted OLS of +1/0/-1 with floor 0.02, concentration = phi.
8. **Displayed band** = quantiles (smallest k with F(k) >= 0.1, 0.5, 0.9) of the predictive count distribution at the expected block size (median weekly size of the last 6 weeks x 4, at least 1), divided by that size. Coverage uses the actual block size.
9. **rPIT seeds**: Mulberry32(FNV-1a("rpit|world|teacher|o|h|target|model|variant|e or b")) first draw. The "b" draw is the in-the-way marginal of V-IMP (the "e" draw is helped).
10. **M3 mixing**: weights = each cell's share of all ratings in the last 12 weeks; block category probabilities per cell are the equal-week average of the v5 forecast (block weights unknown at forecast time); inflation c from {1, 1.25, 1.5, 2} by mean log score on the dev selection window (1.25).
11. **Trend claim**: the extra condition "forecast median moves in the same direction by >= 0.03" is measured against the pooled share of the last 6 weeks (net score for V-IMP: forecast mean net, because the Dirichlet net has no closed-form median). Statistic and permutations as in section 9: two-sided p, 4999 permutations of the 12 weekly rows, p = (1 + #extreme) / 5000, ties count as extreme.
12. **Level claim**: one-sided in the direction of the sign of N; sign-flip of helped <-> in the way over the K = helped + in-the-way ratings of the last 12 weeks; N = (helped - in the way) / (R + 10).
13. **Dose claim**: strata = cell x 4-week block of all history; statistic = precision-weighted (n_l n_m / (n_l + n_m)) mean of the within-stratum differences of mean scores (most minus little; strata lacking either contribute 0); permutation of dose labels (all three labels) within strata.
14. **Cell-level targets V-USE-C / V-IMP-C are not implemented**: DROP by default, never shown (20b section 3 allows this).
15. **Signatures differ from the plan text** (same functionality): `predict(model, ...)` instead of `m1_predict/m2a_predict/m2b_predict`; `claims` are three functions (`trend_claim`, `level_claim`, `dose_claim`) seeded by the data summary, so no `rng` argument; `logscore`, `rpit`, `crps_share` take a `Pred`/pmf; `reliability`, `coverage`, `skill` live in `evaluate_v6`.
16. **Survivor bias**: `lost_units.csv` and `summary["lost_units"]` count units that meet the rule but whose block is empty, by target, horizon and origin.
17. **Thinning (diagnostic)**: independent binomial thinning per channel with y and n - y thinned separately (so n >= y); the block is untouched; M3 is not thinned (not selected). Window variants zero the weeks before the last W'.
18. The registered run evaluates M3 on every V-IMP teacher-origin (not only shown units) so that the chosen model's below-rule descriptive numbers exist whichever model is chosen.
19. `docs/20c_V6_MINDATA_RULE.md` is written by the code from `mindata_rule.json`, including a plain-words template (`text`) the app should reuse.

## 5. Timings (this container, 4 cores)
- generate dev (330 teachers): 3 s; registered (950 teachers): 9 s. Loading a 60-teacher world through the 22-column loader: 6 s; the 150-teacher null world: 15 s.
- `--calibrate`: 160 s on 4 workers (M3 ensembles for 584 teacher-origins 138 s, grids about 20 s). Closed-form predictive per unit: well under 1 ms; M3: about 1 s CPU per teacher-origin (B = 200).
- `--learning`: 31 s (unit rows 11 s, thinning 15 s).
- `--rehearse` (registered procedure on all four dev worlds, 330 teachers x 5 origins): 440 s, nearly all M3.
- Tests: 50 tests in about 5 min (the golden regeneration 35 s, evaluation smoke tests about 3 min).

## 6. How the JS port must mirror the numerics (`window.RCLFore6`)
Everything below is in `forecast_v6.py`; `tests/golden_v6/golden_v6.json` holds inputs and expected values (inf encoded as the string "inf").
1. **Inputs**: per cell and week the 17 channels in `CH` order from the weekly table (imp_<cat> = sum of the three dose columns + imp_nodose_<cat>). Cells sorted by plain string order (`sorted`), origin o = weeks of data, t_now = o - 1, weeks beyond the data are zeros.
2. **Closed forms** (double precision, same operation order is not required but tolerance is 1e-9 on alphas and quantiles): decay w = 0.5^((t_now - t)/H) (H = inf: 1); a = w . counts; pi_all = (C + 1) / (N + J); alpha = kappa pi_ref + a; cap: if sum > phi scale to phi (phi = inf: none); M2a and M2b as in section 4 items 3-5; baselines as item 7.
3. **Beta-binomial pmf** by the log recurrence in `bb_pmf` (lgamma for p(0), then ratios), normalised; if a + b > 1e7 or n = 0 use the binomial pmf. Dirichlet-multinomial sequence log-probability with lgamma, or the multinomial limit above 1e7. A JS lgamma (Lanczos, relative error < 1e-13) is enough; the golden values carry 1e-9 tolerance.
4. **Band**: n_exp = max(1, median(last 6 weekly unit counts) x 4) (the median of six integers is a multiple of 0.5, so x 4 is an integer and no rounding rule matters). Quantile: smallest k with cdf(k) >= q - 1e-12; share = k / n_exp.
5. **RNG**: Mulberry32 and FNV-1a exactly as v5 (`Math.imul`, uint32). The Python permutation code uses the closed form state a_i = seed + i * 0x6D2B79F5 (mod 2^32), identical to the sequential generator (tested to the last bit); JS may loop sequentially. Streams: trend uses u[r, j] = draw number r*11 + j (r = 0..4998, j = 0..10); Fisher-Yates for i = 11..1 with j = floor(u[r, 11 - i] * (i + 1)); level uses u[r, k] = draw number r*K + k with sign flip when u < 0.5, ratings ordered helped first then in-the-way; dose consumes strata in order (cell index, block), each stratum with m ratings uses (m - 1) * 4999 draws, row-major in r, steps i = m-1..1; labels are permuted, scores stay in canonical order (week, dose, category). Seed strings: `v6|<target>|trend|<rows>` with rows = the 12 weekly count vectors "a,b[,c]" joined by ";" (weeks before the first are zero rows); `v6|V-IMP|level|<hindered>,<same>,<helped>`; `v6|V-IMP|dose|<rows>` with rows "<cell index>:<block>:<scores as digits 0/1/2>:<dose digits 0/1/2>" joined by ";" (strata with >= 2 ratings only). p = (1 + count) / 5000 with ties counted as extreme (compare with 1e-12 slack).
6. **Gate**: `unlocked` and `fresh` verbatim (effective weeks = weeks without sessions that are followed by later sessions are skipped; last F = 2 effective weeks; any session). The rule comes from `mindata_rule.json` (embed the same JSON in the HTML; the plain-words text is generated from it). `display_forecast` is the single entry: DROP / undecided verdict on real data, closed gate, stale or rule "never" return nothing. Synthetic demo: SYNTHETIC ribbon always, plus "illustration, model not validated" unless the verdict is ADOPT or KEEP-EXPERIMENTAL. A test enumerates closed gates and verdicts.
7. **M3** (only if the registered run ever selects it, which the frozen selection prevents): reuse `window.RCLFore` (v5) with the v6 priors (u_sd 0.6, s_sd 0.2, mu_s N(0, 0.15), drift cap 0.75, beta N(0, 0.75)); `golden_v6.json` carries MAP parameters and ensemble quantiles for B = 40 (tolerance 1e-4). No worker is needed for V-IMP with M2b.
8. **What to test in parity** (`app_tests/parity_v6.mjs`): alphas (1e-9), bands, pmf sums, logscores of the golden blocks (1e-9), claim statistics, p-values (1e-12), labels, `unlocked` progress objects, `display_forecast` outputs for each verdict, the stream and permutation arrays. A mutation (phi cap, seed string, one threshold) must fail.

## 7. Tests (what each covers)
`test_v6_forecast.py` (29): pmf sums and scipy `betabinom` / `dirichlet_multinomial` log scores; phi cap keeps the mean; kappa -> large gives the all-history share; H = inf is uniform weights; M2a(kappa_p large) = M1; M2b(kappa_s = 0) = M1; leave-one-out school prior excludes the teacher; baselines normalised; rPIT uniform (KS); CRPS vs brute force; mulberry stream equal to the sequential generator; Fisher-Yates uniform over permutations; claim determinism and edge cases (just below / above the 0.03, 0.05, 0.10, 0.15 thresholds); dose claim detects a planted effect; permutation p roughly uniform and false trend / dose claim rates <= 5% on a pure-noise world; `unlocked` edge cases (W 11 vs 12, S8 39, stale, break week, never, ratings, one dose only); gating never shows a forecast when closed (80 random teachers x origins x targets x horizons x verdicts); synthetic demo ribbon and tag; verdict rules (every criterion at both edges, both V-IMP marginals); M3 gradients vs central differences with the v6 priors, priors restored, ensemble deterministic; v5 file hashes.
`test_v6_eval.py` (19): old v5 seeds byte-identical; wrapper bytes equal v5 writer; determinism; CLI refusal of 7101, 7105, 7199; Amendment M append-once, hash match, tamper detection, frozen text prefix hash; loader series equal table; unit rows deterministic and complete; mutation of phi or the rule changes verdict inputs; score_pred calibrated coverage about 0.80; Clopper-Pearson vs scipy; thinning consistency; calibration pipeline smoke and determinism; rehearsal summary has every criterion; null-world trend claims rarely fire; frozen dev files follow the selection rule; `analyze_final` chain on dev data.
`test_v6_golden.py` (2): golden regenerates bit-for-bit and its content is consistent.
No test touches registered data.

## 8. Commands
```
export PYTHONPATH=src
python -m rcl.cli generate --v6                         # dev 7001-7003 (60), 7099 (150)
python -m rcl.cli analyze  --v6 --dev --calibrate --workers 4
python -m rcl.cli analyze  --v6 --dev --learning  --workers 4
python -m rcl.cli analyze  --v6 --dev --rehearse  --workers 4   # registered procedure on dev worlds (smoke)
python -m rcl.cli analyze  --v6 --amend-m                       # done (2026-12-01)
python -m rcl.cli generate --v6 --final                         # done (data_v6/eval, not analysed)
python -m rcl.cli analyze  --v6 --final --workers 4             # THE registered run (reviser/rerunner)
PYTHONPATH=src python scripts/v6_golden.py                      # regenerate tests/golden_v6
```
After a bug fix that changes any number in `selection.json` or `mindata_rule.json` the dev study must be re-run and the amendment handled by the lead (the registered data already exist; the CLI `--final` check will refuse until the new hashes are in an amendment).

## 9. Limits and open points for the next agents
- The V-USE and V-HEAVY outcome in section 3 (item 1) is a real finding, not a bug (checked against the exact closed forms and with a direct Trail6 vs M1 comparison on one dev world); the lead should decide whether anything is amended before the registered run is analysed.
- The dev study is on 180 structured teachers; the rule at the grid corner has little resolution; the registered 500 teachers test it but cannot move it.
- The app can only show V-IMP (and only with the SYNTHETIC / EXPERIMENTAL wording of 20b section 14) unless the registered verdicts say otherwise; it must treat the verdict constants as "None = not shown on real data".
- Python and JS parity of the claims depends on the stream and string conventions in section 6 item 5; the golden file holds the first permutations and p-values.

## 10. Amendment A4 (2026-12-02, lead decision): shorter half-lives and a hard-window member in M1's grid
Text: `docs/20b_V6_PREREGISTRATION.md` 15.3 (written before the re-run); frozen numbers and hashes: 15.4. Only the candidate set of section 4 changed.

**Code (new members only).** `forecast_v6.py`: `WIN6 = "win6"`; `FC6["H_GRID_A4_EXTRA"] = (1.0, 2.0, "win6")`, `FC6["WINDOW_A4"] = 6`; `h_grid(a4=True)` = old grid then the A4 values (old values first, so ties keep the old one); `decay_weights(t_now, "win6")` = 1 for lag 0..5 else 0 (the same weeks as Trail6; the all-history reference `pi_all` and kappa, phi are M1's); `product_label(params)` = "simple recent-average forecast" when the selected H is `win6`, else "recent weeks, carried forward" (`display_forecast` returns it as `label`). `devstudy_v6.py`: `_combos(model, base, a4=True)`, `fit_family(..., a4)`, `calibrate(..., a4=True)` (writes an `amendment_a4` note into selection.json); `append_amendment_a4` (section 15.4, once, only after 15.3 exists); `check_amendment_m` now checks the A4 hashes (15.4) when present, otherwise those of 15.2, and refuses if 15.3 exists without 15.4; CLI `analyze --v6 --amend-a4 RESULTS.md`. M2a and M2b inherit the H grid because section 4 defines them with "M1's H and kappa". M3 and everything numerical for the old H values are untouched.
**Old behaviour unchanged (checked).** `calibrate(a4=False)` on the dev worlds reproduces the Amendment M `selection.json` byte for byte (sha256 4865fe32...). The v5 frozen files are unchanged; v5 and earlier v6 tests pass. The golden file differs from the old one only in `FC6`/`frozen` (new constants and the re-selected V-USE and V-HEAVY) and in the V-USE and V-HEAVY case entries; every V-IMP entry, the RNG blocks, baselines and claims are identical. New golden keys only: `models_a4` (M1 H=2, M1 win6, M2a win6 at phi 32) and `product_label` per target, for the JS port (`window.RCLFore6` must support H = "win6" as weight 1 for lag < 6).
**Old frozen files kept:** `results_v6/dev/amendment_m_archive/{selection,mindata_rule}.json`.

**Outcome on dev (same procedure, same selection window; mean exact log score per unit).**
| target | chosen (A4) | score | best baseline | chosen minus best baseline | before A4 |
|---|---|---|---|---|---|
| V-USE | M1, H = 2, kappa 2, phi 64 / 16 | -2.9352 | Trail6 -2.8883 | -0.0469 | M2a H 3: -0.060 |
| V-IMP | M2b (base M1), H 12, kappa 20, kappa_s 40, phi 64 / 64 | -1.0493 | AllMean -1.0545 | +0.0053 | unchanged |
| V-HEAVY | M2b (base M1), H = 2, kappa 6, kappa_s 40, phi 32 / 16 | -2.2069 | Trail6 -2.1378 | -0.0691 | M2b H 3: -0.074 |
**A4 does not rescue V-USE or V-HEAVY.** The hard-window member is NOT essentially Trail6 under M1's calibration: the all-history reference prior (kappa pseudo-sessions at the all-history share) is far from neutral when the last six weeks hold few sessions (the S-curve makes the all-history share stale), and the best win6 setting scores -2.9408 (V-USE, kappa 2) and -2.2488 (V-HEAVY, kappa 20) against -2.8883 and -2.1378 for Trail6, so it is never selected; H = 2 is. The statement in 15.3 that d is "about 0 by construction" for a selected hard-window member therefore did not materialise (nothing was selected as win6) and the specific member defined in A4 is about 0.05 nats worse than the baseline it was meant to mimic. Minimum-data search: the best feasible-looking points have d -0.017 (V-USE h 4), -0.021 (h 8), -0.011 (V-HEAVY h 4), -0.029 (h 8), all below the d >= 0 requirement, so the rule is "never" for both targets at both horizons, exactly as before. V-IMP rule: same as before (W 10, S8 15, R12 15; one step above the feasible W 8, S8 10, R12 10). Rehearsal of the registered procedure on the dev worlds: V-USE and V-HEAVY DROP-FORECAST at both horizons (rule never; below-rule units d -0.041 / -0.048 for V-USE and -0.020 / -0.080 for V-HEAVY at h 4 / 8); V-IMP KEEP-EXPERIMENTAL at both horizons (d +0.0035 / +0.0038, S1 fails, K1 R1 U1 N pass).
**What would actually give the lead the "simple recent-average" product** is a hard-window member whose reference prior is flat (Beta(1,1) as in Trail6, i.e. exactly Trail6 with its own phi), or equivalently simply allowing the baseline Trail6 as the product; that is a further amendment (A5) and was NOT made here. Its best verdict would be KEEP-EXPERIMENTAL via S2 (d = 0), never ADOPT.
**Commands:** `analyze --v6 --dev --calibrate`, `--learning`, `--rehearse` (delete `results_v6/dev/rehearsal/rows_*.csv.gz` first; the checkpoints are reused otherwise), `python scripts/v6_golden.py`, `analyze --v6 --amend-a4 results.md` (appended 15.4 once). Dev compute: calibrate 52 s, learning 52 s, rehearsal 15 s (M3 ensembles cached in `rehearsal/m3_*.npz`).
