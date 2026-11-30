# 01_PLAN: Biospectral Laplacian Scaffold Prototype (Planner output)

Scope reminder (repeat in every downstream report): RESEARCH SIMULATION only. It is not a medical device and cannot show that anything works on cancer. It models only the passive barrier (enzyme/nutrient transport, early elastic response). Active nonlinear cell remodeling is out of scope and is a listed limitation. Wording rule: "I/we could not find prior work combining ..." never "novel/first".

## 0. Global decisions (all stages)

- Domain: 2D square [0,L]x[0,L], L = `L_domain_um` (default 1000 um). Uniform cell-centered grid nx = ny = N, h = L/N. Default N = 100 (stage 1/1b), 64 to 128 (stage 2). Convergence study uses N in {16,32,64,128,256}.
- Discretization: conservative finite volume (FV), 5-point stencil, face coefficient = HARMONIC mean of adjacent cell values (correct for discontinuous pores/stiffness, preserves flux continuity). Chosen over FEM: simpler, exactly mass conserving, symmetric, no mesh library dependency. FEM is explicitly out of scope; mention as future work.
- One operator, two uses: K[c] = -div(c grad .) (SPD with Dirichlet or after shift; PSD with Neumann), M = h^2 I (lumped). Stage 1 uses K[D_eff]; stage 2 uses K[c] with c = G/rho.
- BCs: Neumann (no flux) default; Dirichlet and mixed selectable per call via `bc` dict {left,right,bottom,top} in {"neumann","dirichlet"}.
- Linear solves: scipy.sparse CSC + `splu` (factor once, reuse). Time stepping: Crank-Nicolson (theta=0.5) default, implicit Euler optional; dt convergence tested.
- Eigen-solver: `scipy.sparse.linalg.eigsh(K, k, M=M, sigma=sigma, which="LM")` shift-invert (sigma slightly below 0 for Neumann, e.g. -1e-6*scale), k = 12 to 30. Dense `numpy.linalg.eigh` only for N <= 24 validation.
- Optimizer: `scipy.optimize.minimize(method="L-BFGS-B")` with box bounds and analytic (adjoint / Hellmann-Feynman) gradients, each verified against central finite differences. Multi-start (>= 5 seeds, seeded `numpy.random.default_rng`). Fallback for rough objectives: `scipy.optimize.differential_evolution` on <= 20 design coefficients.
- Design parameterization: reduced coefficients theta (cosine basis or coarse Q x Q bilinear grid, Q default 10) -> latent field -> Helmholtz/Gaussian filter (radius `filter_radius_cells`, default 2) -> sigmoid projection to s(x,y) in [0,1]. Reduces dimension, kills checkerboards, and enforces bounds by construction.
- Determinism: every script takes `--seed` (default 0); all outputs written under `biospectral/results/<stage>/` as .npz/.csv/.png plus a `run_meta.json` (git-independent: params, seed, versions, runtime).
- Units: SI inside the code for stage 2/3; um and s inside stage 1/1b. Each module states units in docstrings; conversion helpers live in `units.py` only.

## 1. File layout

