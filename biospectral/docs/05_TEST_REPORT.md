# 05_TEST_REPORT (Tester output)

> SUPERSEDED NUMBERS: this is the pre-fix Tester report (131 passed / 9 failed, stage 1 error 5.19% at N=640, window 26/2000). After the Fixer: 139 passed / 1 failed, stage 1 converged error 1.6%, window 19/2000. See docs/06_FIX_LOG.md, docs/07_RELEASE.md and results/*/summary.json.

RESEARCH SIMULATION, not a medical device, parameters unverified. Nothing here shows that anything works on cancer. Passive barrier only; scalar anti-plane model; homogenised pores; no active cell remodelling. Wording rule: "I/we could not find prior work combining ...", never "novel/first". No source code was changed by the Tester; only `tests/test_adv_core.py` and `tests/test_adv_results.py` were added.

## 1. Full suite

Command: `cd biospectral && python -m pytest -q --durations=15` (includes the `slow` N=256 convergence test; no deselection).

| run | result | wall time |
|---|---|---|
| Builder tests only (12 files) | 89 passed, 0 failed | 93 s (under the 3 min budget; Builder's worry about budget did not materialise) |
| Builder tests + 51 adversarial tests | 131 passed, 9 failed (all 9 are adversarial tests that expose defects D1 to D8, below) | 114 s |

Slowest: `test_cli_smoke_tiny[stage2]` 23 s, stage 1 design fixture 23 s, stage 2 fixture 12 s, stage 3 CLI smoke 7 s.
The 9 failing adversarial tests are intentionally left red so that the Fixer has regression tests.

## 2. Acceptance criteria re-check (recomputed from saved files where possible)

| # | criterion | verdict | evidence |
|---|---|---|---|
| 4.1.1 | K symmetric, Neumann row sums 0, SPD | PASS | test_fv_operator; adversarial: odd/non-square grids symmetric to 1e-12, rows sum < 1e-10; contrast 1e-6..1e6 random checkerboard Dirichlet K symmetric and SPD |
| 4.1.2 | smooth order >= 1.9 | PASS | Builder test incl. slow N=256 passes (order 2.005) |
| 4.1.3 | discontinuous c order >= 0.9, flux continuity | PASS | test_fv_operator / test_convergence |
| 4.1.4 | mass conservation CN and BE | PASS | existing test; adversarial: variable cap, non-square 14x21, random D, theta 0.5 and 1.0, error < 1e-10 |
| 4.1.5 | point source vs K0 | PASS (with documented 5h lower radius) | Builder summary 0.56/0.28/0.21% at N=64/128/256; deviation from plan's 3h is in 02 R9 |
| 4.1.6 | long-time transient vs steady | PASS with deviation | Builder uses 20 tau_decay (10 tau cannot reach 1e-6); tolerance untouched |
| 4.1.7 | retardation slope | PASS | existing test |
| 4.1.8 | adjoint vs FD < 1e-5 | PASS | test_gradients |
| 4.1.9 | design hits target <= 5%, uniform baseline > 20% | PASS at design grid, FAIL on refinement | Recomputed from `results/stage1/design.npz`: Rx 62.874 vs 62.860 (0.02%), Ry 40.146 vs 40.231 (0.21%). Re-evaluated on finer grids with physically fixed filter radius: target error 0.2% (N=80), 2.6% (160), 4.3% (320), 5.19% (640): the design exploits discretisation (D2). True best uniform error is 21.95%, not the reported 25% (D8, minor), still > 20% so the baseline claim holds. |
| 4.1.10 | cap never violated | PASS for the pipeline as run; FAIL for API edge cases | Saved design: max p 1.70 <= 2.0 <= 3.0 - 1.0. 100% of 2500 sweep rows: window rows never reach d_squeeze. But `MaterialParams` accepts margin <= 0 (cap >= d_squeeze) and the cap can be mutated after validation (D1, D3) |
| 4.1.11 | grid independence < 3% (80 -> 160) | PASS, marginal, and not converged | 2.38% reproduced (Ry 40.146 -> 39.191). Continued refinement: 160->320 1.7%, 320->640 1.0% (Ry 38.14 at N=640): cumulative drift 5.0% and not yet flat. The 2-level test understates the mesh dependence (D2) |
| 4.2 CSV columns | PASS | all required columns plus extras present (2500 rows) |
| 4.2 scores in [0,1] | PASS | recomputed min/max for the four scores |
| 4.2 window definition and count | PASS | recomputed from the CSV: window = 26 rows of 2000 admissible; none among exploratory rows; matches summary (1.3%, CI 0.9-1.7%) |
| 4.2 reproducible CSV hash | PASS | sha256 f337bd26... matches summary; adversarial: same seed identical text, different seed differs; two CLI runs of `scale` identical apart from runtime |
| 4.2 reduced vs 2D within 5% (R) and 2% (nutrient) | INCONCLUSIVE | R agreement (<0.76%) is on uniform-s only; nutrient comparison uses the same h in 1D and 2D, so it tests code consistency, not the reduction (Builder admits this, 02 R11 permits it). Rated weak evidence (D9) |
| 4.2 plots + empty-window text | PASS | window slices, failure counts, rank-correlation figures exist and carry the label. Empty window not applicable (non-empty) |
| 4.3.1 eigenvalues vs analytic < 0.5%, order ~2; eigsh vs dense | PASS | existing tests; adversarial eigsh vs dense with log-normal contrast 24x31 agree < 1e-8; Neumann zero mode via eigsh path at N=33 flagged correctly |
| 4.3.2 M-orthonormal, IPR 2.25 | PASS | existing test; IPR(delta) = n, IPR(uniform) = 1 verified |
| 4.3.3 HF and IPR gradients vs FD | PASS | existing; adversarial: degenerate square-domain modes are detected, gradient returns zeros plus flag |
| 4.3.4 first 3 eigenvalues <= 1%, bounds | PASS at design grid N=40x52, NOT mesh-converged | Recomputed from the saved c for all three kappa: eigen errors < 1%, bounds exact. Rebuilding the kappa=100 design from theta on 2N / 4N: errors 0.4/0.7/0.9% (2N), 0.4/0.8/1.19% (4N, fails 1%). Targets are N=40 discrete eigenvalues (D6) |
| 4.3.5 localisation | kappa=3 NEGATIVE (honest); kappa=10 and 100 PASS as defined, with caveats | Recomputed IPR 3.74 / 7.04 / 22.83, area80 20.4% / 10.9% / 3.4% from saved npz (match summary to 1e-6). Median random baselines recomputed independently (kappa=100: 5.98). However 5 of 20 (25%) random smooth baselines at kappa=100 have IPR >= 22.83 (best 33.2): the optimiser did not beat random disorder at that contrast. The thresholds "IPR>=6" is about equal to the random median at kappa=100, so it does not discriminate (D5). Mode is a single soft island (known soft-defect mode) |
| 4.3.6 Pareto >= 8 points | PASS | 9 points per kappa; IPR nearly flat in alpha so the "trade-off" is weak (reported by Builder) |
| 4.3.7 scale check | PASS | f_11 numeric vs analytic 2.5e-5; 2236.07 Hz known case; Hz mapping 'nondim' vs 'si' agree to 1e-10 on a 32x42 rectangle (L_y scaling used correctly); f ~ sqrt(G), ~ 1/L; band edges labelled correctly; table 3x4 with band and damping labels. Pass is existence of table, as specified. Outcome depends on unverified eta (overdamped only if eta = 0.2 Pa s and L = 0.1 mm) |
| 4.4.1 static when k_cat=0 or E=0 | PASS | existing; adversarial S_hat = 0 gives X exactly 1 |
| 4.4.2 X monotone >= floor, G monotone | PASS | adversarial k_cat 1e-6 and 10 s^-1; max pore monotone; saved run X monotone and lambda_1 non-increasing |
| 4.4.3 cleavage ledger | PASS | rel diff 1.1e-15 (saved), < 1e-9 on adversarial runs |
| 4.4.4 dt halving < 2% | PASS | 0.15% / 0.007% reported; adversarial dt = 10, 5, 2.5 s: t_breach changes shrink and last change < 2% |
| 4.4.5 reporting and sensitivity | PASS | figure and summary.json contain all items (see D10 for a label glitch) |

## 3. Checks on specific claims

- Stage 2, kappa = 100: best random-smooth baseline IPR 33.2 beats the optimised 22.83 (confirmed from summary and recomputed). The Builder disclosed this; the "localized_claim_valid: True" flag in summary.json and the figure text block nevertheless print True without this caveat (D5).
- IPR claims: recomputed IPR and area80 from stored modes match. Sine-mode 2.25 holds. The IPR gradient and all-seed spread (22.76-22.83) show the optimiser is well converged.
- Stage 1b "pore size does not affect transport": CONFIRMED mechanically (changing pore_cap/pore_min from 2/1 um to 1.5/0.5 um leaves D_eff identical to 1e-12; only nm-scale pores below the mesh change it). So the squeeze-block score and the transport scores are decoupled by construction (R5); the window is determined by mesh size (an unverified (kT/G)^(1/3) relation), porosity and binding, and "cap" only matters through the squeeze flag. Not an artefact of a bug, but a model-structure result that must not be read as "small pores are harmless".
- Thin 2.4% grid-independence margin: reproduced, and it is real mesh dependence (D2).
- Window margin: in-window rows can have p_max within 0.27 um of the nuclear threshold (pore_tail_factor up to 1.5 pushes tail pores above the 1 um design margin) (D4).
- Stage 3: breach 875 s; t_breach varies by roughly an order of magnitude with k_cat and source rate; absolute times meaningless, as Builder states. Soft-hole eigenmodes (IPR peaking near 1600) are correctly caveated.
- Figures: all 11 PNGs (stage 1, 1b x2 + thin_L400 x2, stage 2 x3, scale check, stage 3) carry the red label "research simulation, not a medical device, parameters unverified | N unverified parameters used". Verified by pixel scan of the bottom strip and by visual inspection of 7 of them. The limitations line appears on the multi-panel figures but not on the 1b and scale-check figures (minor, D10). The unverified-count differs between figures (4 to 24), which is the count of parameters read by that stage, as designed; it could confuse (D10).
- Overstatement scan (docs 02-04, CLI output, figure text): no use of novel/first/proves/cures. The CLI prints the label first. Remaining issues: "best uniform design has 25% error" (D8); `localized_claim_valid=True` wording (D5); "workable window" in titles can be read as a statement about workable scaffolds although it is only a parameter-box fraction (D11, minor).

## 4. Defect list

| # | severity | description | reproduction |
|---|---|---|---|
| D1 | major | Pore-cap hard rule is bypassable: `MaterialParams` accepts `squeeze_margin_um <= 0`, so cap can equal or exceed the nuclear squeeze threshold (e.g. d=3, margin=-1, cap=4 passes). Acceptance 4.1.10 is "hard assert", but only margin > 0 is implicit. Same for `derive_cap`. | `python -m pytest tests/test_adv_core.py -k "negative_margin or zero_margin"` |
| D2 | major | Stage 1 design is not mesh-converged: reach error vs target grows 0.2% (N=80) to 2.6% (160), 4.3% (320), 5.19% (640) when the saved design is re-evaluated with fixed physical filter radius; criterion 4.1.9 (5%) fails at N=640 and criterion 4.1.11 only passes because it compares two levels. Likely cause: source blob sigma = 10 um is two cells at h = 5 um and a 3-cell strip is used for reach. The "5% hit" is a property of the N=80 discretisation. | `python -m pytest tests/test_adv_results.py -k grid_refinement_trend -s` (prints errors per N) |
| D3 | minor | `MaterialParams` is mutable: setting `pore_cap_um` after construction skips `check_cap`; `materials.pore_size` then returns p up to the new cap (10 um). | `pytest tests/test_adv_core.py -k mutation` |
| D4 | minor | In-window rows in stage 1b keep only 0.27 um margin to d_squeeze (min over 26 rows) because `p_max = cap * tail_factor`; the 1 um squeeze margin of the design is not enforced after the tail factor. | `pytest tests/test_adv_results.py -k window_margin` |
| D5 | major | Stage 2 localisation claim at kappa = 100: 25% (5/20) of random smooth baselines have IPR >= the optimised 22.83 (best 33.2), and the absolute threshold 6 is about the random median (5.98). `localized_claim_valid=True` is therefore a weak criterion and printed without caveat in summary.json and the stage 2 figure text. kappa = 10 passes (7.04 vs random max 3.0). The result is better described as "optimiser matches high-contrast random disorder, beats its median" | `pytest tests/test_adv_results.py -k vs_equal_volume -s` |
| D6 | minor | Stage 2 eigenvalue targets are the N=40 discrete uniform eigenvalues and the 1% test is mesh-dependent: rebuilt on 4N the third eigenvalue error is 1.19% (> 1%), up from 0.13%. Criterion 4.3.4 passes only at the design grid. | `pytest tests/test_adv_results.py -k stage2_grid_refinement` |
| D7 | minor | Stage 1b exploratory rows (`cap_admissible=0`) have `squeeze_blocked=1` in 67 rows, contradicting 02 R10 ("squeeze_blocked=0 by construction"). They are excluded from the window, so conclusions are unaffected, but the CSV column is misleading. | `pytest tests/test_adv_results.py -k exploratory_rows` |
| D8 | minor | "Best uniform design has 25% error" (summary.json, figure, 04) is the s=0.5 / 41-point scan value; the true best uniform error is 21.95% at s = 0.490. Criterion (> 20%) still passes, but the reported number is overstated and the plan's margin is thin (1.95 points). | `pytest tests/test_adv_results.py -k uniform_baseline` |
| D9 | minor | Stage 1b reduced-vs-2D validation is weak: nutrient check shares h and code between reduced and 2D (cannot fail); reach validated on uniform s only. Criterion marked INCONCLUSIVE. Disclosed by the Builder. | read `results/stage1b/summary.json` `validation_reduced_vs_2d` |
| D10 | minor | Label coverage inconsistent: limitations line missing on the stage 1b and scale-check figures; unverified-parameter count differs across figures (4, 5, 18, 22, 24); stage 3 sensitivity text lists "corner_slow=0: inf" with no explanation; stage 1b rank-correlation panel (Spearman vs composite min-score) shows `q_nutrient_demand` near 0 although viability is the dominant failure, so that panel is a poor sensitivity measure. | open the PNGs in `results/` |
| D11 | minor | Title "workable window" and window fractions (1.3%, 8.9% thin scaffold) can be read as feasibility of scaffolds; they are fractions of an unverified parameter box with an arbitrary target R* = 50 um. Already caveated in 04 but not in the figure titles. | open `results/stage1b/tradeoff_window_slices.png` |

Severity counts: blocker 0, major 3 (D1, D2, D5), minor 8 (D3, D4, D6, D7, D8, D9, D10, D11).

## 5. Reproduction commands

```
cd /home/user/GeoMarineAnalysis/biospectral
python -m pytest -q --durations=15                       # full suite (about 2 min), expect 9 red adversarial tests until fixed
python -m pytest -q tests/test_adv_core.py tests/test_adv_results.py -rf
python -m pytest -q tests/test_adv_results.py -k "grid_refinement_trend" -s
```

## 6. Verdict

Numerical core (FV operator, transport, eigen solver, gradients, scale check, stage 3 bookkeeping): PASS, with extra edge-case, reproducibility, unit-consistency and monotonicity tests all green. Stage 1b: PASS with weak reduction validation. Stage 2 and Stage 1: acceptance numbers are reproduced from the saved files, but both are mesh-dependent at the percent level (D2, D6) and the kappa = 100 localisation claim is not better than good random disorder (D5). Overall verdict: CONDITIONAL PASS. No blocker, but D1, D2 and D5 must be fixed or re-worded (never by loosening thresholds) before release; all scientific outcomes remain simulation-only, rest on 24 unverified parameters, and say nothing about efficacy on cancer.
