# 04_BUILD_NOTES (Builder output)

**Research simulation, not a medical device, parameters unverified.** Nothing here shows that any scaffold, stiffness field or resonance limits cancer spread. The model is a passive barrier only (enzyme/nutrient/drug transport, linear elastic eigenmodes, crude enzymatic erosion). It uses a scalar anti-plane model (not full elasticity) and homogenised pores: the nm-scale gel mesh and um-scale pores are not resolved on the grid (h = 5 um in stage 1, 10 um in stage 1b); active nonlinear cell remodelling is out of scope. Wording rule kept: "I/we could not find prior work combining ...", never "novel/first".

All numbers below come from the runs in `biospectral/results/` (seed 0). No commit or push was made. I did not run the full suite as a final judge; individual test files were run during development (all passing at the time, see section 6).

## 1. What was built

Code: `biospectral/src/bsp/` (14 modules as planned + `parameters.json`):

| module | content |
|---|---|
| `units.py` | um/m, kPa/Pa converters, Stokes-Einstein helper |
| `params.py` | loads `parameters.json` (copy of the JSON block in 03). Code "Y" -> verified=True, "P"/"N" -> False. No parameter is "Y", so every parameter used is unverified. `PARAMS.n_unverified()` counts parameters actually read; `footer()` stamps it on plots. Dataclasses `MaterialParams, SoluteParams, EnzymeParams, ReachTarget, DegParams`; `check_cap`/`derive_cap` enforce `pore_cap <= d_squeeze - margin` (raises) |
| `grid.py` | `Grid(N, L, Nx=None)`, arrays (Ny, Nx) |
| `fv.py` | harmonic-mean FV operator, pointwise (h^-2 included), Neumann/Dirichlet (half-cell), `mass`, `bc_rhs`, `flux`, `dK_dc_apply` |
| `materials.py` | s -> p, eps, xi (gel mesh), Renkin hindrance with r_h = 0.5 min(p, xi), `fields()` with analytic derivatives, `contrast()` |
| `design_field.py` | theta -> bilinear -> Gaussian filter -> sigmoid; exact `vjp`; smoothed TV |
| `transport.py` | steady, theta-method transient (mass ledger), Michaelis-Menten nutrient Newton, analytic drug t90 |
| `stage1.py` | smoothed-reach objective, adjoint gradient, multi-seed L-BFGS-B with beta continuation, uniform baseline, grid re-evaluation, K0 image-sum check |
| `tradeoff.py` | stage 1b reduced-model sweep (radial 1D enzyme table, 1D slab nutrient Newton, analytic drug), scores, window stats, bootstrap CI, failure counts, Spearman, 2D slices, validation vs 2D |
| `spectral.py` | `eigen_solve` (eigsh shift-invert, dense for n <= 400 or `dense=True`), IPR, area/energy fractions, Hellmann-Feynman and exact bordered IPR gradient (20-mode version kept as diagnostic) |
| `stage2.py` | nondimensional localisation objective, multi-start, soft-inclusion initial guess, DE fallback (`optimise_de`), baselines (uniform, random smooth, random blocks, soft inclusion), verdict, Pareto sweep |
| `scale_check.py` | lambda -> Hz, f_11 analytic, regime table, Kelvin-Voigt and constant-loss-tangent damping, poroelastic indicator, required lengths |
| `degradation.py` | stage 3 (Lie splitting, CN, exact exponential X update, ledger, feedback on/off) |
| `viz.py` | every figure; each is stamped "research simulation, not a medical device, parameters unverified | N unverified parameters used" and the limitations line appears on the multi-panel result figures |
| `cli.py` | `stage1 stage1b stage2 scale stage3 all`, `--seed`, `--quick`, `--out` |

Tests: `biospectral/tests/` (12 files per plan, `conftest.py`, `pytest.ini` with the `slow` marker): test_fv_operator, test_convergence, test_transport, test_materials, test_gradients, test_stage1_design, test_tradeoff, test_spectral, test_stage2_design, test_scale_check, test_degradation, test_reproducibility.

## 2. How to run