```
biospectral/src/bsp/
  __init__.py
  units.py            unit constants and converters (um<->m, kPa<->Pa, mM<->mol/m3)
  params.py           dataclasses with the EXACT names of section 5; loads ranges/values from results/params_resolved.json (written from 03_PARAMETERS.md by Builder via a small parser) with built-in defaults flagged `verified=False`
  grid.py             Grid(N, L), cell centers, index helpers, boundary masks
  fv.py               assemble_K(c, grid, bc) -> csc; mass(grid); flux(u,c,grid); dK_dc_apply(u,v,grid) (bilinear form for gradients)
  materials.py        s -> pore size p, porosity eps, D_eff, hindrance (Renkin), retardation R; G(X), pore growth (stage 3)
  design_field.py     theta -> filtered/projected s(x,y); chain-rule Jacobian-vector products
  transport.py        steady_state(D, k, source), transient(D, R, k, source, t_end, dt), nutrient (Michaelis-Menten via Newton), drug
  stage1.py           objectives (smoothed spread area, directional reach), adjoint gradient, run_design()
  tradeoff.py         stage 1b sweep (Latin hypercube + grid slices), scores, window extraction
  spectral.py         eigen_solve(c, k), IPR, localization region energy, eigenvalue/IPR gradients
  stage2.py           run_localization(): target eigenvalues + IPR objective, baselines
  scale_check.py      lambda -> Hz, damping/overdamping, size-vs-frequency regime map
  degradation.py      stage 3 coupled enzyme + crosslink/stiffness loss
  viz.py              all matplotlib plots (no plotting in numerical modules)
  cli.py              argparse entry points: stage1, stage1b, stage2, scale, stage3, all
biospectral/tests/
  conftest.py         adds ../src to sys.path, fixtures (small grids), fixed seeds
  test_fv_operator.py       symmetry, row sums, harmonic-mean flux continuity, Neumann null space
  test_convergence.py       manufactured solution order, K0 point-source check, eigenvalue order
  test_transport.py         mass conservation, steady vs long-time transient, retardation scaling
  test_materials.py         monotonicity, Renkin limits, bounds, cap enforcement
  test_gradients.py         adjoint and Hellmann-Feynman vs finite differences (all objectives)
  test_stage1_design.py     target reach hit, cap never violated, uniform baseline comparison
  test_tradeoff.py          score ranges in [0,1], monotone sanity, empty-window handling, reproducibility
  test_spectral.py          eigenvalues vs analytic rectangle, IPR of sine mode = 2.25, orthonormality
  test_stage2_design.py     eigenvalue match and IPR thresholds, bounds respected
  test_scale_check.py       dimensional analysis, known-case Hz values
  test_degradation.py       monotone decay, mass/crosslink conservation, dt convergence, feedback sign
  test_reproducibility.py   same seed same output (hash of arrays); cli smoke tests with tiny grids
biospectral/results/        stage1/, stage1b/, stage2/, scale_check/, stage3/, params_resolved.json
```

Test speed budget: whole suite < 3 min on one CPU (tiny grids N <= 48 except dedicated convergence test, which is marked `@pytest.mark.slow` and run by Tester explicitly).

## 2. Interfaces (signatures are binding; Designer may refine in 02_DESIGN.md, then they are frozen)

- `Grid(N:int, L:float)` attrs: `N,h,L,xc,yc` (1D centers), `X,Y` (meshgrid, shape (N,N), row = y index), `n=N*N`; `idx(i,j)=j*N+i`.
- `assemble_K(c:ndarray(N,N), grid, bc:dict) -> scipy.sparse.csc_matrix` (K includes h^-2 scaling so K u ~ -div(c grad u) pointwise; Dirichlet via row elimination to keep symmetry).
- `mass(grid) -> csc (h^2 I)`.
- `eigen_solve(c, grid, bc, k, sigma=None) -> (lam:ndarray(k), U:ndarray(n,k))` M-orthonormal, ascending, Neumann zero mode returned and flagged.
- `ipr(u, grid) -> float`: IPR_norm = A * sum(u^4 h^2) / (sum(u^2 h^2))^2 (area-normalized so uniform mode = 1, sine mode (1,1) = 2.25, fully delta-like = n). `energy_fraction_in_region(u, mask)`.
- `D_eff(s, mat:MaterialParams, solute:SoluteParams) -> ndarray(N,N)`; `pore_size(s) -> um` obeying `pore_min_um <= p <= pore_cap_um` for any s in [0,1].
- `steady_state(D, k_decay, source, grid, bc, R=1) -> E`; `transient(...) -> (t, E_hist, mass_hist)`.
- `stage1.run_design(target:ReachTarget, mat, enzyme, seed) -> DesignResult(s, theta, E, J_hist, reach, cap_ok, baseline)`.
- `tradeoff.run_sweep(ranges:dict, n_samples, seed) -> pandas-free DataFrame-like (dict of arrays) saved as CSV` with columns in section 4.2.
- `stage2.run_localization(targets:list[float], mode_index:int, bounds, seed) -> LocResult(c, lam, U, ipr, history, baselines)`.
- `scale_check.freq_hz(lam, G_Pa, rho, L_m, scheme) -> Hz`; `regime_map(G_range, L_range) -> arrays`.
- `degradation.run(design_s, enzyme, mat, t_end, dt) -> DegResult(t, X(x,y,t snapshots), G, p, E_mass, reach(t), t_breach, lam_hist, ipr_hist)`.
- numpy only crosses module boundaries (no pandas dependency); matplotlib only in `viz.py`.

