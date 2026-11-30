# 12_COASTAL_KILLCHECK: eigen-targeted bathymetry design for harbor resonance, kill test

Research simulation, nondimensional, idealised; not validated against real harbor data. Scope: new directory `biospectral/coastal/` and this file. Nothing else was modified; nothing committed or pushed. Inputs read: docs/00, docs/scout/SCOUT_1_coastal.md, docs/11 (fair-null lessons: equal-volume nulls of the same structure class, translated copies, a direct-search baseline with the same budget, several seeds, thresholds fixed in advance).

## Verdict: KILL (for the claim that eigenvalue/mode targeting is a useful design objective here)

Under the pre-registered rule (`coastal/PREREGISTRATION.txt`, written before the optimiser runs), eigen-targeting beats neither equal-volume random bathymetry nor direct amplitude minimisation. The solver is sound and the lowest mode has Q about 4.5, so this is a result about the method, not a solver or damping failure. One caveat that is not a rescue: the physics question (can depth alone cut the in-band peak?) has a modest positive answer, found by the direct optimiser (about 9 percent).

## 1. Model and method

- Equation: `-div(h grad eta) - omega^2 eta - i omega sigma eta = b`, g = 1, sea depth 1 (wave speed 1), time dependence exp(-i omega t). Cell-centred finite volume, harmonic-mean face depth, no-flux walls. Same operator as the toolkit with c = h and lambda = omega^2/g.
- Geometry (fixed before the runs): harbor basin 1 x 1 (design region, 24 x 24 cells), a thin wall with a mouth of width 0.2 (5 cells) centred on the basin, open sea 3.0 wide x 1.25 long in front. Sea outer end and the two sea sides carry a first-order Sommerfeld (radiation) condition (sigma = 1/dx on boundary cells), applied to the scattered field. Forcing: unit-amplitude plane wave towards the harbor (total = incident + scattered). Response A(omega) = harbor rms |eta| divided by the closed-wall standing-wave amplitude (2 cos(omega dx/2)).
- Leaky modes: quadratic eigenproblem `(K - omega^2 - i omega S) eta = 0` linearised to a companion matrix, shift-invert sparse eigensolve; complex omega, Q = Re omega / (2 |Im omega|).
- Design field: depth h(x,y) in the harbor, bounds [0.5, 1.5], mean depth exactly 1.0 (equal volume, enforced by clip-and-shift bisection). Parametrised by a 5 x 5 cosine basis minus the constant (24 parameters).
- Objective: J = max over the incident band of A(omega); band = plus/minus 10 percent of the flat-basin peak (0.760), i.e. [0.684, 0.836], 12 design frequencies, 11 interleaved held-out frequencies (J_out). Flat basin J = 4.08.
- Optimisers (identical (1+4)-ES from the flat basin, 160 objective evaluations each, 5 seeds, about 14 to 18 s per run): (a1) eigen-detune: minimise sum over leaky modes of a Gaussian in (Re omega - band centre)/(band half-width + |Im omega|); (a2) eigen-localise: same weights times the mode's mouth-coupling ratio (mouth |eta|^2 / harbor mean |eta|^2, an IPR-type localisation measure) plus a small detune term; neither ever calls the forced solve; (d) direct: minimise J itself, no eigen step.
- Nulls: 100 random smooth bathymetries (random amplitude 0.3 to 3 times the basis scale), 100 random 6 x 6 block bathymetries (both equal-volume, in bounds), and for every optimised design 20 translated copies (edge-padded shifts up to 4 cells in y, 6 in x, volume re-projected), 20 copies with 10 percent per-cell noise, and the mirror image (physically equivalent, since the mouth is symmetric).
- Pre-registered rules: eigen "beats random" if its median J is below the 10th percentile of J in both random classes; "beats direct" if its median J is below direct's median and it wins at least 4 of 5 paired seeds; the better of the two eigen variants is used (generous to the idea). KILL if neither holds, or any solver check fails, or lowest-mode Q < 3. No threshold was changed after seeing results.

