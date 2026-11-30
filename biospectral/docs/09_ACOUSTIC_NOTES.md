# 09_ACOUSTIC_NOTES: light acoustic prototype (Option 1)

Research simulation, nondimensional, not validated against experiment. 2D scalar model, constant-eta loss, no real materials, no fabrication constraints. Nothing here shows that a designed panel would work as a barrier. Not committed or pushed. `bsp` sources, `biospectral/tests` and the existing docs were not modified (a test hashes them before and after a run).

> **STATUS: HEADLINE SUPERSEDED (fix pass, docs/11).** The text below was written before the independent verification of docs/10. Every original number is kept and still reproduces; what changed is how they are read. The comparison in section 4 is against smooth and block random fields only, which are a different structure type from the optimised design (one soft island in a stiff matrix). Section 0 gives the revised conclusion, based on equal-volume random soft islands, translated copies of the design, and an optimiser-free direct search on the forced TL. Where section 4 to 7 wording conflicts with section 0, section 0 governs.

## 0. Revised headline (supersedes the original conclusion; research simulation, nondimensional, not validated against experiment)

**Verdict.** In this 2D scalar duct model the eigenvalue/IPR-optimised design does **not** separate from fair nulls or from direct search at contrast kappa = 10, and its advantage at kappa = 3 is modest and is not shown to come from localisation.

1. **The solver is sound** (verification section 3, unchanged; docs/10 re-checked PML, energy balance, reciprocity, convergence).
2. **Against 40 smooth/block random fields** the optimised design has the higher band-mean TL in all six (kappa, eta) cells, as reported in section 4. That null is weak: it has a different structure type (no soft island).
3. **Against 40 equal-volume random soft islands** (same structure type, mean(s) matched to 1e-10, random position/size/aspect/angle) the optimised design is **not separable at kappa = 10**: 6/40, 4/40, 4/40 islands reach its band-mean TL at eta = 0.01/0.05/0.1 (rank p 0.34/0.24/0.24). At kappa = 3 no island reaches it (0/40, p = 0.049, the floor for n = 40), and the margin over their median is 0.9 to 1.5 dB.
4. **Against the optimised design moved to random positions** (same size, contrast, nearly the same area): 14/40, 8/40, 8/40 translated copies reach it at kappa = 10 and 5/40 at kappa = 3 (rank p 0.29 to 0.73). Position alone is not what the eigenvalue/IPR objective gets right.
5. **Against an optimiser-free direct search** (random search over island position/size/aspect/angle/contrast, selected on the forced band-mean TL at eta = 0.05, 5 independent seeds, budgets of 60 and 300 candidate designs): at kappa = 10 the best-of-60 search matches or exceeds the optimised design in 1 to 2 of 5 seeds and the best-of-300 search in 3 to 4 of 5 seeds (eta = 0.05: median 5.95 and 6.59 dB vs 6.26 dB). At kappa = 3 random search of either family (island or smooth field) stays below the optimised design (0/5 at every budget, e.g. 2.49 to 2.64 vs 3.47 dB at eta = 0.05). Random search over smooth fields at kappa = 10 stays far below (3.45 and 4.10 dB), so what works is the soft-island structure, not the optimiser.
6. **What blocks sound is a soft-island resonance.** At kappa = 10 the optimised design's stop band is a single peak (omega = 5.28 to 5.31 in 7 of 8 starts, about 20 dB at eta = 0.05); islands found by random search have their peaks elsewhere (omega 6.8 to 9.7, median peak 12 dB for B = 60 and 15 dB for B = 300 at eta = 0.05). A designer who simply scans island position and size for TL reaches the same band-mean TL.
7. **Localisation (low-mode IPR) does not predict band TL within a design class.** Spearman rho within the random smooth/block ensemble is 0.11 to 0.28 (not significant), within the random-island ensemble at kappa = 10 it is 0.23 to 0.25 (p about 0.15), while at kappa = 3 it is 0.55 to 0.60 (p < 0.001). Pooled across all non-optimised design classes rho is 0.62 to 0.83 because soft-island structures have both high IPR and high TL: the correlation reflects structure type, not a localisation mechanism. Designs with alpha = 0 (no IPR objective) reach 4.6 to 5.3 dB at kappa = 10 (eta = 0.05), and lower-weight IPR objectives (alpha = 1e-4, 1e-3; 2 starts each) reach 6.3 to 7.3 dB, i.e. a small IPR weight may help by 1 to 2 dB over eigenvalue-only, but a 300-candidate TL search reaches 6.6 dB without it. n = 2 per level: not conclusive.
8. **The design is not locally TL-optimal at kappa = 10.** Shifting the island by 1 to 2 cells in y changes band TL (eta = 0.05, best start) between 4.57 (+2) and 7.25 (-2) dB around 6.04 dB; the objective is a proxy for TL in a differently terminated problem. At kappa = 3 the design is locally optimal against 1 to 2 cell shifts (3.37 to 3.47 vs 3.48).
9. **Effective sample size.** The 8 starts are not field-identical (5 distinct designs at kappa = 3 and 7 at kappa = 10 using a 10 % relative L2 tolerance) but are functionally near-identical (same stop-band peak, band TL spread 0.1 to 0.4 dB), and independent optimiser runs at other N differed by about 1.5 dB (docs/10). The rank p floor of 0.049 is set by the 40 random samples, not by the 8 starts.