```
pip install numpy scipy matplotlib pytest          # versions used: numpy 2.5.3, scipy 1.18.1, matplotlib 3.11.2, Python 3.13
cd biospectral/src
python -m bsp.cli stage1  --seed 0      # ~65 s
python -m bsp.cli stage1b --seed 0      # ~16 s
python -m bsp.cli stage2  --seed 0      # ~15 min (3 kappa pipelines in parallel processes)
python -m bsp.cli scale                 # ~2 s
python -m bsp.cli stage3  --seed 0      # ~2 min; uses results/stage1/design.npz and results/stage2/design_kappa100.npz if present
python -m bsp.cli all --quick --out /some/scratch/dir    # tiny smoke test of every stage (~40 s)
cd .. && python -m pytest -q                 # fast set;  python -m pytest -q -m slow  for the N=256 smooth-convergence test
```
Outputs go to `biospectral/results/{stage1,stage1b,stage2,scale_check,stage3}/` plus `params_resolved.json`. Each stage folder has `summary.json` and `run_meta.json` (seed, versions, runtime, label, unverified-parameter list). Figures: `stage1_design.png`, `tradeoff_window_slices.png`, `tradeoff_failures_sensitivity.png`, `stage2_kappa{3,10,100}.png`, `scale_regime_map.png`, `stage3_degradation.png`. CSV: `stage1b/sweep.csv` (+ `stage1b/thin_L400/sweep.csv`), `scale_check/regime_table.csv`.

