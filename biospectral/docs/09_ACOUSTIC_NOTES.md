# 09_ACOUSTIC_NOTES: light acoustic prototype (Option 1)

Research simulation, nondimensional, not validated against experiment. 2D scalar model, constant-eta loss, no real materials, no fabrication constraints. Nothing here shows that a designed panel would work as a barrier. Not committed or pushed. `bsp` sources, `biospectral/tests` and the existing docs were not modified (a test hashes them before and after a run).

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

**Absorbing boundary: PML (not first-order ABC).** A first-order ABC is exact only at normal incidence, and the band (omega about 3.2 to 10) contains duct modes n = 1, 2, 3 (cutoffs n pi/Ly = 3.14, 6.28, 9.42), so oblique waves are present. Complex-coordinate stretch s(x) = 1 + (alpha_max - 1) xi^2 + i sigma0 xi^2/omega (sigma0 = 40, alpha_max = 6, thickness 0.5). The real part is needed: with a purely imaginary stretch the below-cutoff (evanescent) modes were returned from the far end at 14% amplitude (1.8 decay constant) and produced a spurious negative net flux at deep transmission minima (found in a quick run, then fixed). Transmission is the conserved power flux of propagating duct modes, normalised by a lossless uniform reference run: T = F/F_ref, TL = -10 log10 T.

**Damping.** Constant-eta complex bulk modulus K* = K(1 - i eta), e^{-i omega t}, in the panel only (mass-term factor m = 1/(1 - i eta)). eta in {0.01, 0.05, 0.1}. Band: omega in [0.8 omega_1, 1.05 omega_6] = [3.16, 10.02] (omega_1..6 of the uniform Dirichlet panel: 3.95, 5.73, 6.72, 7.84, 7.90, 9.54), 240 frequencies (48 in quick).

**Designs (per kappa).** (a) uniform c = 1, damped at each eta (the eigenvalue reference of the optimiser) and a uniform slab with the same mean c as the optimised designs; (b) optimised: stage-2 optimiser (eigenvalue targets within 1% on the design and 2x grid, IPR objective, alpha = 1e-2, N = 32, 8 starts, 120 iterations per beta stage); (c) 20 smooth + 20 block random disorder fields with mean(s) matched to the optimised designs (equal volume, bisection on a constant shift, tolerance 1e-6); (d) controls added beyond the brief: 20 block-shuffles of the best optimised design (identical value histogram, arrangement destroyed), and an alpha family (alpha = 0, 1e-4, 1e-3, 1e-1, 2 seeds each, eigenvalue-feasible ones kept) to get a spread of IPR at the same eigenvalue constraints.

## 2. How to run