Nothing here supports a claim of a better barrier, and the data do not justify the extra cost of the spectral-Laplacian optimiser (about 7 min of optimisation per run, against a few hundred forward TL evaluations for direct search) in this model.

Comparison tables (band-mean TL in dB, mean over 240 frequencies; generated from `results/full/summary.json`, recomputable from `spectra.npz`). Fair nulls:

| kappa | eta | optimised median [min, max], 8 starts | smooth+block random (40): median, n >= opt | equal-volume soft islands (40): median [IQR], max, n >= opt, rank p | optimised design translated (40): median, n >= opt |
|---|---|---|---|---|---|
| 3 | 0.01 | 1.67 [1.59, 1.76] | 0.76, 0/40 | 0.76 [0.63, 0.88], 0.98, 0/40, p = 0.049 | 1.32, 5/40 |
| 3 | 0.05 | 3.47 [3.39, 3.57] | 2.20, 0/40 | 2.32 [2.13, 2.43], 2.70, 0/40, p = 0.049 | 3.07, 5/40 |
| 3 | 0.1 | 5.67 [5.57, 5.78] | 3.98, 0/40 | 4.16 [3.97, 4.31], 4.78, 0/40, p = 0.049 | 5.15, 5/40 |
| 10 | 0.01 | 4.47 [4.33, 4.67] | 1.24, 0/40 | 3.27 [1.96, 3.94], 5.69, 6/40, p = 0.341 | 3.73, 14/40 |
| 10 | 0.05 | 6.26 [6.04, 6.54] | 2.45, 0/40 | 4.75 [3.42, 5.54], 7.27, 4/40, p = 0.244 | 5.28, 8/40 |
| 10 | 0.1 | 8.18 [7.83, 8.53] | 3.89, 0/40 | 6.35 [5.11, 7.32], 9.02, 4/40, p = 0.244 | 6.77, 8/40 |

Direct search (selected on the eta = 0.05 proxy, 96 frequencies; values are the 240-frequency band-mean TL of the selected design at each eta, so eta = 0.01 and 0.1 are out-of-sample; n seeds >= opt counts search seeds at or above the optimised median; 60 and 300 candidates = 5760 and 28800 single-frequency solves, about 1 and 5 minutes of 4-core wall time per seed batch):

| kappa | eta | optimised median | island search B = 60: median [min, max], n seeds >= opt | island search B = 300 | smooth-field search B = 60 | smooth-field search B = 300 |
|---|---|---|---|---|---|---|
| 3 | 0.01 | 1.67 | 0.91 [0.83, 0.94], 0/5 | 0.93 [0.90, 0.95], 0/5 | 1.08 [1.06, 1.33], 0/5 | 1.20 [1.12, 1.33], 0/5 |
| 3 | 0.05 | 3.47 | 2.49 [2.43, 2.53], 0/5 | 2.56 [2.50, 2.60], 0/5 | 2.53 [2.46, 2.72], 0/5 | 2.64 [2.55, 2.72], 0/5 |
| 3 | 0.1 | 5.67 | 4.40 [4.37, 4.46], 0/5 | 4.57 [4.39, 4.61], 0/5 | 4.30 [4.18, 4.49], 0/5 | 4.40 [4.30, 4.49], 0/5 |
| 10 | 0.01 | 4.47 | 4.22 [3.39, 5.50], 2/5 | 4.93 [4.44, 5.50], 4/5 | 2.41 [1.96, 2.87], 0/5 | 2.87 [2.81, 3.21], 0/5 |
| 10 | 0.05 | 6.26 | 5.95 [4.95, 7.03], 1/5 | 6.59 [5.97, 7.03], 4/5 | 3.45 [3.25, 4.00], 0/5 | 4.10 [3.98, 4.78], 0/5 |
| 10 | 0.1 | 8.18 | 7.77 [6.63, 8.65], 1/5 | 8.55 [7.68, 8.65], 3/5 | 4.72 [4.53, 5.35], 0/5 | 5.56 [5.34, 6.48], 0/5 |

