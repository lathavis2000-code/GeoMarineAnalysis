# 02_DESIGN: Technical design (Designer output). Frozen interfaces for the Builder.

RESEARCH SIMULATION only. Not a medical device; cannot show that anything works on cancer. Models only the passive barrier (enzyme/nutrient/drug transport, early linear-elastic response). Active nonlinear cell remodeling is out of scope (see section 15). Wording: "I/we could not find prior work combining ...", never "novel/first". Every default is tagged `verified=False` until 03_PARAMETERS.md says Y; reports print the unverified count.

## 1. Plan items found wrong/underspecified, and the resolution (binding on Builder)

| # | Plan item | Problem | Resolution |
|---|---|---|---|
| R1 | `assemble_K` includes h^-2 AND `mass = h^2 I` | K u = lam M u would be off by h^2 | `assemble_K` is POINTWISE (h^-2 scaled). `mass` = h^2 I is for integrals/inner products only. Eigenproblem is solved as K u = lam u (standard); U is rescaled U/h so that U^T M U = I. |
| R2 | Grid(N,L) square, but stage 2 needs Lx != Ly (risk 4) and Dirichlet "row elimination" | cell-centred FV has no boundary unknowns | `Grid(N, L, Nx=None)`: Ny=N, Ly=L, h=L/N, Nx=Nx or N, Lx=Nx*h. Stage 2 default Nx=round(1.3 N) (N in {60,80,100}); analytic checks use the ACTUAL Lx/Ly. Arrays are (Ny,Nx); idx(i,j)=j*Nx+i. Dirichlet = half-cell: boundary term (2 c_P/h^2)(u_P - g); symmetry kept without elimination. |
| R3 | Steady reach independent of enzyme binding | With equilibrium binding and loss on free enzyme only, steady E is independent of K_bind_mmp; binding only slows transients | Add flag `theta_b` in [0,1] (fraction of bound enzyme that decays): loss = eps*k*(1+theta_b*K). Default 0; swept in 1b; reported. Stage 3 sensitivity to K_bind_mmp is therefore a transient effect (state this). |
| R4 | `R multiplies mass`, `k_decay` scalar | Volume averaging: storage must be eps*(1+K), loss eps*k*(...) | transport functions accept scalar OR (N,N) arrays for `k_decay` and `R`; `materials.fields()` supplies cap=eps(1+K), loss=eps k(1+theta_b K), D_eff. Eq: cap dE/dt = div(D_eff grad E) - loss E + S g(x). |
| R5 | Renkin on micron pores | lambda = r_s/(p/2) ~ 1e-3 for MMP, so H ~ 1: pore size would not affect transport; D_eff contrast then comes only from eps^b | Hindrance length is r_h = 0.5*min(p(s), xi(s)), xi(s) = gel mesh size (nm) linear in s from `mesh_size_nm` low to high. p (um) enters transport only if p < xi. Finding is reported, not hidden: `materials.contrast()` returns achievable D_eff and reach contrast; `run_design` returns `feasible` (targets inside [R(s=0),R(s=1)] bounds) and stage-1 targets are chosen inside it. Reach scales ~ (D_eff/(eps k))^(1/2), so contrast is modest (square root); an infeasible anisotropy request is a valid negative result. |
| R6 | "p = pore size" ambiguous | cells are limited by the narrowest constriction | p = diameter of the limiting constriction (throat) along the percolating path; with spatially varying p(x,y), migration blocked iff max p < d_nucleus_squeeze_um - squeeze_margin_um. Extra sweep factor `pore_tail_factor` in [1,1.5] (default 1): p_max_eff = tail*p_max models pore-size distribution tail; reported as limitation. |
| R7 | E_thr = E_thr_rel*max E | max E depends on blob width/h (log-divergent), not differentiable | E_thr = E_thr_rel * E_src, E_src = sum(g E h^2) (blob-weighted mean at source; linear in E => easy adjoint). Blob: Gaussian, physical width `src_sigma_um`=20 (default), normalised so sum(g h^2)=1. Default E_thr_rel = 0.1 (design choice). |
| R8 | Reach "along axes" | not defined | Source at domain CENTRE (default; option `src="left"` at (0.15Lx, 0.5Ly)). Reach along +x/+y = distance from source along the ray, profile averaged over a 3-cell strip perpendicular to the ray (linear => adjoint trivial). Reported reach: first downward crossing of E_thr with linear interpolation. Optimiser uses the smoothed count (section 7). |
| R9 | 4.1.5 point-source check r>=3h, Neumann box | image charges (7% at r=0.4L) and lattice Green function error O(h^2/r^2) | Reference = K0 sum over images (|m|,|n|<=3) for the Neumann rectangle; single-cell source (delta/h^2); ell = L/12; check r in [5h, 0.4L], <3% at N=256, error decreasing with N. (3h->5h deviation from plan, justified.) |
| R10 | 4.1.10 "cap never violated in sweep samples" vs 1b sweeping the cap through the threshold | contradictory | Sweep cap_fraction f = pore_cap/d_sq in [0.3, 1-margin/d] ("admissible", hard assert) PLUS an exploratory block with f up to 1.3 flagged `cap_admissible=0` (squeeze_blocked=0 by construction, never in window). Extra CSV column. |
| R11 | 1b reduction validated "within 5%/2%" vs 2D | 1D slab vs 2D 4-side Dirichlet differ geometrically (not a numerical error) | Nutrient/drug BC in BOTH reduced and full model: Dirichlet at x=0,Lx; Neumann at y=0,Ly (laterally perfused slab). Validation set = uniform s (must agree to solver tolerance, tests code consistency) + informational comparison on random smooth non-uniform designs (reported, not asserted). Enzyme: radial 1D vs 2D, valid only if ell<=L/5 and R<=0.25 L (`reduced_valid` column; invalid rows use a 2D N=64 solve). |
| R12 | Reduced model design level | "uniform design" unspecified | Per sample, uniform s* = argmin_s |R(s)-R*| over s in [0,1] (R(s) monotone increasing, bisection). Nutrient, drug and reach scores use s*. p_max_um = pore_cap_um*tail (conservative: designs may use s=1 locally). |
| R13 | Truncated 20-mode IPR gradient cannot meet 1e-4 vs FD | truncation error | Primary IPR gradient = exact bordered-system (Nelson) solve (section 9). 20-mode sum kept only as diagnostic. |
| R14 | Stage 3: floor clamp breaks accounting; E units | X>=X_floor via clamp, E arbitrary vs K_M in uM | dX/dt = -k_cat g(E)(X-X_floor), g=E/(K_M+E) => X>=X_floor and monotone by construction. E carried as E_hat=E/K_M (dimensionless); `mmp_source_rate` in K_M*um^2/s; free scale, swept over 3 decades. |
| R15 | Parameter coupling D vs r | independent sampling can violate Stokes-Einstein | Sample D and r independently (as plan) but add `D_over_SE` and `se_consistent` (0.3<=D/D_SE<=1.5) columns; report window on all samples and on the consistent subset. |
| R16 | Plan IPR "delta-like = n" etc. | fine | Kept. Added `area_fraction_for_energy(u, frac=0.8)` (smallest area holding 80% of sum u^2) to make the "80% in <=15% area" test non-circular. |
| R17 | Stage 2 targets "shifted copies" at c_ref | c_ref unspecified | c_ref = sqrt(c_min c_max), c_min=G_min/rho, c_max=kappa c_min, kappa=c_contrast_max in {3,10,100}. Targets lam*_k = s_scale * lam_k^uniform(c_ref), s_scale in {0.7,1,1.5}, k=1..3; (ii) gap target: lam*_2 = 1.4 lam*_1 kept as extra case. |