```
cd biospectral/acoustic
pip install numpy scipy matplotlib pytest
PYTHONPATH=src python -m acoustic.cli run --quick     # 35 s on 4 cores
PYTHONPATH=src python -m acoustic.cli run             # 7.6 min on 4 cores
PYTHONPATH=src python -m acoustic.cli verify          # solver verification only (<1 s)
python -m pytest -q                                   # 20 tests, about 50 s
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

## 4. Results (full run, seed 0, `results/full/summary.json`)

Higher TL is better. Band-averaged TL in dB (mean over 240 frequencies). Designed = 8 optimiser starts (spread across starts is 0.1 to 0.4 dB: they converge to essentially one design, so the effective number of independent designed samples is about 1). Random = 40 equal-volume fields (20 smooth + 20 block).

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
- **Where the advantage comes from.** At kappa = 10 the optimised design has a broad stop-band peak of about 20 dB (eta 0.05) to 25 dB (eta 0.01) near omega 5.3 to 5.5 (the soft island driven near its resonance; |p| concentrates on the island, `fig_fields_kappa10.png`) and a second weaker one near 7.6; elsewhere in the band it is close to the random cloud (`fig_tl_curves_kappa10.png`). That is a resonant barrier, narrowband, not broadband attenuation. The peak is not at one of the three constrained Dirichlet eigenfrequencies (3.95, 5.73, 6.72), which came from a differently terminated problem.
- **Decay of |p| (exponential-fit rate gamma across the panel, 1/length)**, median designed vs median random vs uniform: kappa 10: 0.47 vs 0.11 vs 0.03 (eta 0.01), 0.60 vs 0.21 vs 0.17 (0.05), 0.77 vs 0.32 vs 0.34 (0.1); fraction of random >= designed 0/40 in all three. kappa 3: designed is below random (-0.02 vs 0.08 at eta 0.01, 0.13 vs 0.21 at 0.05, 0.33 vs 0.36 at 0.1: designed decays less than random). Decay lengths 1/gamma are 1.3 to 2 panel-lengths at kappa = 10 and larger elsewhere: the panel is not several localisation lengths long, so this is an envelope fit over a short panel, not an Anderson-localisation length.
- **Does low-mode IPR predict band-averaged TL?** Within the random ensemble (n = 40; IPR range only 2.0 to 2.9): Spearman rho 0.22 to 0.28 at kappa = 3 and 0.11 to 0.15 at kappa = 10 (all p > 0.08): no detectable correlation, so the OPT_1 kill criterion "IPR does not correlate with broadband insertion loss across the random ensemble" IS met. Random + designed pooled: rho 0.48 to 0.58 (p < 1e-3), but this is two clusters (designed IPR 3.7 / 6.9 vs random about 2.3) and says nothing within a cluster. Across the alpha family (eigenvalue-feasible designs with different IPR weight; n = 6, three alpha levels with two starts each): rho 0.94 to 1.0 (p about 0.005), but at kappa = 10 the alpha = 0 designs (IPR 2.4 to 3.1, no localisation objective) already reach 4.6 to 5.3 dB at eta = 0.05 against 2.45 for random, so the advantage is not specifically a localisation effect. Mean of the lowest 3 modes' IPR: rho 0.03 to 0.22 (random), p > 0.16. Equal-volume mean c correlates weakly with TL at kappa = 10 (rho 0.28 to 0.37, p = 0.02 to 0.08).
- **Stage-2 acceptance (bsp `judge`, unchanged thresholds), per optimised start.** kappa = 10: all 8 starts pass (IPR 6.93 to 6.99 >= 6, > 2x median random, area80 <= 15%, above every sampled random baseline, eigenvalues within 1% on both grids). kappa = 3: all 8 fail (IPR 3.70 to 3.71 < 6; fails the 2x-median and area80 <= 15% criteria; it does exceed every random baseline, max 2.56). So at kappa = 3 the design is not "localised" by the stage-2 criteria yet still has the higher band TL.

## 5. Deviations and choices to know about

- Random baselines are equal-volume (mean s matched) as requested, which differs from bsp stage 2 (unmatched). The stage-2 acceptance reported above still uses bsp's own unmatched baselines.
- The optimiser uses a fixed alpha = 1e-2 and no Pareto sweep (bsp picked alpha by sweep). N = 32 (bsp: 40) for run time; refine = 2 so the 1% eigenvalue criterion holds on N and 2N.
- All eigen-feasible multi-starts are treated as designed samples, but they are near copies of one design; the rank-p floor and "n = 8" overstate independence. A fair statement is "one optimised design per kappa versus 40 random fields".
- Duct with rigid sides (Neumann) versus the Dirichlet-sided eigenproblem the optimiser targets: the eigenvalue and IPR objective are not the physical objective of the forced problem. This mismatch is built in to keep the stage-2 optimiser unmodified.
- The 1 dB uniform margin, the 0.05 rank level and the |rho| >= 0.3 correlation rule are conventions I fixed; the numbers are printed so another reader can apply other rules.
- Quick mode (2 starts, 6+6 random fields) cannot reach rank p <= 0.05 (floor 0.154), so its kill-criterion column reads "triggered" by construction. It is a smoke test only.
- Frequency sampling (delta omega about 0.03) under-resolves the narrowest resonances at eta = 0.01 (half-width about eta omega / 2 = 0.03); band means carry that sampling error. No convergence study of the band mean against n_freq was done.
- Added the PML real stretch after finding the evanescent-return problem; thresholds in the tests were set from the measured design (PML 1e-4 bound vs 3.3e-6 measured).

## 6. Limitations

2D scalar acoustic model only (no flexural or elastic waves); nondimensional (no Hz, no material values); constant-eta damping (real viscoelastic or porous loss is frequency dependent); no fabrication constraints (kappa = 10 as a smooth field with a sharp island is not shown to be manufacturable; kappa = 100 not run); duct with rigid sides and normal-incidence plane-wave excitation, not a free-field barrier or diffuse incidence; no 3D; finite-length leads and a PML that degrades within a few percent of mode cutoffs; band mean uses 240 frequencies; the study compares one optimised design family against random fields, so the statistics are for this construction and not for optimisation in general; mesh dependence at the percent level in the design (N = 32) is as in bsp stage 2.

## 7. Honest belief about the acceptance criteria

- Solver verification (convergence order 2, PML reflection, transfer-matrix agreement, energy balance, reproducibility, bsp untouched): pass.
- OPT_1 kill criterion 1 (designed separable from damped uniform and from equal-volume random in band TL): not triggered in this model at kappa 3 and 10 for all eta on the band-mean metric, but marginal in structure: the p-value sits at the floor of 0.049, the designed set is one design, and on the median-over-frequency metric it is triggered at eta = 0.01. Not a robust claim; I would not rest anything on it without independent optimiser runs and a finer frequency grid.
- OPT_1 kill criterion 2 (IPR predicts broadband TL across the random ensemble): met as a kill, i.e. IPR of the lowest mode does not predict TL within the random ensemble. The designed advantage is a resonance of a soft island, and the alpha = 0 designs already get most of it at kappa = 10.
- bsp stage-2 localisation acceptance: passes at kappa = 10, fails at kappa = 3.
- The damping-versus-localisation risk is only partly addressed: at eta = 0.1 uniform damping alone gives 3.75 dB and the designed gain over it is 1.9 (kappa 3) to 4.4 dB (kappa 10); at eta = 0.01 damping alone is 0.38 dB. Whether this survives realistic frequency-dependent loss, real materials or 3D is unknown.
- Nothing here supports a claim of a better barrier.