Figures: `results/full/fig_fair_nulls_kappa{3,10}.png` (all design classes), `fig_tl_curves_kappa*.png` (now with the island band and the direct-search envelope). Decision rule fixed in `analysis.py`: the optimised design is credited with a fair-null advantage only if it is separable from both equal-volume nulls (rank p <= 0.05 and above their median) and every direct-search run ends below it; the result is False in all six cells (`summary.json`, `headline`).

## 1. What was built

New package `biospectral/acoustic/` (`src/acoustic`, `tests`, `results`) that imports `bsp` read-only.

| module | content |
|---|---|
| `forced.py` | frequency-domain forced Helmholtz solver, cell-centred FV (same harmonic-mean face rule as `bsp.fv`), banded complex direct solve (about 7 ms for 3.4k unknowns) |
| `tm1d.py` | analytic 1D layered-slab transfer matrix with complex modulus |
| `designs.py` | optimised designs (calls `bsp.stage2.optimise`, `uniform_targets`, `judge`, `baselines`), equal-volume random disorder, block-shuffle control, uniform |
| `pipeline.py`, `analysis.py` | band metrics, statistics, preregistered decision rules |
| `verify.py`, `plots.py`, `cli.py` | verification suite, figures (all stamped "research simulation, nondimensional, not validated against experiment"), CLI |

**Mapping.** `-div((1/rho) grad p) = (omega^2/K) p` with K = 1 and c = 1/rho in [kappa^-1/2, kappa^1/2] (bsp convention). The bsp stage-2 eigenproblem (Dirichlet sides, lambda = omega^2) is used unchanged for the optimiser; panel aspect Lx/Ly = 1.3 (as in stage 2). kappa in {3, 10}. kappa = 100 is not run: it is considered unmanufacturable as a smooth field (OPT_1 sec. 5), and bsp stage 2 already showed 25% (smooth) / 5% (blocks) of random baselines reaching an IPR at least as high as the optimised one there.

**Forced problem.** The panel (design c, Lx = 1.3125, Ly = 1) sits in a rigid-walled duct (Neumann top and bottom) between lossless c = 1 leads: `[PML][lead 0.5][panel][lead 0.5][PML]`. A y-uniform line source in the left lead launches a plane wave. This is a different boundary configuration from the Dirichlet-sided eigenproblem the design was optimised for (see limitations).

**Absorbing boundary: PML (not 1st-order ABC).** A one-way (1st-order) ABC is exact only at normal incidence, and the band (omega about 3.2 to 10) contains duct modes n = 1, 2, 3 (cutoffs n pi/Ly = 3.14, 6.28, 9.42), so oblique waves are present. Complex-coordinate stretch s(x) = 1 + (alpha_max - 1) xi^2 + i sigma0 xi^2/omega (sigma0 = 40, alpha_max = 6, thickness 0.5). The real part is needed: with a purely imaginary stretch the below-cutoff (evanescent) modes were returned from the far end at 14% amplitude (1.8 decay constant) and produced a spurious negative net flux at deep transmission minima (found in a quick run, then fixed). Transmission is the conserved power flux of propagating duct modes, normalised by a lossless uniform reference run: T = F/F_ref, TL = -10 log10 T.