## 3. Numerical methods per stage

### Stage 1: enzyme reach design
Model (steady): -div(D_eff grad E) + k_mmp_decay * E = S * delta(x - x_src) (source = Gaussian blob of width 2h, total rate `mmp_source_rate`, placed at left-center "invasive front" or domain center; configurable). Transient: R_bind * dE/dt = div(D_eff grad E) - k E + source, R_bind = 1 + `K_bind_mmp` (linear equilibrium binding; R multiplies mass, D_eff also lowered by hindrance). D_eff = D_free * eps^`bruggeman_exp` * H(r_solute/r_mesh), H = Renkin partitioning (1-l)^2 (1 - 2.104 l + 2.09 l^3 - 0.95 l^5), l = r_solute/r_pore_eff clipped to <= 0.95. Pore size p(s) = pore_min_um + s (pore_cap_um - pore_min_um); eps(s) = eps_min + s (eps_max - eps_min).
Design goal: reach target. Smoothed reach area A_s = sum sigma((E - `E_thr_rel`*max E)/w) h^2, w = 0.05 E_thr. Anisotropic variant: reach along +x equals `spread_target_um`, reach along +y equals `spread_target_y_um` (forces spatially varying c; a uniform D cannot satisfy both). Objective J = (R_x/R_x* - 1)^2 + (R_y/R_y* - 1)^2 + `reg_tv` * TV(s). Reach R measured along axes as the farthest cell with E >= E_thr (reporting) and as smoothed integral (optimizing).
Gradient: self-adjoint steady problem, dJ/dD_e = -(grad lambda . grad E)_e h^2 with K lambda = dJ/dE; chain through materials and design_field.
Cap rule: cap enforced by construction (sigmoid bound), and cross-checked after every run: `max(p) <= pore_cap_um` AND `pore_cap_um <= d_nucleus_squeeze_um - squeeze_margin_um`.
Also report analytic check: uniform D, point source 2D -> E = S/(2 pi D) K0(r/ell), ell = sqrt(D/k).

### Stage 1b: trade-off map
Sample (Latin hypercube, n >= 2000, plus 2D grid slices for plotting) over: `d_nucleus_squeeze_um`, `pore_cap_um` (fraction of squeeze threshold), `eps_max`, `D_mmp_free_um2_s`, `D_nutrient_free_um2_s`, `R_bind` for enzyme and drug, `q_nutrient_demand`, `r_mmp_nm`, `r_drug_nm`. For each sample run a REDUCED (1D radial or uniform-design) solve, not the full optimizer (cost), and a handful of full 2D spot checks (n = 20) that must agree within 5% with the reduced scores (validation of the reduction).
Scores (all in [0,1]):
- `score_squeeze_block` = clip((d_squeeze - p_max)/d_squeeze, 0, 1) * 1[p_max < d_squeeze]; binary flag `squeeze_blocked`.
- `score_enzyme_reach_match` = exp(-((R - R*)/(0.25 R*))^2).
- `score_nutrient` = fraction of scaffold area with nutrient >= `nutrient_crit_frac`*boundary value at steady state with uptake `q_nutrient_demand` (Michaelis-Menten); `viability_ok` = score_nutrient >= 0.9.
- `score_drug` = 1 - clip(t_90 / `drug_time_budget_s`, 0, 1) (time for drug at scaffold midpoint to reach 90% of boundary value).
- Workable window = squeeze_blocked AND viability_ok AND score_drug >= 0.5 AND score_enzyme_reach_match >= 0.5. Outputs: window volume fraction of sweep box, 2D slices (pore_cap vs D_nutrient, pore_cap vs binding), Sobol-free sensitivity (rank correlation). Empty window = valid negative result; report which constraint binds most often (count of samples failing each).
Honest expectation to be tested, not assumed: small solutes (oxygen, glucose, r < 1 nm) are barely hindered by micron pores, so the trade-off may be dominated by porosity/tortuosity and binding, not pore size; large solutes (antibodies, nanoparticles, r 5 to 50 nm) may fail. Do not pre-judge.