## 2. Conventions, units, nondimensionalisation

- Grid: h=L/N, centres xc=(i+1/2)h, yc=(j+1/2)h. Stage 1/1b/3: um, s; stage 2/scale check: SI (m, s, Pa, kg/m^3). Conversions only in `units.py`.
- Stage 1 scales: length ell_0 = sqrt(D_ref/k_ref), D_ref = D_eff(s=1), k_ref = loss(s=1)/eps(s=1); time 1/k_mmp_decay_s; E scale S/(2 pi D_ref) (S=1 normalised, only ratios matter). Dimensionless groups reported: Lambda = L/ell_0, R*/ell_0, retardation 1+K, Thiele phi^2 = q L^2/(D C0) (nutrient), Fourier number D_app t/L^2 (drug).
- Stage 2 scales: x^ = x/Ly, c^ = c/c_ref, lam^ = lam Ly^2/c_ref; optimiser works in (x^,c^,lam^) with c^ in [kappa^-1/2, kappa^1/2]. Eigenvalue to frequency (ONLY in scale_check): omega^2 = lam = lam^ c_ref/Ly^2 (s^-2), f = sqrt(lam)/(2 pi) = sqrt(lam^ G_ref/rho)/(2 pi Ly). Anti-plane: rho u_tt = div(G grad u) => lam=omega^2, c=G/rho. Uniform rectangle Dirichlet: f_mn = (c_s/2) sqrt(m^2/Lx^2 + n^2/Ly^2); square f_11 = c_s/(sqrt2 L). Dimensional analysis test: f scales as sqrt(G)/(sqrt(rho) L).
- Determinism: `np.random.default_rng(seed)` only; eigenvector sign fixed (largest |component| positive); every result dict carries `run_meta`.

