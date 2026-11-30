# 13_ENERGY_KILLCHECK: Laplacian (Dirichlet) energy as a good-vs-bad discriminator, kill test

Research simulation. D1 and D2 are SYNTHETIC physics-based benchmarks; D3 is real public image data with SYNTHETIC injected faults. No real labelled-fault dataset was reachable, so nothing here is validated on real faults. Scope: new directory `biospectral/energy/` and this file; nothing else touched, nothing committed or pushed. Lessons carried over from docs/11 and docs/12: rule and datasets pre-registered before running (`energy/PREREGISTRATION.txt`), same split for every method, several seeds, label-shuffle null, no threshold loosened afterwards.

## Verdict: KILL (as a standalone discriminator; no CONTINUE-WITH-CHANGES niche was found)

Pre-registered rule: energy must beat the best simple baseline by AUROC +0.02 with a 95% CI excluding 0 on a majority (2 of 3) of datasets. Result: 0 of 3. The label-shuffle null passed (AUROC about 0.50 everywhere), so the pipeline is not leaking labels. Not claimed as new: graph-signal smoothness, Laplacian regularisation and Laplacian anomaly detection are established; this only tests usefulness.

## 1. Method

Scores (higher = worse, direction fixed in advance): E1 Dirichlet energy u^T L u (D2 also the c-weighted K[c0] version); E2 Rayleigh quotient u^T L u / u^T u; E3 one minus the energy fraction in the 8 lowest nontrivial Laplacian modes. The energy score used is whichever of E1-E3 has the best TRAIN AUROC. Baselines: B1 variance, B2 max neighbour difference, B3 max z-score of neighbour differences, B4 logistic regression and B5 random forest on 8 simple summary features (mean, var, skew, kurtosis, max, min, max grad, mean |grad|), B6 graph-free MLP (32 hidden units) on raw values. The "best baseline" is the one with the best train (5-fold out-of-fold for B4-B6) AUROC. Extra diagnostic X4/X5 = B4/B5 plus energy features.

Data (train 400 / test 400, 25% bad, 10 seeds, data regenerated per seed):
- D1 synthetic: sensor/power-grid-like potential on a random geometric graph (150 nodes, 12 low modes, log-normal amplitude nuisance, sensor noise); fault = offset on a connected 6-12 node patch.
- D2 synthetic: static deflection of a 20x20 clamped plate with nominal stiffness c0 (operator from `src/bsp/fv.py`), +-5% smooth drift, 0.4% measurement noise; fault = 25-45% stiffness loss on a 3-5 cell square.
- D3 real background: scipy `ascent` and `face` images (downloaded through the proxy), 24x24 patches, left-half train / right-half test; fault = injected scratch, dead-pixel cluster or jagged band.
Code: `energy/datasets.py`, `scores.py`, `run.py`, `figs.py`; results in `energy/results/summary.json`; tests in `energy/tests` (7 pass).

## 2. Results (test AUROC, mean of 10 seeds)

| | D1 | D2 | D3 |
|---|---|---|---|
| Energy (train-selected) | 0.686 (E1) | 0.52-0.55 (E1/E2) | 0.908 (E1) |
| Best unsupervised baseline (max grad / variance) | 0.675 | about 0.52 | 0.949 (max grad) |
| Random forest on summary features | 0.982 | 0.593 | 0.979 |
| Logistic regression | 0.747 | 0.645 | 0.964 |
| Graph-free MLP | 0.501 | 0.803 | 0.506 |
| Paired diff energy minus best (train-selected) baseline, 95% CI | -0.296 [-0.319,-0.272] | -0.257 [-0.275,-0.238] | -0.071 [-0.078,-0.064] |
| Same, AUPRC | -0.614 | -0.391 | -0.128 |
| Diff vs best unsupervised baseline | +0.010 [-0.002,+0.022] | +0.045 [+0.014,+0.077] | -0.041 [-0.050,-0.031] |
| Rule win? | no | no | no |

AUPRC chance level is 0.25. Label-shuffle null (energy AUROC): 0.502, 0.506, 0.507 for D1-D3, CIs cover 0.5. Adding energy features to RF/LR (X4/X5) changes AUROC by +0.00 to +0.04 (LR: D1 +0.011, D2 +0.016, D3 +0.008; RF: D1 +0.002, D2 +0.036, D3 +0.001): small, not part of the rule.