### Stage 2: mechanical localization
Operator: -div(c grad u) = lambda u, c(x,y) = G(x,y)/rho [m^2/s^2], u = out-of-plane (anti-plane shear) displacement; scalar analogue of shear wave; Dirichlet on all sides (clamped scaffold) default, Neumann optional. Stiffness bounds G in [`G_min_kPa`, `G_max_kPa`], contrast `c_contrast_max` = G_max/G_min <= 100 (swept {3, 10, 100}); optional uniform-volume constraint mean(c) = c_mean (penalty).
Objective for target mode j: J = sum_k w_k ((lam_k - lam_k*)/lam_k*)^2 - alpha * IPR_norm(u_j) + beta * penalty. Targets lam* chosen as (i) shifted copies of the uniform-case lam_k (scaled by 0.7, 1.0, 1.5) and (ii) a nonuniform spacing requiring a gap. Gradients: Hellmann-Feynman dlam_j/dc_e = h^2 * (grad u_j)_e^2-type bilinear form (u^T dK/dc_e u, M-normalized); IPR gradient via truncated eigenvector perturbation (nearest m = 20 modes) with degeneracy guard (skip pairs with |lam_i - lam_j| < 1e-6 lam_j); verified vs FD. If L-BFGS-B stalls, fall back to multi-start + differential_evolution on <= 20 coefficients.
Baselines (mandatory for credibility): (a) uniform c, (b) random smooth c (Anderson-like disorder, 20 seeds) at same contrast, (c) single-inclusion stiff/soft defect (hand design). Claim of "optimized localization" is only valid if it beats (b) median by the thresholds below.
Scale check (`scale_check.py`): lam [m^-2 * m^2/s^2 = s^-2] with L_m physical size: f = sqrt(lam)/(2 pi). Analytic anchor: uniform square Dirichlet f_11 = (c_s/ (sqrt2 L)) with c_s = sqrt(G/rho). Reachable regime table for G in {1,10,100} kPa, L in {0.1, 1, 10, 100} mm. Damping: Kelvin-Voigt loss: zeta = omega eta/(2 G) (`eta_hydrogel_Pa_s`), Q = 1/(2 zeta), overdamped if zeta >= 1; poroelastic relaxation time tau_p = L^2/(`k_perm_m2`*G/`mu_fluid_Pa_s`) compared to 1/f; comparison against cell-scale 0.1 to 100 Hz band and ultrasound band 80 kHz to 0.67 MHz (oncotripsy). Report honestly which (L, G) pairs even land in either band and whether Q > 1 there. Expectation to test: mm-scale gels sit at ~0.1 to several kHz, far from 0.1 to 100 Hz unless L ~ cm to dm, and far below 80 kHz unless L ~ 10 to 100 um; heavy damping likely.

### Stage 3: degradation
State: crosslink fraction X(x,y,t) in [X_floor,1], enzyme E (transient solve from stage 1 operator). dX/dt = -`k_cat_mmp` * E * X / (`K_M_mmp` + E) (Michaelis-Menten, enzyme consumed negligibly; optional enzyme loss term `enzyme_sink_per_cleavage` default 0, flagged). G = G0 * X^`alpha_G`; mesh/pore growth p = p0 * X^(-`beta_pore`) (rubber-elasticity-like, beta_pore ~ 1/3 to be verified), capped physically at `pore_max_phys_um`; D_eff updated from new p and eps each step (operator splitting, dt <= 0.1*min(tau_diff, tau_cleave)). Outputs: t_breach (first time max p >= d_nucleus_squeeze_um), reach R(t), eigenvalue drift lam_k(t)/lam_k(0), IPR(t) from stage 2 design remapped via G(X). Positive feedback (erosion raises D which raises reach) must be visible; sensitivity of t_breach to k_cat_mmp, K_bind_mmp, mmp_source_rate. Time-step halving changes t_breach < 2%.

## 4. Acceptance criteria (measurable; Tester verifies, Release verifier re-checks)

