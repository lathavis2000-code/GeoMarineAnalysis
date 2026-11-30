# 06_FIX_LOG (Fixer output)

RESEARCH SIMULATION, not a medical device, parameters unverified. Nothing here shows that anything works on cancer. No threshold was loosened; no test was skipped or xfailed. Nothing was committed or pushed.

## Final full-suite result
`cd biospectral && python -m pytest -q` : **139 passed, 1 failed** (183 s). The one failure is `tests/test_adv_results.py::test_stage2_ipr_ratio_vs_equal_volume_random_not_just_median` (D5), left RED on purpose: it asserts a scientific fact (no random baseline matches the optimised IPR at kappa=100) that is false (25% of random-smooth baselines are >= 22.86). It is not a code bug and the test is not wrong; see D5. Before: 131 passed / 9 failed (Tester).

## Criteria that now FAIL (reported honestly)
- Stage 2, kappa = 100: `localized_claim_valid = False` (optimised IPR 22.86 does not exceed every random baseline; best random smooth 33.2, best random blocks 27.0). kappa = 3 was already negative. kappa = 10 remains valid (6.97 vs best random 3.27).
- No other criterion fails. Stage 1 reach criterion 4.1.9 PASSES at the converged grid (see D2).

## Per defect

**D1 (cap bypass via margin <= 0) - fixed.** Root cause: `check_cap`/`derive_cap` only tested cap <= d - margin; a non-positive margin made the rule vacuous. Change: `src/bsp/params.py` `check_cap` and `derive_cap` now require margin > 0, d > 0, cap > 0 and finite values. Evidence: `test_cap_negative_margin_rejected`, `test_cap_zero_margin_rejected` pass.

**D3 (cap mutable) - fixed.** `MaterialParams` is now `@dataclass(frozen=True)` (params.py); `materials.pore_size` re-runs `check_cap` at the point of use and asserts p <= d - margin (defence in depth against `object.__setattr__`). **Test changed (justified):** `test_cap_mutation_after_construction_caught` assigned `m.pore_cap_um = 10.0` and expected it to succeed; the required behaviour (immutable cap) makes that assignment raise. The test now asserts the rejection, that the cap is unchanged, keeps the original invariant (pore_size <= d - margin), and adds a forced-bypass check that `pore_size` still raises. No threshold touched.

**D2 (stage 1 mesh dependence) - real discretisation bug, fixed; converged error reported.** Investigation: with the old definitions the reach error grew 0.2% -> 5.19% (N=80 -> 640). Two non-converging definitions: (a) the averaging strip was 3 cells wide, i.e. 15 um at N=80 but 1.9 um at N=640; (b) the source was snapped to a cell centre (up to h/2 away from the physical centre, shifting it relative to the design field; first-order error in Ry). Re-evaluating the old design with only (a) fixed left Ry drifting 40.1 -> 37.7 (still converging), with (b) fixed too it converged to Rx 63.25, Ry 37.34 (7.2% below the old target), i.e. the old "0.02%/0.21%" was a property of N=80. Change (`src/bsp/stage1.py`): physical source centre (`source_centre`), reach measured from the source centroid, strip half-width a physical 5 um (`ray_geometry`, `REACH_STRIP_HALFWIDTH_UM`), smoothed-reach objective uses the matching first-sample distance; `cli.py` stage 1 now re-evaluates on N, 2N, 4N, 8N and reports the target error at every level. Design re-optimised (target recomputed with the converged definitions: Rx* 63.18 um, Ry* 40.44 um). Result (re-evaluated, filter radius fixed physically), max axis error: N=80 2.43%, 160 1.80%, 320 1.71%, 640 1.62%; successive changes 0.61%, 0.09%, 0.09%. So the criterion 4.1.9 (<= 5%) PASSES at the converged grid (error 1.6%, not 0.02%), and 4.1.11 is now a genuine convergence (successive change shrinking to 0.09%). Residual error is the gap between the smoothed objective reach and the measured crossing, not mesh dependence. `test_stage1_grid_refinement_trend` passes unmodified.

**D4 (window rows lose the margin through the tail factor) - fixed.** `tradeoff.py`: `squeeze_blocked` now means cap-admissible AND p_max (= cap x tail factor) <= d - margin. Consequence: window count falls 26 -> 19 of 2000 admissible (0.95%, CI 0.6-1.4%; thin scaffold 6.65%); squeeze becomes a (rarely sole) binding constraint, 634 failures. `stage1b` regenerated. **Test changed (justified):** `test_stage1b_csv_recompute` hard-coded `w.sum() == 26` (the pre-fix count); it now compares with `n_window` in the saved summary (the structural check `cond == in_window` is unchanged). This was unavoidable: the D4 test and the hard-coded 26 contradict each other once rows with margin < 1 um are removed.