## 3. FV operator (fv.py)

(Ku)_P = h^-2 * sum over faces f of c_f (u_P - u_Q), c_f = 2 c_P c_Q/(c_P+c_Q) (harmonic). Neumann face: term absent. Dirichlet face (value g): h^-2 * 2 c_P (u_P - g); the g part moves to RHS via `bc_rhs(c, grid, bc, values)`. K symmetric; Neumann: rows sum to 0; with Dirichlet or +shift SPD. Implementation: build via face-flux sparse triplets (vectorised, no python loops), `csc_matrix`.
Flux continuity: F_f = c_f (u_P-u_Q)/h equals both one-sided fluxes c_P(u_P-u_f)/(h/2) = c_Q(u_f-u_Q)/(h/2) exactly (test).
Bilinear-form gradient (shared by adjoint and Hellmann-Feynman): `dK_dc_apply(u, v, c, grid, bc)` returns G(N,N) = d(v^T K[c] u)/d c_cell = sum over faces of h^-2 (v_P-v_Q)(u_P-u_Q) dc_f/dc_P (and /dc_Q), dc_f/dc_P = 2 c_Q^2/(c_P+c_Q)^2, plus Dirichlet faces 2 h^-2 u_P v_P. Zero-gradient guard: face with c_P+c_Q=0 impossible (c>0 asserted).

## 4. Materials (materials.py), s in [0,1]

p(s)=pore_min_um+s(pore_cap_um-pore_min_um); eps(s)=eps_min+s(eps_max-eps_min); xi(s)=xi_lo+s(xi_hi-xi_lo) [nm; from mesh_size_nm range]; r_h=0.5 min(p*1e3, xi) nm; lambda=min(r_s/r_h, 0.95); H=(1-l)^2(1-2.104l+2.09l^3-0.95l^5) (Renkin; constants unverified until 03); D_eff=D_free eps^b H; cap=eps(1+K); loss=eps k(1+theta_b K). `fields(s, mat, solute) -> dict(D, cap, loss, dD_ds, dcap_ds, dloss_ds)` analytic derivatives (dH/dl polynomial; zero where clipped/ min switches; documented kinks). `contrast()` -> (D(1)/D(0), reach(1)/reach(0)). pore_size asserts pore_min<cap<=d_sq-margin at construction (`params.derive_cap`). Hard `assert (p<=cap+1e-12).all()` after every call.
Stage 3 map: p=p_design X^-beta_pore capped at pore_max_phys_um; xi=xi_design X^-beta_pore; G=G0 X^alpha_G.

## 5. Design parameterisation (design_field.py)

theta (Qy,Qx), default Q=10 (stage 2: Qy=10, Qx=round(1.3Q)=13; DE fallback Q=4x5=20 coefficients). Steps: (1) B: bilinear interpolation of theta (node-centred coarse grid spanning the domain) to the cell grid, z=B theta; (2) F: separable normalised Gaussian filter, sigma_f=`filter_radius_cells` (default 2; stage 2 1.5), 1D matrices W_x, W_y with row normalisation (convex weights, exact transposes, boundary-aware); z~ = W_y z W_x^T; (3) projection s = 1/(1+exp(-beta z~)), beta in continuation {2,4,8}; (4) s clipped to [0,1] (hard assert; float saturation). theta box [-3,3] (L-BFGS-B bounds). Cap by construction: s in [0,1] for any theta => p<=pore_cap_um <= d_sq - margin; additionally asserted and reported after each run (`cap_ok`). Filter makes the minimum feature ~2 sigma_f h; kills checkerboards. Jacobian: ds/dtheta = diag(beta s(1-s)) W B; vjp: g_theta = B^T (W_y^T G W_x ... ) applied to (beta s(1-s) * g_s), implemented via `vjp(theta, g_s)`. Stage 2 map c = c_min + s(c_max-c_min) (linear, bounds exact). Optional TV(s) regulariser (smoothed sqrt(|grad|^2+1e-6)) with analytic gradient, weight `reg_tv` default 1e-3.

## 6. Transport (transport.py)