### 4.1 Stage 1 and numerical core
1. `assemble_K` symmetric to 1e-14 (max abs of K-K^T); Neumann row sums = 0 to 1e-12; K+ shift SPD (Cholesky succeeds).
2. Manufactured solution u = cos(pi x/L)cos(pi y/L), smooth c = 1 + 0.5 sin(2 pi x/L) sin(2 pi y/L): observed L2 order >= 1.9 (nodal mean-rate fit slope across N=16..256, tolerance 0.1 below 2).
3. Discontinuous c (jump ratio 100, interface on cell faces): flux continuity error across interface < 1e-10 relative, and solution error converges at order >= 0.9 in L2.
4. Mass conservation, Neumann, k=0, transient: |sum(R E h^2)(t) - sum(R E h^2)(0) - injected| / injected < 1e-10 for all t (CN and BE).
5. Steady vs analytic 2D point source (uniform D): relative error at r in [3h, 0.4L] < 3% on N=256 and decreasing with N.
6. Long-time transient (t >= 10 tau_decay) matches steady solver within 1e-6 relative.
7. Retardation: arrival time scales linearly with R_bind (slope in log-log within 0.05 of 1) in the diffusive regime.
8. Adjoint gradient vs central finite difference: relative error < 1e-5 on 10 random directions (step 1e-6 x scale), N=24.
9. Design hits target: |R_x - R_x*|/R_x* <= 5% and |R_y - R_y*|/R_y* <= 5% (anisotropic case), reported with the measured-on-grid reach, not the smoothed one; best of 5 seeds; and the uniform-D baseline cannot do the anisotropic case (error > 20%) to show the design is doing work.
10. Cap never violated: `max(p) <= pore_cap_um <= d_nucleus_squeeze_um - squeeze_margin_um` in 100% of runs and sweep samples (hard assert).
11. Grid independence: design reach changes < 3% when N doubles (re-evaluated, not re-optimized).

### 4.2 Stage 1b
- CSV columns fixed: all swept params, `p_max_um, R_um, nutrient_frac, t90_drug_s, score_squeeze_block, score_enzyme_reach_match, score_nutrient, score_drug, squeeze_blocked, viability_ok, in_window`.
- All scores in [0,1]; reduced-model vs full-2D spot checks agree within 5% on R and 2% on nutrient_frac for >= 20 samples.
- Sweep reproducible (same seed -> identical CSV hash); window fraction reported with a bootstrap 95% CI (n=200 resamples).
- Plots: window slices, per-constraint failure counts, rank-correlation bar chart. Empty window must be reported in plain text in the figure title and in 04/05/07.

### 4.3 Stage 2 and scale check
1. Eigenvalues vs analytic uniform Dirichlet rectangle lam = c pi^2 (m^2+n^2)/L^2: relative error < 0.5% (N=128) for first 10 modes, converging at order ~2; eigsh vs dense eigh agree < 1e-8 at N=20.
2. M-orthonormality |U^T M U - I| < 1e-8; IPR_norm of uniform mode (1,1) = 2.25 +/- 0.02 on N=128.
3. Hellmann-Feynman and IPR gradients vs FD: relative error < 1e-4 (non-degenerate modes).
4. Eigenvalue targets: for the first 3 targeted modes |lam_k - lam_k*|/lam_k* <= 1% (best of 5 seeds); bounds `G_min_kPa <= G <= G_max_kPa` always satisfied.
5. Localization: target mode IPR_norm >= 6.0 (2.7x the uniform 2.25) AND >= 2x the median of 20 random-disorder baselines at equal contrast, AND >= 80% of mode energy inside a region of <= 15% of area. If not reached at contrast <= 100, report as negative result with the best value and the contrast needed (never loosen thresholds silently).
6. Trade-off between eigenvalue match and IPR reported (Pareto set of >= 8 points via weighted sweep of alpha).
7. Scale check: f_11 numeric vs analytic within 0.5%; the regime table covers G in {1,10,100} kPa and L in {0.1,1,10,100} mm; each cell labelled {below 0.1 Hz, in 0.1-100 Hz, 100 Hz-80 kHz, in 80 kHz-0.67 MHz, above} and {zeta<1 underdamped, zeta>=1 overdamped}. Pass criterion is the table existing, being dimensionally verified and citing sources; not any particular outcome.

### 4.4 Stage 3
1. k_cat_mmp = 0 or E = 0: design is static to 1e-12.
2. X monotone non-increasing everywhere and >= X_floor; G monotone non-increasing.
3. Cleaved crosslinks accounting: integral(dX) equals integrated cleavage rate within 1e-6 relative.
4. dt halving: t_breach and eigenvalue drift change < 2%.
5. Reports t_breach (or "no breach within t_end"), reach R(t), lam_k(t)/lam_k(0), IPR(t) with figures; sensitivity table over 3 values of each of k_cat_mmp, K_bind_mmp, mmp_source_rate.