**Damping.** Constant-eta complex bulk modulus K* = K(1 - i eta), e^{-i omega t}, in the panel only (mass-term factor m = 1/(1 - i eta)). eta in {0.01, 0.05, 0.1}. Band: omega in [0.8 omega_1, 1.05 omega_6] = [3.16, 10.02] (omega_1 to omega_6 of the uniform Dirichlet panel: 3.95, 5.73, 6.72, 7.84, 7.90, 9.54), 240 frequencies (48 in quick).

**Designs (per kappa).** (a) uniform c = 1, damped at each eta (the eigenvalue reference of the optimiser) and a uniform slab with the same mean c as the optimised designs; (b) optimised: stage-2 optimiser (eigenvalue targets within 1% on the design and 2x grid, IPR objective, alpha = 1e-2, N = 32, 8 starts, 120 iterations per beta stage); (c) 20 smooth + 20 block random disorder fields with mean(s) matched to the optimised designs (equal volume, bisection on a constant shift, tolerance 1e-6); (d) controls added beyond the brief: 20 block-shuffles of the best optimised design (identical value histogram, arrangement destroyed), and an alpha family (alpha = 0, 1e-4, 1e-3, 1e-1, 2 seeds each, eigenvalue-feasible ones kept) to get a spread of IPR at the same eigenvalue constraints. (e) added in the fix pass: 40 equal-volume random soft islands, 40 randomly translated copies of the best optimised design, and optimiser-free direct searches (random search over island parameters and over smooth fields, objective = band-mean TL at eta = 0.05 on a 96-frequency proxy, 5 seeds, budgets 60 and 300 candidates); modules `designs.py` (island and translated nulls) and `search.py`.

## 2. How to run

```
cd biospectral/acoustic
pip install numpy scipy matplotlib pytest
PYTHONPATH=src python -m acoustic.cli run --quick     # smoke test, about 25 s on 4 cores (35 s in the original version, before the fair-null stage)
PYTHONPATH=src python -m acoustic.cli run             # about 24 min on 4 cores with cached optimiser results (original: 7.6 min; the fair nulls and direct search add about 17 min)
PYTHONPATH=src python -m acoustic.cli verify          # solver verification only (<1 s)
python -m pytest -q                                   # fast suite (original: 20 tests, about 50 s; final counts in docs/11)
ADV_FULL=1 python -m pytest -q -rs                    # adds the slow adversarial probes
```
Outputs: `results/{full,quick}/summary.json, band_metrics.csv, spectra.npz, verification.json, fig_*.png`, optimiser results are cached in `design_cache/` (npz). Seed 0 default (`--seed`).

## 3. Verification (all pass; thresholds fixed before the final runs)

| check | result |
|---|---|
| PML power reflection, modes n = 0..3, omega from 3.5 to 9.8, omega >= 1.1 x cutoff, both ends | max 3.3e-6 (test bound 1e-4) |
| PML near cutoff (1.02 x cutoff, grazing) | 2.1e-3 to 3.4e-3 power reflection; below cutoff (0.95 x) evanescent return 0.4% (n = 2) to 6% (n = 1). Limitation, confined to narrow windows around omega = 3.14, 6.28, 9.42 |
| transfer-matrix agreement, uniform and two-layer (c = 3 | 0.5), eta = 0 and 0.05, N = 32 | max abs TL error 0.017 dB (uniform, eta 0.05), 0.055 dB (two-layer, eta 0), 0.036 dB (two-layer, eta 0.05); N = 64 test bound 0.03 dB |
| convergence order vs the analytic slab, N = 16..128 | 2.00 (all three cases); smooth 2D field vs N = 128 reference: order > 1.7 (test) |
| energy: eta = 0, F_left - F_right | 2e-15 relative; eta > 0: equals the independently computed dissipation omega^2 Im(m) integral |p|^2 to 2e-15 |
| uniform lossless slab | T = 1 to 1e-12 |
| reproducibility | same seed gives bitwise identical designs and spectra (test); different seed differs |

## 4. Results (full run, seed 0, `results/full/summary.json`): comparison against smooth/block random fields only

The random fields below are NOT the same structure type as the optimised design; see section 0 for the fair-null results. Numbers are unchanged from the original run (re-verified identical after the fix pass).

Higher TL is better. Band-averaged TL in dB (mean over 240 frequencies). Designed = 8 optimiser starts (spread across starts is 0.1 to 0.4 dB; functionally near-identical, but 5 (kappa 3) and 7 (kappa 10) distinct fields at 10 % tolerance, see section 0 item 9, so the effective number of independent designed samples is small and not well determined). Random = 40 equal-volume fields (20 smooth + 20 block).