Steady: (K[D]+diag(loss)) E = b, b = S g (pointwise), splu once. Neumann + loss>0 => SPD. Transient (theta-method): (C/dt + theta A) E^{n+1} = (C/dt - (1-theta)A) E^n + b, C=diag(cap), A=K[D]+diag(loss), theta=0.5 default, 1.0 (BE) optional; factor once for constant dt. Mass ledger: m_n = sum(cap E h^2); with loss=0 and Neumann, m_{n+1}-m_n = dt*sum(b h^2) to roundoff since 1^T K = 0. Output `E_hist` at n_snap=50 snapshot times, `mass_hist` every step.
Nutrient (steady, Michaelis-Menten, nonlinear): K[D_n] C + eps q C/(K_m_nutrient + C) = 0, Dirichlet C=nutrient_boundary_conc at x=0,Lx; Neumann y. Newton: J = K + diag(eps q K_m/(K_m+C)^2), residual r = K C + rxn, C0=C_bc, step damped (backtrack until ||r|| decreases, C>=0 clip), tol ||r||_inf<1e-10 relative; unique solution (monotone concave uptake). Analytic checks: first-order limit (C<<K_m) C=C0 cosh(m(x-L/2))/cosh(mL/2), m=sqrt(eps q/(K_m D)); zero-order slab penetration. Drug (linear, no uptake): cap dC/dt = div(D grad C) with R_drug = 1+K_bind_drug; Dirichlet C0 at x=0,Lx; reduced model analytic eigenseries at midpoint C/C0 = 1 - (4/pi) sum_n (-1)^n/(2n+1) exp(-D_app(2n+1)^2 pi^2 t/L^2), D_app=D_eff/cap (50 terms, brentq for 0.9); validated against the numerical CN solve.

## 7. Stage 1: enzyme reach design (stage1.py)