## 5. Parameters the Biochemist must verify (exact code names)

Each row in 03_PARAMETERS.md: `name | low | nominal | high | unit | source URL | quote/locator | confidence (H/M/L) | verified Y/N | notes`. Unverified stays "N" and the report must say so; nothing invented. Prefer primary sources (peer-reviewed, DOI/PMC URLs). Where only a range exists, give the range; code sweeps it.

Cell and squeeze:
- `d_nucleus_squeeze_um` (UNVERIFIED; swept 2 to 7), `cell_diameter_um`, `nucleus_diameter_um`, `squeeze_margin_um` (design choice; Biochemist gives rationale only), `pore_min_um`, `pore_cap_um` (design cap, derived), `pore_max_phys_um`.
Enzyme (MMP-2/-9/-14 class; state which):
- `D_mmp_free_um2_s`, `r_mmp_nm` (hydrodynamic radius), `k_mmp_decay_s` (1/s; half-life incl. TIMP inhibition, autolysis), `K_bind_mmp` (dimensionless binding capacity; R_bind = 1+K), `mmp_source_rate` (arbitrary/normalized; only relative), `E_thr_rel` (effective activity threshold, design choice), `spread_target_um` and `spread_target_y_um` (design targets; literature on MMP pericellular proteolysis range, ~10 to 100s um).
Nutrient and drug:
- `D_nutrient_free_um2_s` (O2 and glucose separately: `D_o2_free_um2_s`, `D_glucose_free_um2_s`), `r_glucose_nm`, `q_nutrient_demand` (mol m^-3 s^-1 or per-cell OCR with `cell_density_per_mm3`), `K_m_nutrient`, `nutrient_boundary_conc`, `nutrient_crit_frac` (hypoxia/starvation fraction), `D_drug_free_um2_s`, `r_drug_nm` (small molecule vs antibody/nanoparticle, report each), `K_bind_drug`, `drug_time_budget_s`.
Hydrogel and transport:
- `eps_min`, `eps_max` (porosity of macroporous scaffold), `bruggeman_exp` (tortuosity law, ~1.5 or alternative), `mesh_size_nm` and its relation to G (`mesh_size = (kT/G)^(1/3)` check), `hindrance_model` (Renkin/Ogston/Amsden, name and constants), `phi_polymer`.
Mechanics:
- `G_min_kPa`, `G_max_kPa` (1 to 100 per context; verify tissue/hydrogel basis), `rho_kg_m3`, `nu_poisson`, `eta_hydrogel_Pa_s` (or loss tangent `tan_delta`), `k_perm_m2` (Darcy permeability), `mu_fluid_Pa_s`, `c_contrast_max` (achievable stiffness contrast within one printable hydrogel; likely much less than 100, that is itself a finding).
Degradation:
- `k_cat_mmp` (1/s, for a named substrate: collagen I, gelatin, or MMP-cleavable PEG peptide), `K_M_mmp` (uM), `alpha_G` (G ~ X^alpha, 1 to 2), `beta_pore` (mesh growth exponent), `X_floor`, `enzyme_sink_per_cleavage`.
Context claims to re-verify with URLs (do not copy from 00_CONTEXT.md without checking): oncotripsy bands (arXiv 1512.03320, 1911.12407), 64%/36% stiffness-invasion split, pore size vs protease-dependent/independent migration thresholds, binding-induced slowing in hydrogels.

## 6. Risks and mitigations