| kappa | eta | designed median [min,max] | random median [IQR] | fraction of random >= designed | uniform c=1 | uniform equal-volume | block-shuffled median | rank p vs random | separable from uniform | OPT_1 kill criterion triggered |
|---|---|---|---|---|---|---|---|---|---|---|
| 3 | 0.01 | 1.67 [1.59,1.76] | 0.76 [0.69,0.84] | 0/40 | 0.38 | 0.37 | 0.53 | 0.049 | yes | no |
| 3 | 0.05 | 3.47 [3.39,3.57] | 2.20 [2.14,2.29] | 0/40 | 1.89 | 1.71 | 2.00 | 0.049 | yes | no |
| 3 | 0.1 | 5.67 [5.57,5.78] | 3.98 [3.90,4.10] | 0/40 | 3.75 | 3.37 | 3.81 | 0.049 | yes | no |
| 10 | 0.01 | 4.47 [4.33,4.67] | 1.24 [1.14,1.55] | 0/40 | 0.38 | 0.64 | 0.96 | 0.049 | yes | no |
| 10 | 0.05 | 6.26 [6.04,6.54] | 2.45 [2.32,2.79] | 0/40 | 1.89 | 1.61 | 2.29 | 0.049 | yes | no |
| 10 | 0.1 | 8.18 [7.83,8.53] | 3.89 [3.66,4.29] | 0/40 | 3.75 | 2.81 | 3.90 | 0.049 | yes | no |

Decision rules (fixed in `analysis.py` before the runs): "distinguishable from random" = two-sided rank p of the median designed value within the random sample <= 0.05; with 40 random samples the smallest attainable p is 2/41 = 0.049, so the rule is met only if no random field reaches the designed value. "Distinguishable from uniform" = |median designed - uniform| >= 1 dB (a stated practical-resolution assumption, not derived) and all designed samples on one side. Kill criterion triggered if either is not met.

Other metrics:

- **Median over frequency instead of mean** (robust to a single resonance). The designed advantage over the uniform slab and over the random median stays, but at eta = 0.01 one of the 40 random fields reaches the designed median at both kappa (rank p 0.098), so the kill criterion IS triggered at eta = 0.01 on this metric (kappa 3: designed 1.31 dB vs random 0.73 and uniform 0.38; kappa 10: 2.41 vs 1.18 and 0.38). At eta 0.05 and 0.1 it is not triggered (kappa 10, eta 0.1: designed 6.84, random 3.59, uniform 3.75).
- **Power-averaged TL, -10 log10 <T>**: same ordering as the dB mean (fraction of random >= designed 0/40 in all six cells).
- **Where the advantage comes from.** At kappa = 10 the optimised design has a broad stop-band peak of about 20 dB (eta 0.05) to 25 dB (eta 0.01) near omega 5.28 to 5.31 (7 of 8 starts; the 8th start peaks at 8.9; originally written as 5.3 to 5.5; the soft island driven near its resonance; |p| concentrates on the island, `fig_fields_kappa10.png`) and a second weaker one near 7.6; elsewhere in the band it is close to the random cloud (`fig_tl_curves_kappa10.png`). That is a resonant barrier: a stop band about 1 omega wide, not broadband attenuation. The peak is not at one of the three constrained Dirichlet eigenfrequencies (3.95, 5.73, 6.72), which came from a differently terminated problem; the design is not locally TL-optimal at kappa = 10 (section 0 item 8).
- **Decay of |p| (exponential-fit rate gamma across the panel, 1/length)**, median designed vs median random vs uniform: kappa 10: 0.47 vs 0.11 vs 0.03 (eta 0.01), 0.60 vs 0.21 vs 0.17 (0.05), 0.77 vs 0.32 vs 0.34 (0.1); fraction of random >= designed 0/40 in all three. kappa 3: designed is below random (-0.02 vs 0.08 at eta 0.01, 0.13 vs 0.21 at 0.05, 0.33 vs 0.36 at 0.1: designed decays less than random). Decay lengths 1/gamma are 1.3 to 2 panel-lengths at kappa = 10 and larger elsewhere: the panel is not several localisation lengths long, so this is an envelope fit over a short panel, not an Anderson-localisation length.
- **Does low-mode IPR predict band-averaged TL?** Within the random ensemble (n = 40; IPR range only 2.0 to 2.9): Spearman rho 0.22 to 0.28 at kappa = 3 and 0.11 to 0.15 at kappa = 10 (all p > 0.08): no detectable correlation, so the OPT_1 kill criterion "IPR does not correlate with broadband insertion loss across the random ensemble" IS met. Random + designed pooled: rho 0.48 to 0.58 (p < 1e-3), but this is two clusters (designed IPR 3.7 / 6.9 vs random about 2.3) and says nothing within a cluster. Across the alpha family (eigenvalue-feasible designs with different IPR weight; n = 6, three alpha levels with two starts each): rho 0.94 to 1.0 (p about 0.005), but at kappa = 10 the alpha = 0 designs (IPR 2.4 to 3.1, no localisation objective) already reach 4.6 to 5.3 dB at eta = 0.05 against 2.45 for random, so the advantage is not specifically a localisation effect. Mean of the lowest 3 modes' IPR: rho 0.03 to 0.22 (random), p > 0.16. Equal-volume mean c correlates weakly with TL at kappa = 10 (rho 0.28 to 0.37, p = 0.02 to 0.08).
- **Stage-2 acceptance (bsp `judge`, unchanged thresholds), per optimised start.** kappa = 10: all 8 starts pass (IPR 6.93 to 6.99 >= 6, > 2x median random, area80 <= 15%, above every sampled random baseline, eigenvalues within 1% on both grids). kappa = 3: all 8 fail (IPR 3.70 to 3.71 < 6; fails the 2x-median and area80 <= 15% criteria; it does exceed every random baseline, max 2.56). So at kappa = 3 the design is not "localised" by the stage-2 criteria yet still has the higher band TL.