## 2. Solver validation (figure `coastal/results/fig_validation.png`)

| Check | Result | Threshold |
|---|---|---|
| Closed 1 x 1 basin vs exact omega = pi sqrt(m^2+n^2) | max rel error 0.16 % (nh 32), 0.04 % (nh 64); second order | < 1 % |
| 1D open end vs exact analytic (deep harbor h = 2 against sea h = 1, radiating, exact amplification), side radiation off | max rel error 3.0 % (nh 24), 1.4 % (nh 48); first order, from the first-order radiation condition | < 5 % |
| Eigen Q vs forced-response Q (peak frequency over FWHM of A^2), flat basin | eig omega = 0.7628 - 0.0852i, Q 4.47; forced peak 0.7596, Q 4.42; difference 1.3 % | < 10 % |
| Same check on 3 random bathymetries | Q_eig 4.89, 5.67, 4.98 vs Q_forced 4.83, 5.64, 4.92; peaks agree to 0.4 % | consistent |
| Lowest-mode Q | 4.47 (flat). Q vs mouth width 0.1 / 0.15 / 0.2 / 0.3 / 0.4: 6.4 / 5.1 / 4.5 / 4.0 / 3.6 | >= 3 |

Notes: (i) A first attempt with a sponge layer and a line source in a channel the same width as the harbor gave a lowest-mode Q of about 1 (radiation into a 1D channel does not spread) and a source/sponge normalisation error; it was replaced by the scattered-field Robin formulation above before any optimisation. A 1D channel as the sea is not a harbor; the open-sea geometry gives Q 4 to 6. (ii) Higher modes are strongly damped (omega 1.90 - 1.03i, Q 0.9; 2.56 - 1.03i, Q 1.2); only the lowest mode is a usable resonance. (iii) Sensitivity of the lowest mode: sea 5.0 x 1.5 gives omega 0.734, Q 4.1; nh 36 gives omega 0.751, Q 4.6 (about 3 percent frequency and 8 percent Q spread; the first-order side/outer condition for oblique waves is not exact). (iv) In the complex-omega analytic 1D case the exact mode (Im omega = -1.25) is not reproduced by a Robin/sponge eigenvalue far from the real axis; this is why the 1D check compares the forced response, not eigenvalues.

## 3. Results (figure `coastal/results/fig_response_and_nulls.png`, maps in `fig_bathymetry.png`)

Peak in-band amplification J (lower is better), flat basin 4.078:

| Method | J_in (5 seeds, or distribution) | median | J_out (held out) median | change vs flat |
|---|---|---|---|---|
| direct minimisation | 3.715 to 3.726 | 3.718 | 3.719 | -8.8 % |
| eigen-detune | 3.723, 4.519, 4.525, 4.527, 4.524 | 4.519 | 4.265 | +10.8 % |
| eigen-localise | 4.003 to 4.038 | 4.019 | 4.023 | -1.4 % |
| random smooth (n = 100) | min 3.81, 10th pct 3.92, median 4.17, max 4.88 | 4.173 | | +2.3 % |
| random blocks (n = 100) | min 3.86, 10th pct 3.98, median 4.13, max 4.55 | 4.131 | | +1.3 % |

Rule application: eigen-localise (the better variant, median 4.019) is not below the 10th percentile of either random class (3.92, 3.98); 24 % of random smooth and 17 % of random block draws are at least as good. Paired wins against direct: 0 of 5. Both conditions false, so KILL.