Determinism: `np.random.default_rng(seed)` everywhere; `eigsh` is given a fixed start vector `v0` (otherwise ARPACK's random start made optimisation runs differ in the last bits; found by test_reproducibility).

## 3. Results (seed 0) and honest reading

**Stage 1 (enzyme reach, L = 400 um, N = 80, h = 5 um).** Anisotropic target Rx* = 62.9 um, Ry* = 40.2 um (1.25x and 0.8x the uniform s = 0.5 reach). Best of 5 seeds: relative errors 0.02% (x) and 0.21% (y), measured on the grid by interpolated threshold crossing; seeds 0..4 max errors 0.2%, 2.1%, 2.8%, 0.5%, 0.6%. Best uniform design has 25% error, so the spatially varying design is doing work. `cap_ok` true; max pore 1.70 um <= cap 2.0 um <= 3.0 - 1.0. Grid independence N=80 -> 160 (re-evaluated, filter radius scaled in cells): 2.4% change (criterion < 3%, a thin margin). K0 point-source check (single-cell source, images, r in [5h, 0.4L]): max relative error 0.56%, 0.28%, 0.21% at N = 64, 128, 256 (decreasing). Finding (design R5, reported, not hidden): the pore size p (um) does not influence transport at all, because p >> mesh size xi (3.4-16 nm); D_eff contrast (x620 between s=0 and s=1, reach contrast x22) comes from the nm mesh via the Renkin term for an MMP of r = 3.7 nm and from eps^b. Reach has a floor of about 27 um set by the source blob width (sigma = 10 um).

**Stage 1b (2000 admissible + 500 exploratory samples, L = 1000 um, oxygen).** Window is small but non-empty: 1.3% of admissible samples (26/2000), bootstrap 95% CI 0.9-1.7%; 2.2% (CI 1.0-3.6%) on the Stokes-Einstein-consistent subset. Binding constraint (most frequent sole failure): nutrient viability (234 sole failures vs 53 drug, 10 reach, 2 squeeze). Failure counts: viability 1865, drug 1562, reach 696, squeeze 91 (of 2000). Spearman rank correlation with the composite min-score is dominated by `r_drug_nm` (-0.68) and `K_bind_drug` (-0.25): large drugs (antibody-sized, r 5-50 nm) cannot pass an nm mesh of 3.4-16 nm. The squeeze constraint is almost never binding because the cap is a design variable (admissible by construction). Supplementary run with a thin scaffold (L = 400 um): window 8.9% (CI 7.6-10.1%); binding constraint drug transport. Reduced vs 2D validation (20 uniform-s samples): reach differs < 0.76% (criterion 5%); nutrient fraction identical (same h, tests code consistency); passes. The window values depend on unverified parameters and on the target R* = 50 um (itself a design target with no literature range); they say nothing about efficacy.

**Stage 2 (scalar anti-plane Dirichlet, N = 40 x 52, nondimensional, kappa = G_max/G_min).** See `results/stage2/summary.json` (section 5). First 3 eigenvalue errors all <= 1% in the picked design for every kappa (targets = uniform eigenvalues). Localisation verdict per kappa (IPR of mode 1; uniform = 2.25; thresholds IPR >= 6, >= 2x median of random-disorder baselines, 80% of energy in <= 15% area): kappa = 3: IPR 3.74, 1.6x random median, area80 = 20% -> NEGATIVE; kappa = 10: IPR 7.04, 2.8x, area80 = 10.9% -> thresholds met; kappa = 100: IPR 22.8, 3.8x, area80 = 3.4% -> thresholds met. Caveats that matter: (i) the optimiser's solution is a single soft island; a soft island supports a low-frequency local resonance, so "localisation" here is the well-known soft-defect mode, not a new effect; (ii) at kappa = 100 the best of 20 random-smooth baselines (IPR 33) exceeds the optimised design (22.8) even though the optimised design beats the median 3.8x; (iii) 03 reports single-gel contrast of ~1.5x (up to ~5 plausible), where only kappa = 3 (negative) is the closest tested case, and kappa = 10 and 100 need photopatterning or multi-material gels; (iv) IPR hardly depends on alpha (Pareto: IPR 22.6 -> 26.8 as the max eigenvalue error goes 0 -> 22%), i.e. the eigenvalue targets and the contrast bound set the result; the Pareto set has 9 points per kappa; (v) extra kappa = 100 target sets (0.7x, 1.5x scaled, gap) with 3 seeds and 100 iterations: 0.7x meets eigenvalues and IPR but is only 1.8x the random median (fails the 2x rule); 1.5x and gap miss the 1% eigenvalue tolerance (1.14% and 1.97%) -> not valid claims. A re-evaluation of each headline design on a 2N grid (not re-optimised) is stored under `refined_2N` (errors stay <= 1%).

**Scale check (SI).** f_11 numeric vs analytic 2.5e-5 relative error (N = 128); known case G = 10 kPa, rho = 1000, L = 1 mm gives 2236.07 Hz. Regime table (rho = 1020, unverified eta = 0.2 Pa s, tan delta = 0.1): of the 12 (G, L) cells 4 fall in 0.1-100 Hz (L >= 10 mm for G = 1 kPa, L = 100 mm for G = 10 and 100 kPa), 8 in 100 Hz-80 kHz, none in 80 kHz-0.67 MHz (that band needs L of order 10-100 um at G = 1-100 kPa; see `required_length_m` in summary.json). Kelvin-Voigt damping: overdamped only for L = 0.1 mm with G = 1 and 10 kPa (zeta = 4.4, 1.4); with a constant loss tangent 0.1 (zeta = 0.05) nothing is overdamped. So the verdict on overdamping depends entirely on the unverified viscosity model, as predicted in 03. Cell-scale 0.1-100 Hz rhythms are a framing assumption (not checked in 03). f * tau_poro >> 1 in all cells (undrained limit), indicator only.

**Stage 3 (N = 48, L = 400 um, t_end = 2e4 s).** Breach (max pore >= d_squeeze = 3 um, an unverified, swept threshold) at t = 875 s with feedback, 856 s with frozen coefficients; the reach with feedback grows to 114 / 90 um (x/y) versus 35 / 28 um with feedback off (positive feedback visible); lambda_k fall to ~0.6% of their initial values (a soft eroded region supports very low modes; IPR of mode 1 rises 25 -> 59, peaking ~1600 mid-run: that number reflects a mode confined to the soft hole, not a design property). Sensitivity of t_breach (3 values each): k_cat 1e-3 / 0.038 / 0.0725 -> 7543 / 863 / 615 s; K_bind_mmp 0 / 10 / 1000 -> 306 / 863 / 7718 s (a transient effect only, design R3); source rate 0.1 / 1 / 10 -> 2770 / 863 / 299 s; corners: 80 s and no breach within t_end. Absolute times are meaningless (source rate and k_cat/K_M substrate are unverified); only ordering and sign of the effects are meaningful. dt halving: t_breach changes 0.15%, lambda_1 drift 0.007% (criteria 2%). Cleavage ledger agrees to 1e-15; k_cat = 0 leaves X exactly 1.

## 4. Deviations from 02_DESIGN (with reasons)

1. Stage 1 domain L = 400 um, N = 80 (h = 5 um), not 1000 um / N = 100: at h = 10 um the enzyme length scale (tens of um) is under-resolved. Stage 1b keeps L = 1000 um (plus a thin-scaffold supplementary run at 400 um).
2. `src_sigma_um` = 10 um instead of 20 um: with 20 um the reach floor (~2.5 sigma = 50 um) equalled the nominal target and made smaller targets infeasible. It is an unverified design constant.
3. `materials.pore_size(s, mat=None)` takes the material (needed for the cap); `fields(s, mat, solute, enz)` takes an `EnzymeParams` as `enz`.
4. Stage 2 runs at N = 40 x 52 (design suggested 60-100) to keep 5 seeds x 3 kappas x Pareto affordable; analytic spectral checks run at N = 128; each headline design is re-evaluated at 2N.
5. Stage 1b: oxygen is the nutrient (the only species with a sourced per-cell uptake rate); D_nutrient swept over the O2 range 240-2700 um^2/s; `k_mmp_decay_s` and `bruggeman_exp` added to the sweep (dominant unknowns per 03); K_bind uses a log(1+K) mapping; `r_drug_nm` log-uniform 0.4-50 nm and D_drug from Stokes-Einstein of r_drug; `pore_min = min(1 um, 0.5 cap)`; nm mesh range 3.4-16 nm from the (unconfirmed) (kT/G)^(1/3) relation. Where the reduced model is invalid (`reduced_valid` = 0) the radial result is kept and flagged instead of a 2D N=64 solve (in this sweep all rows were valid). Reduced-vs-2D nutrient comparison uses the same h in 1D and 2D (tests code consistency, as R11 allows).
6. 4.1.6 test uses t = 20 tau_decay: 10 tau leaves exp(-10) = 4.5e-5 relative residual, which cannot meet the 1e-6 tolerance; the tolerance was not touched.
7. Stage 2 Pareto sweep uses 1 seed (seed 0 = soft-inclusion start) and 100 iterations per alpha; the headline design then re-runs 5 seeds at the largest alpha whose eigen-errors are <= 1%. The DE fallback is implemented (`optimise_de`, `use_de`) but was not needed and not run for headline results.
8. Stage 2 stiffness window is fixed to G in [1 kPa, kappa kPa] (a window inside the 1-100 kPa range of 03) and rho = 1020; `c_contrast_max` is only used as the swept kappa.
9. Stage 3: G0 from stage 2 (kappa = 100) is resampled (bilinear zoom) onto the stage-3 grid and does not preserve the 1.3 aspect; the porosity is held at its design value during erosion; `degradation.run` gained an `E0` option (used by the analytic test).
10. Stage 2 headline thresholds are reported in `summary.json` per kappa rather than asserted (as 02 section 14 specifies).

## 5. Reproducibility of the stage 2 run

Stage 2 was run twice (the second time after a figure/label fix and the fixed `eigsh` start vector); the verdict numbers for all three kappas were identical to all printed digits, so section 3 matches `results/stage2/summary.json`.

## 6. Acceptance criteria: my belief (Tester to verify independently)

Plan 4.1 (stage 1 and core): 1 pass (symmetry exactly 0; Neumann row sums < 1e-12). 2 pass (observed order 2.007 over N = 16..128, 2.005 over 16..256 [slow test]). 3 pass (order 2.00 for ratio 100; flux continuity < 1e-10). 4 pass (< 1e-10, CN and BE). 5 pass with the documented 5h lower radius (max error 0.21% at N = 256, decreasing). 6 pass (20 tau). 7 pass (log-log slope within 0.05; exact scaling for k = 0). 8 pass (worst relative error 1e-8 over 10 directions). 9 pass (0.02% / 0.21%, baseline 25%). 10 pass by construction and asserted. 11 pass but marginal (2.4% vs 3%).
Plan 4.2 (stage 1b): CSV columns fixed (+ extras); scores in [0,1]; same seed gives identical CSV hash; bootstrap CI; window slices, failure counts and rank-correlation figures; non-empty window reported with CI (an empty window is handled and tested via forced `R_target`). Validation within 5% / 2% passes (nutrient check is identical by construction).
Plan 4.3 (stage 2 / scale): 1 pass (max error 4.4e-4 over first 10 modes at N = 128; eigsh vs dense < 1e-8). 2 pass. 3 pass (HF and bordered IPR gradients < 1e-4 vs FD, stage-2 objective too). 4 pass for the headline design (first 3 eigenvalues <= 1%, bounds exact). 5: pass at kappa = 10 and 100 for the headline designs, FAIL (negative result) at kappa = 3 and for the 1.5x and gap target cases; caveats in section 3. 6 pass (9 Pareto points). 7 pass (table 3 x 4 with band and damping labels; numbers depend on unverified eta, tan delta).
Plan 4.4 (stage 3): 1 pass (X exactly 1), 2 pass, 3 pass (identity-level ledger), 4 pass (0.15% and 0.007% on the test grid), 5 pass (t_breach, R(t), lambda ratios, IPR(t), 9-point sensitivity table + 2 corners).

Likely Tester findings: the slow N = 256 convergence test was only run by hand; stage 1 grid independence margin is thin; the 20-mode truncated IPR gradient is a diagnostic only (the exact bordered gradient is the primary, per design R13); test runtime is dominated by fixtures (stage 1 design ~50 s, stage 2 quick ~80 s in the CLI smoke test), the suite is likely above the 3-minute budget on one CPU.

## 7. Known gaps

All 24 parameters used in stage 1b (and similar counts elsewhere) are unverified; `D_mmp`, `k_mmp_decay`, `K_bind`, `q_nutrient`, `eta_hydrogel` dominate the outcomes. Pore-size distribution tails are only represented by `pore_tail_factor`. The mesh-size/stiffness coupling (03 flag F2) is not modelled. The oncotripsy band (80 kHz-0.67 MHz) mixes a theory value and an experimental one (03 section 3). No model of cell migration; the squeeze cap is a constraint, and small pores may even favour the protease route.