## 5. Deviations and choices to know about

- Random baselines are equal-volume (mean s matched) as requested, which differs from bsp stage 2 (unmatched). The stage-2 acceptance reported above still uses bsp's own unmatched baselines.
- The optimiser uses a fixed alpha = 1e-2 and no Pareto sweep (bsp picked alpha by sweep). N = 32 (bsp: 40) for run time; refine = 2 so the 1% eigenvalue criterion holds on N and 2N.
- All eigen-feasible multi-starts are treated as designed samples, but they are near copies of one design; the rank-p floor and "n = 8" overstate independence. A fair statement is "a small cluster of near-identical optimised designs per kappa versus 40 random fields".
- Duct with rigid sides (Neumann) versus the Dirichlet-sided eigenproblem the optimiser targets: the eigenvalue and IPR objective are not the physical objective of the forced problem. This mismatch is built in to keep the stage-2 optimiser unmodified.
- The 1 dB uniform margin, the 0.05 rank level and the |rho| >= 0.3 correlation rule are conventions I fixed; the numbers are printed so another reader can apply other rules.
- Quick mode (2 starts, 6+6 random fields) cannot reach rank p <= 0.05 (floor 0.154), so its kill-criterion column reads "triggered" by construction. It is a smoke test only.
- Frequency sampling (delta omega about 0.03): originally flagged as a possible under-resolution at eta = 0.01. Corrected by docs/10: band means with 240 vs 480 vs 720 points agree to < 0.01 dB (optimised 4.351 vs 4.358 at kappa 10, eta 0.01); the sampling error is negligible.
- Added the PML real stretch after finding the evanescent-return problem; thresholds in the tests were set from the measured design (PML 1e-4 bound vs 3.3e-6 measured).

## 6. Limitations

2D scalar acoustic model only (no flexural or elastic waves); nondimensional (no Hz, no material values); constant-eta damping (real viscoelastic or porous loss is frequency dependent); no fabrication constraints (kappa = 10 as a smooth field with a sharp island is not shown to be manufacturable; kappa = 100 not run); duct with rigid sides and normal-incidence plane-wave excitation, not a free-field barrier or diffuse incidence; no 3D; finite-length leads and a PML that degrades within a few percent of mode cutoffs (reflection 2e-3 to 4e-3 at 1.02 x cutoff, 1.3e-2 to 1.5e-2 with a weaker PML; 10 % of the 240 band frequencies lie within 2 % of a cutoff at omega = 3.14, 6.28, 9.42, and TL there should not be read quantitatively; band means checked are unaffected to 0.01 dB); band mean uses 240 frequencies; the study compares one optimised design family against random fields, so the statistics are for this construction and not for optimisation in general; mesh dependence at the percent level in the design (N = 32) is as in bsp stage 2.