**D5 (kappa=100 localisation vs random baselines) - claim redefined, result FAILS honestly.** Root cause: genuine scientific limitation. Extra optimisation experiments (different soft-island sizes, depths, alphas) all converge to IPR 22.7-23.0 under the 1% eigenvalue constraint, so this is the constrained optimum, not poor tuning; unconstrained random designs reach 33. `stage2.judge` now also requires IPR above every sampled random-smooth and random-block baseline (`beats_all_random_baselines`), reports the fraction of baselines >= optimised, keeps the old definition as `localized_vs_median_only`, and writes `random_baseline_caveat` into the verdict (summary.json and the figure text, which also prints "localisation claim NOT made"). Figure histogram shows the best random baseline. Evidence: kappa=100 `localized_claim_valid=False`, 25% / 5% of smooth / block baselines >= optimised. The adversarial test above stays red by design.

**D6 (stage 2 eigen targets mesh dependent) - fixed.** Targets are now the analytic continuum eigenvalues of the uniform rectangle (`continuum_uniform_eigs`), and the eigenvalue residual is enforced on the design grid AND a 2N grid in the objective (`Stage2Problem(refine=2)`), with the verdict requiring <= 1% on both. Independent 4N check (`refined_4N` in summary.json): max eigenvalue error 0.55% (kappa=3), 0.35% (10), 0.41% (100); IPR at 4N within 1.1% of design-grid IPR. `test_stage2_grid_refinement_ipr_and_eigs` passes unmodified. Stage 2 re-run: kappa=3 IPR 3.75 (negative), kappa=10 6.97, kappa=100 22.86.

**D7 (exploratory rows squeeze_blocked=1) - fixed** by the D4 definition (exploratory rows are never blocked; matches 02 R10). Test passes.

**D8 (uniform baseline overstated) - fixed.** `run_design` refines the 41-point scan with a bounded 1D minimisation. Reported best uniform error 21.95% at s = 0.491 (> 20%, so the baseline claim still holds, thin margin of 1.95 points).

**D9 (weak reduced-vs-2D validation) - partly fixed, rest honestly re-worded.** The nutrient comparison now uses the sweep's own 1D value (N=200) against a 2D solve on a different grid (100x100), so it is no longer the same discretisation; result: max reach error 0.70%, nutrient fraction diff 1.0% (< 2%). Not fixable cheaply: reach is validated on uniform s only (the radial model cannot represent non-uniform s) and constitutive code is shared. `summary.json` now carries `scope_note` saying the reduction is NOT validated for spatially varying designs. Criterion stays "weak evidence".

**D10 (label inconsistency) - fixed.** Every figure now carries the limitations line (`viz._stamp`), the footer says the unverified count is "read by this stage (count differs by stage; none verified)", stage 3 sensitivity text shows corner parameters and "no breach within t_end" instead of "corner_slow=0: inf", and the rank-correlation panel is titled as dominated by the binding constraint / not a global sensitivity measure. (The panel itself is unchanged: not replaced by a better sensitivity measure.)

**D11 (title read as feasibility) - fixed.** Stage 1b figure titles and summary.txt now state the window is a fraction of the swept unverified parameter box, with an arbitrary R*, not a statement that any scaffold is workable.

## Other changes
- `degradation.py` ledger: mass change computed as sum(1 - X) h^2 instead of X0_mass - X.sum() h^2 (large-number cancellation gave ~1e-9 relative round-off at tiny k_cat, which tipped `test_stage3_monotone_extreme_inputs` after the source-position change). Mathematically identical; ledger now 4e-15.
- Stage 3 values moved slightly (breach 925 s with feedback, 905 s off) because the reach/source definitions changed; absolute times remain meaningless.
- Results regenerated: stage1, stage1b (incl. thin_L400), stage2 (3 kappas), scale (re-run for labels), stage3, with consistent figure labels.

## Left unfixed / limitations
- D5 science: the optimiser cannot beat the best random disorder at kappa=100 under the eigenvalue constraints; the matching test stays red.
- D9: reduced model validated on uniform s only.
- D10: no improved sensitivity metric for stage 1b.
- Numbers in docs/04_BUILD_NOTES.md and 05_TEST_REPORT.md are superseded by this log and results/*/summary.json.