Equations: cap dE/dt = div(D_eff grad E) - loss E + S g(x - x_s) (section 4 fields); steady for design; transient for stage 3 and time-to-front. Neumann all sides. Uniform-medium analytic: E = S/(2 pi D) K0(r/ell), ell = sqrt(D/loss) (with eps folded in).
Smoothed reach: tau = E_thr_rel * (g . E) h^2; z_i = (E_i/tau - 1)/omega, omega=0.05; R_a = h( sum_{i in ray a} sigmoid(z_i) - 1/2 ), a in {x,y}, E_i strip-averaged. J = (R_x/R_x*-1)^2 + (R_y/R_y*-1)^2 + reg_tv TV(s). Targets: `ReachTarget(Rx_um, Ry_um, E_thr_rel, src)`; anisotropic default Rx*=1.25*R_u, Ry*=0.8*R_u, R_u = uniform-s=0.5 reach (inside bounds, else `feasible=False`). 
Adjoint: dJ/dE = sum_a (dJ/dR_a) h [sigmoid'(z_i)(1/(omega tau)) e_i] + (dJ/dtau-chain: dz_i/dtau = -E_i/(omega tau^2), tau = E_thr_rel g h^2 . E). Solve A lam = dJ/dE (A symmetric). Then dJ/dc_f via `dK_dc_apply(E, lam)` with sign -1: dJ/dD_cell = -dK_dc_apply(E, lam, D); dJ/dloss_cell = -lam E; ds-gradient = dJ/dD dD_ds + dJ/dloss dloss_ds + dJ/dcap(not at steady: cap absent) + TV grad; theta gradient via design_field.vjp. FD check: central, step 1e-6*scale, rel err < 1e-5 at N=24.
Optimiser: L-BFGS-B, bounds [-3,3], beta continuation {2,4,8} (warm start), maxiter 150 per stage, ftol 1e-12, gtol 1e-8; seeds 0..4, theta0 ~ N(0, 0.3^2); keep ALL seeds' J in result; best by grid-measured error. Baseline = best uniform s (1D scan) with same targets. `cap_ok` asserted. Grid independence: re-evaluate (not re-optimise) the design on N and 2N by exact bilinear/filter resample of theta.

## 8. Stage 1b: trade-off map (tradeoff.py)

Swept (LHS via scipy.stats.qmc, seeded; n>=2000 admissible + 500 exploratory): d_nucleus_squeeze_um U[2,7]; cap_fraction f U[0.3,1-margin/d]; eps_max (range from 03); D_mmp_free, D_nutrient_free (log-U, nutrient = glucose; oxygen as a separate run flag), K_bind_mmp, K_bind_drug (log-U), q_nutrient_demand (log-U), r_mmp_nm, r_drug_nm (log-U 0.4-50 nm), theta_b U[0,1], pore_tail_factor U[1,1.5]. Ranges overwritten by params_resolved.json. 
Per sample (reduced, ~ms): s* (R12); R_um (radial 1D FV, Neumann at r=L/2, blob-weighted E_thr as stage 1; bisection on s); p_max_um=cap*tail; nutrient 1D slab Newton, nutrient_frac = fraction of cells with C >= nutrient_crit_frac*C0; t90_drug_s analytic. Scores exactly as plan (section 3 of plan): squeeze = clip((d-p_max)/d,0,1)*1[p_max<d]; reach = exp(-((R-R*)/(0.25R*))^2) with R* = spread_target_um; nutrient score = nutrient_frac; viability_ok = nutrient_frac>=0.9; drug = 1-clip(t90/drug_time_budget_s,0,1); in_window = squeeze_blocked & cap_admissible & viability_ok & drug>=0.5 & reach>=0.5. Columns: swept params, then required ones in plan order (`p_max_um,R_um,nutrient_frac,t90_drug_s,score_*,squeeze_blocked,viability_ok,in_window`), then extras (`cap_admissible, reduced_valid, theta_b, pore_tail_factor, D_over_SE, se_consistent, s_star, fail_*` flags). Outputs: window fraction + bootstrap CI (200 resamples), failure counts per constraint and "binding constraint" (most frequent sole failure), Spearman |rho| vs composite min-score, 2D slices (cap_fraction vs D_nutrient; cap_fraction vs K_bind_drug) as in-window probability maps with sample counts per bin. Validation: 20 uniform-s samples vs 2D solves (R <5%, nutrient_frac <2%, ~solver tolerance expected); informational non-uniform comparison. Empty window printed in figure title and in `summary.txt`. CSV written with fixed float format `%.10g`, hash recorded.

## 9. Stage 2: localisation (spectral.py, stage2.py)

Operator K[c]u=lam u on Nx*Ny cells, Dirichlet all sides default (`bc` selectable); c = c_min + s(c_max-c_min) [m^2/s^2]. Eigen: `eigsh(K, k, sigma=sigma, which="LM")`, sigma=0 for Dirichlet; Neumann sigma=-1e-6 c_mean (pi/Lmax)^2 and zero mode flagged (`EigResult.zero_mode`); k=12 default, k=nT+3 in the optimiser; dense eigh for n<=500 (validation). U <- U/h (M-orthonormal), sign fixed.
Objective (nondimensional, target mode index j default 1, targets lam*_k, k=1..3): J = sum_k w_k ((lam_k-lam_k*)/lam_k*)^2 - alpha IPR_j/2.25 + beta_v ((mean c - c_mean)/c_mean)^2 (beta_v default 0 = off). w_k=1; alpha swept logspace(-5,-1,9) for the Pareto (>=8 points); headline design = max IPR among Pareto points with all three eigen errors <=1%; if none, report negative result with best values and required kappa. Index-based mode targeting (eigenvalues ordered; crossings are nonsmooth => DE fallback on 20 coefficients); overlap tracking |u_prev^T M u_m| is a diagnostic only.
Gradients: Hellmann-Feynman dlam_k/dc = h^2 dK_dc_apply(U_k,U_k,c) (U M-normalised). IPR (M-normalised u: IPR=A h^2 sum u^4) : g_i = 4h^2 (A u_i^3 - IPR u_i) (orthogonal to u by construction). Exact eigenvector sensitivity by bordered solve: [[K_i - lam M, M u],[(Mu)^T, 0]] [w; mu] = [-P g; 0] with K_i = h^2 K, giving dIPR/dc = h^2 ... = w^T (dK_int/dc) u (assembled via `dK_dc_apply(u, w)` times h^2); one sparse LU per evaluation (reusing shift-invert factor not possible; splu of bordered matrix, n+1). Degeneracy guard: if min(|lam_j-lam_{j+-1}|) < 1e-6 lam_j: set IPR gradient to 0 for that evaluation and record `degenerate_hits` (aspect 1.3 avoids symmetry degeneracy for the first ~30 modes). Chain: dJ/ds=dJ/dc (c_max-c_min), then design_field.vjp. FD check rel error <1e-4, nondegenerate j.
Optimiser: L-BFGS-B, beta continuation {2,4,8}, maxiter 200/stage, 5 seeds (theta0 ~ N(0,0.5^2); seed 0 also a soft-inclusion initial guess), fallback `differential_evolution` (popsize 15, maxiter 300, seed) on Q=4x5 when best seed misses targets by >1% and J spread across seeds is large. Report all seeds.
Baselines: (a) uniform c_ref; (b1) random smooth: theta~N(0,1.5^2) through the same pipeline (20 seeds); (b2) correlated blocks: white noise on 4x4-cell blocks, Gaussian filter 1 cell, projected (20 seeds); (c) single soft rectangular inclusion (hand design, area 12%). Statistic: IPR of the same mode index; claim valid only if IPR>=6, >=2x median of (b1) and (b2), and area_fraction_for_energy(u,0.8)<=0.15. Untuned honest outcome allowed. kappa in {3,10,100}.

## 10. Scale check (scale_check.py)

`freq_hz(lam, G_Pa, rho, L_m, scheme)`: scheme "si": f=sqrt(lam)/(2 pi), lam in s^-2; scheme "nondim": f=sqrt(lam^ G/rho)/(2 pi L_m) with L_m = Ly. Regime table: G in {1,10,100} kPa, L in {0.1,1,10,100} mm (square, f_11=c_s/(sqrt2 L)) and with stage-2 aspect. Labels: band in {below 0.1 Hz, 0.1-100 Hz, 100 Hz-80 kHz, 80 kHz-0.67 MHz, above}; damping: Kelvin-Voigt zeta = omega eta/(2G) (eta=eta_hydrogel_Pa_s), Q=1/(2 zeta), overdamped iff zeta>=1; ALSO constant-loss-tangent variant zeta=tan_delta/2 (KV overstates damping at high f since eta is frequency-independent: stated limitation; report both). Poroelastic: tau_p = L^2 mu/(k_perm G), ratio f*tau_p reported (>>1 => drained, <<1 undrained; indicator only). Also required L for 0.1-100 Hz band and for 80 kHz band: L = c_s/(sqrt2 f). Outputs CSV + heat-map figure with unverified params flagged. Pass criterion = table exists, f_11 numeric vs analytic <0.5%, units verified.

## 11. Stage 3: degradation (degradation.py)

State X(x,y) in [X_floor,1], E_hat=E/K_M, p, xi, G. Per step (Lie splitting, constant dt): (1) coefficients from X: p=p0 X^-beta capped, xi similarly, D_eff, loss via section 4 (refactor only if max relative coefficient change > refresh_tol=0.01 else reuse LU; same tol in dt tests); (2) CN step of E with frozen coefficients; (3) X update exact for frozen E (trapezoid g): X <- X_floor + (X-X_floor) exp(-k_cat * dt * 0.5(g_n+g_{n+1})); ledger C_cleaved += (X_old - X_new) h^2. Optional enzyme sink: E_hat loss += enzyme_sink_per_cleavage k_cat g (X-X_floor) (default 0). Outputs: reach R(t) (as stage 1), t_breach = first time max p >= d_nucleus_squeeze_um (linear interpolation between steps; "no breach within t_end" else), lam_k(t)/lam_k(0) and IPR(t) at ~20 snapshots with G=G0 X^alpha_G (G0 = stage-2 field via optional kwarg `G0_field`, else uniform), E_mass(t). dt guideline: dt = 0.1 min(tau_cleave=1/(k_cat g_max), tau_tr=ell^2 cap/D). A feedback-off run (coefficients frozen) is always computed for comparison. Sensitivity table: 3 values each of k_cat_mmp, K_bind_mmp, mmp_source_rate (grid of 3 one-at-a-time + corner).

## 12. Frozen signatures (shapes/units)

```
grid.Grid(N:int, L:float, Nx:int|None=None)  # attrs N,Nx,Ny,h,L,Lx,Ly,xc,yc,X,Y (Ny,Nx),n; idx(i,j)=j*Nx+i; masks()
fv.assemble_K(c:(Ny,Nx), grid, bc:dict) -> csc_matrix            # pointwise, h^-2 incl.
fv.mass(grid) -> csc_matrix (h^2 I)
fv.bc_rhs(c, grid, bc:dict, values:dict) -> (n,)
fv.flux(u:(Ny,Nx), c, grid, bc) -> (Fx:(Ny,Nx+1), Fy:(Ny+1,Nx))
fv.dK_dc_apply(u, v, c, grid, bc) -> (Ny,Nx)
spectral.eigen_solve(c, grid, bc, k:int, sigma:float|None=None) -> EigResult  # iter -> (lam:(k,), U:(n,k)); .zero_mode:bool
spectral.ipr(u:(n,) or (Ny,Nx), grid) -> float ; energy_fraction_in_region(u, mask) -> float
spectral.area_fraction_for_energy(u, grid, frac=0.8) -> float
spectral.lam_grad(U_k, c, grid, bc) -> (Ny,Nx) ; ipr_grad(lam, U, j, c, grid, bc) -> ((Ny,Nx), degenerate:bool)
materials.pore_size(s) -> um ; D_eff(s, mat:MaterialParams, solute:SoluteParams) -> (Ny,Nx)
materials.fields(s, mat, solute, enz) -> dict ; materials.contrast(mat, solute, enz) -> dict
design_field.build(theta:(Qy,Qx), grid, beta, filter_radius_cells) -> (s, cache) ; vjp(cache, g_s) -> g_theta
transport.steady_state(D, k_decay, source, grid, bc, R=1) -> E:(Ny,Nx)
transport.transient(D, R, k, source, t_end, dt, grid, bc, E0=None, theta=0.5, n_snap=50) -> (t:(m,), E_hist:(m,Ny,Nx), mass_hist:(nsteps+1,))
transport.nutrient(D, eps, q, K_m, C_bc, grid, bc) -> C ; transport.drug_t90(...) -> float
stage1.run_design(target:ReachTarget, mat, enzyme, seed) -> DesignResult(s,theta,E,J_hist,reach,cap_ok,baseline, feasible, all_seed_J)
tradeoff.run_sweep(ranges:dict, n_samples:int, seed:int) -> dict[str,ndarray]  (+ write_csv(path))
stage2.run_localization(targets:list[float], mode_index:int, bounds, seed) -> LocResult(c,lam,U,ipr,history,baselines)
scale_check.freq_hz(lam, G_Pa, rho, L_m, scheme) -> Hz ; regime_map(G_range, L_range) -> dict of arrays
degradation.run(design_s, enzyme, mat, t_end, dt, G0_field=None) -> DegResult(t, X, G, p, E_mass, reach, t_breach, lam_hist, ipr_hist)
```
`bounds` for stage 2 = dict(G_min_kPa, G_max_kPa, rho, Lx_m/Ly_m, aspect, kappa). Dataclasses/params carry `verified` flags; `params.n_unverified(used)`.

## 13. Core pseudocode

```
assemble_K(c,g,bc):  cf_x = 2*c[:,:-1]*c[:,1:]/(c[:,:-1]+c[:,1:]); same cf_y   # harmonic
  diag = sum of adjacent cf (per cell) + boundary_term(bc: dirichlet -> 2c/1 else 0); offdiag = -cf
  K = coo->csc / h^2
steady_state: A = K[D] + diag(k); lu=splu(A); E = lu.solve(S*g.ravel())
transient: lhs=C/dt+th*A; rhs_mat=C/dt-(1-th)*A; lu=splu(lhs); loop: E=lu.solve(rhs_mat@E+b); mass.append(sum(C*E)*h2)
stage1.objective(theta): s,cache=design_field.build(theta); f=materials.fields(s); E=steady(f.D,f.loss,src)
   tau=thr*(g@E)*h2; z=(Estrip/tau-1)/om; Rx,Ry=h*(sum sigma(z)-.5); J=...
   dJdE=chain(sigma'(z)); lam=lu.solve(dJdE); gD=-dK_dc_apply(E,lam,D); gl=-lam*E
   gs=gD*f.dD_ds+gl*f.dloss_ds+tv_grad; return J, vjp(cache,gs)
run_design: for beta in (2,4,8): for seed: minimize(objective, theta0, jac=True, bounds); keep all; best by grid reach error; assert cap
eigen_solve: K=assemble_K; lam,V=eigsh(K,k,sigma=sigma,which='LM'); order asc; U=V/h; fix signs; zero_mode=(lam[0]<1e-8*lam[1])
stage2.objective(theta): s->c; lam,U=eigen_solve(c,k=nT+3); r=(lam[:nT]-lam*)/lam*; I=ipr(U[:,j]); J=sum(w r^2)-alpha I/2.25+pen
   gc = sum_k 2 w_k r_k/lam*_k * h2*dK_dc_apply(U_k,U_k) - alpha/2.25*ipr_grad(...)+pen_grad ; return J, vjp(cache, gc*(cmax-cmin))
ipr_grad: g=4h2(A u^3-IPR u); Mu=h2*u; solve [[Ki-lam*M,Mu],[Mu^T,0]][w;mu]=[-(g-(u.g)Mu...);0]; grad=h2*dK_dc_apply(u,w)
tradeoff.sample: p=lhs; for each: s*=bisect(R(s)-R*); R via radial FV; nutrient Newton 1D; t90 series; scores; in_window
degradation.run: loop n: if drift>tol refactor; E=CN(E); X=floor+(X-floor)*exp(-kcat*dt*gbar); log; snapshots-> eigen_solve(G(X)/rho)
```

## 14. Tests (file: check -> tolerance)

- test_fv_operator: |K-K^T|<=1e-14; Neumann row sums<=1e-12 (also random c with jump 1e4); K+1e-3 I Cholesky (dense N=12); flux continuity <1e-10 rel; Neumann null vector = ones; Dirichlet K SPD.
- test_convergence: smooth manufactured (Neumann, f analytic with c_x u_x terms, solve K+I variant) observed L2 order in [1.9,2.1]-> pass if >=1.9 across N=16..256 (slow); discontinuous c (ratio 100, interface on face): flux continuity <1e-10 and order >=0.9; K0 point source with images, r in [5h,0.4L] <3% at N=256, decreasing; eigenvalue order ~2.
- test_transport: mass conservation <1e-10 (CN, BE); steady vs transient at t>=10 tau within 1e-6; retardation log-log slope within 0.05 of 1 over R in {1,3,10,30}; nutrient first-order analytic <1e-3 at N=200 (1D bc); Newton converges; drug_t90 series vs numerical CN <1%; zero source -> E=0 exactly; loss=0 Neumann steady raises ValueError (singular).
- test_materials: eps,p,xi monotone in s; Renkin H(0)=1, monotone decreasing, H(0.95)>0; p in [pore_min,cap] for s in [0,1] (and clipped); `derive_cap` raises if cap>d_sq-margin; analytic dD_ds vs FD <1e-6 (away from kinks).
- test_gradients: adjoint stage 1 vs central FD rel<1e-5 (10 dirs, N=24); lam_k HF rel<1e-4; IPR bordered gradient rel<1e-4 (nondegenerate); design_field vjp (dot-product test <1e-10); TV gradient.
- test_stage1_design: anisotropic target |R-R*|/R*<=5% both axes (grid-measured, best of 5); uniform baseline error >20%; cap_ok 100%; N->2N reach change <3%; infeasible target returns feasible=False and no exception; seed-reproducible.
- test_tradeoff: all scores in [0,1]; monotone: score_squeeze_block decreasing in p_max, drug score decreasing in K_bind_drug, nutrient_frac non-increasing in q; empty-window input (forced) prints plain text, no crash; admissible rows never violate cap (hard assert); CSV hash equal across two seeded runs; 20 uniform-s validation R<5%, nutrient<2%; bootstrap CI contains point estimate.
- test_spectral: eigenvalues vs lam=c pi^2(m^2/Lx^2+n^2/Ly^2): <0.5% for first 10 at N=128, order ~2; eigsh vs eigh at N=20 <1e-8; |U^T M U - I|<1e-8; IPR (1,1) mode 2.25+-0.02; delta-like =n; Neumann zero mode flagged; degenerate square flagged.
- test_stage2_design: first 3 eigenvalues within 1% (best of 5, kappa=100 case); G bounds exact (c in [cmin,cmax] to 1e-12); thresholds IPR>=6, >=2x baseline median, area fraction<=0.15 are REPORTED pass/fail per kappa (negative results recorded, not asserted green); Pareto >=8 points; dlam dtheta FD.
- test_scale_check: f_11 numeric vs analytic <0.5%; f ~ sqrt(G) and ~1/L scaling exact; Q=1/(2 zeta); regime table shape 3x4 with labels for both bands; known case G=10 kPa, rho=1000, L=1 mm: c_s=3.162 m/s, f_11=2236 Hz.
- test_degradation: k_cat=0 or E=0 -> design static 1e-12; X monotone, >=X_floor, G monotone; uniform-E analytic X(t) <1e-12 relative; ledger consistent 1e-6; dt halving: t_breach and lam drift <2%; feedback-on reach >= feedback-off reach.
- test_reproducibility: same seed same sha256 of arrays; cli smoke (tiny N=16..24, few iterations) for each command.

## 15. What is NOT modelled

Active cell remodeling/traction/ECM deposition; cell migration itself (the squeeze cap is a constraint, not a migration predictor; small pores favour protease-dependent migration, so the cap may promote the enzyme route); pore-size distributions and 3D connectivity (p is a homogenised constriction size, h >> pore); cell-secreted enzyme gradients, TIMP kinetics, multi-substrate cleavage; full elasticity (scalar anti-plane model: no P waves, no poroelastic two-phase coupling, no 3D); nonlinear/viscoplastic gels and frequency-dependent loss beyond KV/constant tan-delta; fluid flow/convection; cell uptake feedback on transport beyond Michaelis-Menten; clinical efficacy of any kind. Stiffness-invasion evidence conflicts (64%/36%), oncotripsy is in-vitro/theory with ultrasound 80 kHz-0.67 MHz; the nuclear squeeze threshold is unverified and always swept.