1. Continuum vs micro-pores: pores of 1 to 5 um vs h ~ 10 um means c(x,y) is a homogenized effective field. Mitigation: state `h >> pore`; p is a local mean; add a limitation. Optional: report a refinement with h = 2 um at L = 200 um.
2. Squeeze cap vs "pores small enough to block migration may also be too small for protease-independent AND too favorable to protease-dependent migration" (context caveat): model only encodes the cap, cannot decide migration outcome; Stage 1b reports it as a constraint, not a proof.
3. Nuclear threshold unverified: always swept; no single value in headlines.
4. Eigenvalue degeneracy (square domain symmetry) breaks IPR gradients and makes mode tracking ambiguous. Mitigation: use rectangular domain Lx != Ly (aspect 1.3 default) in stage 2, degeneracy guard, track modes by overlap not index.
5. Anderson-like localization appears trivially at high contrast; optimization may only rediscover it. Mitigation: random-disorder baseline requirement (4.3.5).
6. Scalar anti-plane model is not full elasticity (no pressure waves, no poroelastic two-phase physics, no gravity/fluid). Limitation, reported.
7. Optimizer local minima / nonconvexity: multi-start, report all seeds, not best only (show spread).
8. Sweep cost: reduced models + spot-check validation (4.2).
9. Scale mismatch (Hz) and overdamping probably make the "spectral" idea physically weak at gel scale: a valid negative result; do not tune to hide it.
10. Parameter provenance: Builder must tag every default `verified=False` until 03 says Y; reports print the count of unverified parameters used.
11. Stage 3 crude: single-substrate first-order cleavage, no cell-secreted gradients, no feedback from cell traction; limitation.
12. Dependency drift: pin versions in `results/run_meta.json`; requirements stay numpy, scipy, matplotlib, pytest only.

## 7. Deliverables per downstream agent

- Designer -> `02_DESIGN.md` (<= 300 lines): finalize signatures from section 2 (types, shapes, units), exact equations and nondimensionalization for stages 1, 1b, 2, 3, boundary-condition handling, reduced-model definition for 1b (with validity conditions), parameterization details (basis size, filter, projection beta), objective weights defaults, stopping criteria, list of every test with expected numeric tolerance (from section 4), and an explicit "what is not modeled" list. Resolves open choices: source location, aspect ratio, nutrient reaction form, scale-check damping model. No code.
- Biochemist -> `03_PARAMETERS.md`: table per section 5 with sources, ranges, confidence, verified Y/N; explicit "could not verify" list; sanity checks (e.g. Stokes-Einstein vs reported D; mesh_size vs G); the literature-caveat re-verification with URLs; recommended sweep ranges and nominal case; a short note on which parameters dominate expected outcomes. No invention; if unreachable, say so. Also a machine-readable block (JSON fenced) the Builder parses into `results/params_resolved.json`.
- Builder -> code per section 1 and `04_BUILD_NOTES.md`: how to run each stage (`python -m bsp.cli stage1 --seed 0 ...`), deviations from 02_DESIGN, known gaps, runtime per stage, list of defaults still unverified, every result figure/CSV generated into `results/`. Must run the full test suite green before handoff, or list failures honestly. No commits.
- Tester -> `05_TEST_REPORT.md`: runs all tests including `slow`; independently checks each acceptance criterion in section 4 with measured numbers (pass/fail table); adds adversarial tests (extreme contrast, N odd, zero source, k=0, discontinuities off-face, degenerate eigenvalues, parameter ranges at edges, cap=squeeze threshold edge); verifies reproducibility by two runs; checks plots are generated and not misleading (axes, units, labelled unverified params); lists defects with reproduction commands. Does not fix code.
- Fixer -> `06_FIX_LOG.md`: one entry per defect (id, root cause, change, test that now covers it, before/after numbers); never weakens a threshold to pass; any threshold change requires written justification and Planner-level flag in the log; re-runs full suite and records results.
- Release verifier -> `07_RELEASE.md`: fresh-environment reproduction (clean venv, pinned versions, exact commands, wall time), re-verifies headline numbers vs results files, final citation list with URLs (only sources actually checked in 03), consolidated limitations (passive barrier only, scalar model, homogenization, damping/scale mismatch, unverified parameters, conflicting stiffness-invasion evidence, oncotripsy in-vitro/theory only), the "I/we could not find prior work" phrasing check, the not-a-medical-device statement, and a go/no-go summary stating plainly which stages produced positive, negative, or inconclusive results.

## 8. Execution order and gates

1. Designer and Biochemist run in parallel (design needs only the parameter NAMES from section 5).
2. Builder starts after both land; implement in order: grid/fv/units/params -> transport + stage1 (gate: 4.1 passes) -> tradeoff (gate: 4.2) -> spectral/stage2/scale_check (gate: 4.3) -> degradation (gate: 4.4).
3. Tester after Builder; Fixer loop until all 4.x criteria pass or are recorded as honest negative results (negative scientific outcome is acceptable; failed numerical verification is not).
4. Release verifier last. No agent commits, pushes, or edits files outside `biospectral/`.