Further observations (all from `coastal/results/analysis.json`):
- Eigen-detune does what it is asked at the mode level (lowest mode moved from 0.763 to 0.685, the band edge, with Q rising from 4.5 to 5.6) but J rises 11 percent, because the resonance flank and a higher-Q peak remain in the band and J_wide (peak over 0.5 to 1.4 times the flat frequency) rises to 5.16 vs 4.08. This is the same failure the scout noted for Vela Luka dredging (eigen/Q reasoning raised the amplitude). 4 of 5 detune seeds ended there; seed 0 moved the mode up instead (0.806) and reached the direct optimum (3.723), so 1 of 5.
- Direct minimisation moves the mode up to omega 0.806 (Q 4.0, mouth coupling ratio 0.51), reaching about 3.72 in all five seeds (spread 0.3 percent), which suggests a floor set by the bounds, mouth and band rather than seed luck. Its gain over flat is only 8.8 percent.
- Copies: translated copies of the direct designs have median J 3.79 (0 of 100 as good as their own design); of eigen-localise designs median 4.00 (54 percent at least as good as the design, so the eigen-localise design is not special within its own neighbourhood); of eigen-detune 4.69 (4 percent as good). Mirror images reproduce J to 4 digits (symmetry check). 10 percent noise copies stay within 0.7 percent of the design for direct and eigen-localise.
- Cost: an eigen evaluation (0.10 s) is not cheaper than a forced evaluation of 12 frequencies (0.10 s) at this size, so the "cheap proxy" argument does not apply to 2D coarse grids either.
- Mode localisation: the IPR of the lowest mode over the harbor is 1.03 to 1.08 for all designs (essentially delocalised, since the bounded smooth depth cannot localise a mode), so the IPR objective has nothing to work with here.

## 4. Limitations

- Idealised nondimensional 2D geometry (thin-wall mouth, rectangular basin, flat sea). No friction, no nonlinearity, no real bathymetry, tide or tide-gauge validation. Only the lowest mode is a good resonance (Q about 4.5); Q 3.6 to 6.4 over mouth widths 0.4 to 0.1, so the Q >= 3 gate is passed with limited margin and the radiation Q is model-dependent (first-order radiation condition, finite sea, mouth discretised with 5 cells; 3 to 8 percent sensitivity to sea size and resolution).
- One band (plus/minus 10 percent), one objective (peak over the band), one geometry. Bounds [0.5, 1.5] and a smooth 24-parameter basis restrict what depth can do; the largest possible gain here is about 9 percent. Block-wise, breakwater, channel-mask and other design families were not tried; the random block class partly covers rougher designs.
- Eigen objectives are two hand-written variants and a simple (1+4)-ES with 160 evaluations; other variants (target specific mode frequencies, adjoint eigen gradients, constrained detune with explicit Q term) were not tried. The better of two variants was used for the rule, which favours the idea; it still fails. Five seeds and 100 draws per class give coarse p-values (about 0.01 resolution on the random classes).
- Evaluations are in-sample on a 12-frequency grid for the direct optimiser; out-of-sample J_out is reported and agrees to 0.2 percent for direct, 0.3 to 6 percent otherwise.
- Not tested: complex-valued mode shift under larger bounds, 3D effects, Bragg-type periodic bed designs, real sites (Vela Luka, Ciutadella).

## 5. Reproduction

```
cd biospectral/coastal
export OMP_NUM_THREADS=1            # important: avoids oversubscription with the process pool
python run_killcheck.py             # about 3 min on 4 cores; writes results/killcheck.json, designs.npz
python analyze.py                   # verdict and figures; writes results/analysis.json
python -m pytest -q                 # 7 tests, a few seconds
```
Seeds: optimisers 0 to 4; random smooth/blocks 1000 + index; copies 5000 + seed. Wall clock of the full run: 162 s.

## 6. Suggested next step if anyone wishes to continue

Not recommended on this evidence. If the harbor idea is pursued anyway, drop eigen targeting as the design objective and keep (i) the validated solver (`coastal/src/coastal/solver.py`), (ii) the direct amplitude objective with the fair nulls here, and (iii) a feasibility map of achievable peak reduction vs depth bounds and mouth width, which this check suggests is modest (under 10 percent at depth bounds of plus/minus 50 percent).