## 7. Honest belief about the acceptance criteria (revised; original text kept in 7a)

- Solver verification (convergence order 2, PML reflection, transfer-matrix agreement, energy balance, reproducibility, bsp untouched): pass.
- OPT_1 kill criterion 1 (designed separable from damped uniform and from equal-volume random in band TL): met against smooth/block fields and the damped uniform slab, but those are not the fair nulls. Against equal-volume soft islands, translated copies and direct search it is NOT met at kappa = 10 (section 0); at kappa = 3 the designed set is separable from islands and from random-search baselines but not from translated copies of itself (5/40 reach it). The flag `designed_useful` in `summary.json` refers only to the smooth/block comparison and carries a caveat string; the fair-null flag is `headline.*.designed_exceeds_fair_nulls` (False in all six cells).
- OPT_1 kill criterion 2 (IPR predicts broadband TL across the random ensemble): met as a kill within the random smooth/block ensemble and (kappa = 10) within random islands; IPR does correlate across structure classes, because soft islands raise both.
- bsp stage-2 localisation acceptance: passes at kappa = 10 and fails at kappa = 3 (IPR 3.7 < 6). At kappa = 3 the TL margin over the island null and random search therefore cannot be attributed to localisation as the stage-2 criteria define it.
- The damping-versus-localisation risk is only partly addressed: at eta = 0.1 uniform damping alone gives 3.75 dB; the designed gain over it is 1.9 (kappa 3) to 4.4 dB (kappa 10), but equal-volume soft islands found by random search give about the same gain. Whether anything survives frequency-dependent loss, real materials or 3D is unknown.
- Nothing here supports a claim of a better barrier.

## 7a. Original section 7 (superseded, kept for the record)


- Solver verification (convergence order 2, PML reflection, transfer-matrix agreement, energy balance, reproducibility, bsp untouched): pass.
- OPT_1 kill criterion 1 (designed separable from damped uniform and from equal-volume random in band TL): not triggered in this model at kappa 3 and 10 for all eta on the band-mean metric, but marginal in structure: the p-value sits at the floor of 0.049, the designed set is one design, and on the median-over-frequency metric it is triggered at eta = 0.01. Not a robust claim; I would not rest anything on it without independent optimiser runs and a finer frequency grid.
- OPT_1 kill criterion 2 (IPR predicts broadband TL across the random ensemble): met as a kill, i.e. IPR of the lowest mode does not predict TL within the random ensemble. The designed advantage is a resonance of a soft island, and the alpha = 0 designs already get most of it at kappa = 10.
- bsp stage-2 localisation acceptance: passes at kappa = 10, fails at kappa = 3.
- The damping-versus-localisation risk is only partly addressed: at eta = 0.1 uniform damping alone gives 3.75 dB and the designed gain over it is 1.9 (kappa 3) to 4.4 dB (kappa 10); at eta = 0.01 damping alone is 0.38 dB. Whether this survives realistic frequency-dependent loss, real materials or 3D is unknown.
- Nothing here supports a claim of a better barrier.

## 8. Corrections log (fix pass; details and evidence in docs/11)

| docs/10 defect | correction in this file |
|---|---|
| D1 fair null missing | section 0 (island and translated nulls), section 4 retitled |
| D2 no optimiser-free baseline | section 0 (direct search, two families, budgets 60 and 300, 5 seeds) |
| D3 effective sample size | section 0 item 9, section 4 and 5 wording |
| D4 objective is a proxy | section 0 item 8, section 4 |
| D5 peak frequency | section 4: 5.28 to 5.31 (7 of 8), 8.9 (1 of 8); original "5.3 to 5.5" noted |
| D6 frequency sampling | section 5: sampling error < 0.01 dB |
| D7 PML near cutoff | section 6: exposure 10 % of band within 2 % of a cutoff |
| D8 flags without caveat | section 7: which flag decides; `caveat` field in `summary.json` |
| D9 kappa = 3 localisation | sections 0 and 7 |