Noise sweep (multiplier 0.5 / 1 / 2 / 4; 5 seeds; energy | best unsupervised | best baseline): D1 0.68/0.69/0.66/0.59 | 0.67/0.68/0.67/0.60 | 1.00/0.98/0.87/0.61; D2 0.54 flat | 0.50 | 0.82/0.79/0.69/0.60; D3 0.90-0.91 flat | 0.95 | 0.98 flat. Figures: `energy/results/fig_auroc.png`, `fig_noise.png` (both stamped as research simulation / synthetic). At 4x noise D1 baselines fall to energy's level; they never fall below it. The D3 noise sweep is uninformative (noise 0.01 to 0.04 on a 0-1 scale is tiny compared with image texture).

Honest notes on the numbers:
- D1 RF reaching 0.98 is partly a generator artefact I found after the run: good fields are exactly zero-mean (low modes are orthogonal to the constant) while the patch offset shifts the mean, so the "mean" summary feature leaks the fault. Post-hoc check (`energy/exploratory_d1_mean.py`, exploratory, not part of the rule): without the mean feature RF drops to 0.768 and LR to 0.754, still above energy 0.686 by 0.08 (sd 0.025 over 10 seeds). The verdict does not change; the rule was not re-run or altered.
- D2 energy is near chance (0.52-0.55): a clamped-plate deflection is very smooth and a mild stiffness loss changes it little, so a global energy sum is dominated by load variation. The "+0.045 win" over the best unsupervised baseline is two near-chance scores, not a real win. The MLP (0.80) does find it.
- D2 c-weighted energy (0.519) did no better than unweighted (0.522).
- Supplementary, outside the rule: D1 with a smooth (low-mode amplitude) fault. Energy 0.60 and Rayleigh/high-mode fraction 0.27-0.28 (i.e. the pre-fixed direction is wrong: smooth faults make fields smoother, so a "rough = bad" energy score is anti-predictive); variance 0.68 wins. Energy is blind or backwards for smoothness-type faults, as expected.

## 3. Where energy equals what existing methods already do

- On a grid or graph, u^T L u is exactly the sum of squared neighbour differences (unit-tested). B2/B3 neighbour-difference scores, total variation and the first-difference "roughness" statistic in signal processing are the same object up to the norm (L1/L-infinity versus L2); on D3 max-gradient (L-infinity) beats the L2 sum because injected faults are sparse.
- The Rayleigh quotient is the graph-Fourier spectral centroid; the low-mode fraction is the standard graph low-pass / smoothness criterion (graph signal processing, Laplacian-regularised anomaly detection, Tikhonov regularisers).
- c-weighted energy is the strain-energy norm of structural damage-detection practice (mode-shape curvature, strain energy methods), using the nominal operator.
So it is a legitimate, training-free, essentially free-to-compute smoothness statistic, and a mildly useful extra feature, but no better than gradient scores.

## 4. Limitations

Two of three datasets are synthetic and their difficulty was set by me (no tuning toward either side, but not calibrated to real faults); D3's faults are injected. D1 mean leak (above). Supervised baselines are fairly strong given 400 training samples; energy had no training, which is the only point in its favour, and it gained no AUROC from that. Only one fault type per dataset (plus the smooth supplement); K=8 low modes fixed; D3 noise sweep weak; 10 seeds, CIs are t-intervals over seeds (test-sample bootstrap not run).

## 5. Partial wins, reported honestly

Energy ties the best unsupervised baseline on D1 (+0.010, CI includes 0) at essentially zero cost, and gives a free feature that adds +0.00 to +0.04 AUROC to a classifier. For smooth faults or noise-dominated regimes it has no edge. No niche large enough to justify CONTINUE-WITH-CHANGES under the pre-registered definition (it needed to beat unsupervised baselines on a majority AND tie supervised ones; it did neither).

## 6. Deviations from pre-registration

None to the rule, data or metrics. The pre-registration text had a clumsy offset-size sentence for D1 ("see code"); the frozen generator is `energy/datasets.py`. The pooled test-sample bootstrap check was not run. An early debugging fix (eigenmode cache key collision between datasets) was made before any reported run. The mean-leak diagnostic is post-hoc and labelled so.
