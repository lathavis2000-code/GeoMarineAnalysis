# 10_ACOUSTIC_TEST_REPORT: independent adversarial verification of the acoustic prototype

Research simulation, nondimensional, not validated against experiment. Scope: `biospectral/acoustic/`, `docs/09_ACOUSTIC_NOTES.md`, `docs/options/OPT_1_acoustic.md`. The verifier did not edit existing source; added only `acoustic/tests/test_adv_checks.py` (fast, 6 tests, 18 s) and `acoustic/tests/test_adv_probes_full.py` (slow, gated by `ADV_FULL=1`, 3 tests, 82 s). Nothing committed or pushed by the verifier.

## 1. Verdict

**The solver is sound; the headline comparison is accurate as stated but its interpretation is weaker than the numbers suggest.** Numerics (PML, energy balance, transfer matrix, convergence, reciprocity, reproducibility) PASS. All reported numbers reproduce from the raw spectra. The designed panels do show a larger band-averaged TL than the 40 volume-matched smooth/block random fields in this model, and that gap is robust to 2-5 % tolerance, frequency-grid refinement and N refinement. But:

- against a fairer null (equal-volume random soft islands, the same structure type) the kappa = 10 advantage is NOT significant (5 of 24 islands match or exceed the optimised design at eta 0.01 and 0.05);
- an optimiser-free search that selects on the forced TL directly, with 60 to 300 forward solves, matches or exceeds the eigenvalue/IPR optimiser at both kappa;
- the advantage is a single resonance of a soft island (kappa 10) and does not need the IPR objective (alpha = 0 designs reach 4.6 to 5.3 dB).

Verdict: the authors' own conclusion ("nothing here supports a claim of a better barrier"; the effect is one design vs 40 random fields) is **confirmed and, if anything, understated**. The statement "optimised design beats random disorder" is valid only as "one design from the eigenvalue/IPR optimiser has higher band-mean TL than 40 equal-volume smooth/block random fields". It does not support "IPR optimisation produces better TL than random or than simple search". Acceptable as a methods-benchmark prototype; not acceptable as evidence for a barrier design. No defect blocks use as a prototype.

## 2. Claims table

| # | Claim (source) | Result | Evidence |
|---|---|---|---|
| 1 | Full pytest suite = 20 tests, about 50 s (notes sec. 2) | PASS | 20 passed in 52 s (4 cores). With the verifier's tests: 26 passed, 3 skipped in 107 s. |
| 2 | `cli run --quick` takes 35 s | PASS | Cold run into an empty output directory: 35 s reported, 36.3 s wall; band_metrics.csv byte-identical to the saved quick run. (A rerun with the optimiser cache warm takes 13 s.) |
| 3 | Full run 7.6 min | PASS (from log) | `summary.json` runtime_s = 7.56 min. Not re-run (about 8 min). |
| 4 | `bsp/src`, `biospectral/tests`, existing docs untouched | PASS | `git diff --stat 3e08261 HEAD -- biospectral/src biospectral/tests` empty (3e08261 = last commit before the acoustic work); docs diff = only the added `09_ACOUSTIC_NOTES.md`; working tree clean at the end. Author's own test hashes bsp before/after. |
| 5 | Headline table (designed median/range, random median/IQR, uniform, shuffled, fraction random >= designed) | PASS | Recomputed from `spectra.npz` (mean over 240 freq): all six cells equal the notes to 0.01 dB (e.g. kappa 10 eta 0.05: designed median 6.26, random median 2.45, uniform 1.89, shuffled 2.29, 0/40 random >= designed). band_metrics.csv agrees. |
| 6 | Median-over-frequency metric: kill criterion triggered at eta 0.01 | PASS | Recomputed: one random field reaches the designed median at both kappa at eta 0.01 (kappa 3: 1.31 vs max random 1.31; kappa 10: 2.41 vs 2.45). |
| 7 | "Optimised beats random" (equal-volume smooth+block, rank p 0.049) | PASS as stated, MISLEADING in general | True for 40 smooth+block fields; effective n is 1 design (7 of 8 starts: peak at omega 5.28 to 5.31; start 6 at kappa 10 is a different design with its peak at 8.9 and similar mean TL). p sits on the floor by construction. |
| 8 | Fairer null: equal-volume random soft islands (same structure type) | FAIL for the claim | 24 random ellipses, soft low-c island in stiff matrix, mean(s) matched to 1e-12. kappa 10 band TL (eta 0.01/0.05/0.1): islands median 3.27/4.77/6.40, max 5.07/6.81/8.75 vs optimised 4.35/6.12/8.04; islands >= optimised 5/24, 5/24, 3/24 (rank p 0.48, 0.48, 0.32). kappa 3: islands median 0.80/2.35/4.24, max 0.95/2.56/4.63, 0/24 reach the optimised 1.66/3.47/5.66 (p floor 0.08 with n = 24). |
| 9 | Optimiser-free direct-TL search (reduced to the same equal volume) | FAIL for the claim | Selecting on forced TL (eta 0.05, 96-freq proxy, confirmed on 240 freq). kappa 10: best of 100 random islands 7.63; (1+4)-ES on island parameters, 200 solves 7.89; ES on a smooth 10x13 field 6.30; optimiser 6.12 (random smooth/blocks best of 100 each: 3.19/4.66 proxy). kappa 3: best of 300 random 2.66; ES on smooth field 3.81 vs optimiser 3.47 (eta 0.01: 2.40 vs 1.66; at eta 0.1 smooth ES 5.54 < 5.66). So IPR/eigenvalue machinery is not needed to reach, and does not reach, the best TL available in this model. |
| 10 | Advantage is a narrowband soft-island resonance near omega 5.4 | PASS with correction | Peak at omega 5.28 to 5.31 (not 5.4), about 20 dB at eta 0.05, about 1 omega wide (broad), plus a smaller peak near 7.5. Elsewhere close to the random cloud. Not at a constrained Dirichlet eigenfrequency (3.96, 5.72, 6.73). |
| 11 | alpha = 0 designs already reach 4.6 to 5.3 dB at kappa 10, eta 0.05 | PASS | From band_metrics: alpha 0 gives 4.60 and 5.27 (IPR 2.38, 3.12); at kappa 3 only 2.53/2.56, near random. Advantage not specific to localisation. |
| 12 | Narrow resonance would not survive 2-5 % tolerance (adversarial hypothesis) | NOT SUPPORTED (design is robust) | Band TL (240 freq), baseline kappa 10 eta 0.05 = 6.12: iid 2 %/5 % noise 6.10 to 6.15; spatially correlated (3-cell) 2 % noise 6.08 to 6.16; 5 % correlated 6.01 to 6.32 (peak 18.7 to 20.8 dB); global c x 0.95..1.05 6.10 to 6.15; x-shift 1-2 cells 6.05 to 6.12; y-shift of island by 1-2 cells 5.05 to 6.86; x-scaling of the panel +-5 % 5.87 to 6.86, +-10 % 5.33 to 7.28. All above the random median 2.45 and max 3.14. kappa 3: all perturbations 3.29 to 3.60 vs random max 2.53. Note: some shifts INCREASE TL (y-shift -2 cells: 6.86), evidence that the eigenvalue/IPR objective is not the TL optimum. Larger errors (> 10 %) and manufacturing noise at grain scale were not tested. |
| 13 | Frequency sampling under-resolves narrow resonances at eta 0.01 (notes sec. 5) | PASS, concern overstated | 240 vs 480 vs 720 points: opt 4.351 / - / 4.358 (kappa 10, eta 0.01), 1.662 / 1.663 (kappa 3); random and uniform change at most 0.003 dB. Sampling error < 0.01 dB. |
| 14 | Eta sweep (0.01, 0.05, 0.1) | PASS | Ordering designed > random median holds at all six cells (table in claim 5). Margin over the damped uniform slab is 1.9 to 4.4 dB at eta 0.1; it grows as eta falls only because uniform damping is negligible. |
| 15 | Panel-length sensitivity | PASS (limited) | Stretching the design in x by +-5 / +-10 % changes band TL by -0.8 to +1.2 dB (kappa 10, claim 12), i.e. resonance moves smoothly; no cliff. A different panel length with a re-optimised design was not run (would need a new optimiser run; INCONCLUSIVE for that sub-question). |
| 16 | N refinement of the band TL (N = 32 vs 48 vs 64) | PASS | Optimised design resampled (bilinear) to N = 48/64: kappa 10 eta 0.05: 6.12 / 6.29 / 6.20 (kappa 3: 3.47 / 3.37 / 3.38). Random medians drift down with N (2.44 / 2.27 / 2.06), so the gap grows. Re-optimised at N = 48 (seed 0, same settings, eigenvalues within 1 %, IPR 6.97): 5.80 / 7.67 / 9.33 vs random 1.12 / 2.22 / 3.60 at eta 0.01/0.05/0.1. Independent optimiser runs at different N differ by 1.5 dB in absolute TL; qualitative advantage over random holds. |
| 17 | PML reflection max 3.3e-6 (modes 0..3, omega >= 1.1 x cutoff) | PASS | Re-measured on h = 1/32 and 1/48, modes 0..3, omega 3.6 to 9.95, both ends, down to 1.05 x cutoff: max 9.9e-5 (just above cutoff). Near cutoff (1.02 x): 2.5e-3 to 4.1e-3, as in notes. Weaker PML (sigma0 = 20 or 0.25 thick): 1.3e-2 to 1.5e-2, so the margin depends on the chosen defaults. |
| 18 | Duct rigid sides vs Dirichlet-sided eigenproblem: consequences | PASS (limitation real, correctly flagged) | Dirichlet modes of the design: 3.96, 5.72, 6.73 (targets met). Neumann-sided modes of the panel: 0, 3.06, 3.62, 4.52, 5.80 ...; x-Dirichlet/y-Neumann: 3.34, 4.73, 5.55, 5.77 ... The forced peak at 5.28 matches none of the Dirichlet targets and the y-shift test finds better TL for shifted islands. The eigenvalue/IPR objective is therefore an indirect proxy for TL in this configuration; consequence confirmed by claims 9 and 12. |
| 19 | Energy balance | PASS | F_left - F_right equals the independently computed dissipation omega^2 Im(m) integral |p|^2 to 4e-15 relative, eta 0 to 0.1, at 8 frequencies including the resonance, on the optimised design. T <= 1. Net left flux = T + absorbed to 4e-8. |
| 20 | Transfer-matrix agreement | PASS | Re-ran `cli verify`: max abs TL error 0.017 dB (uniform eta 0.05), 0.054 dB (two-layer eta 0) at N = 32; second-order convergence (author's tests). |
| 21 | Reciprocity (not in author's suite) | PASS | Mirror-image panel (x flip): TL identical to 3e-11 dB; y flip identical in the full band (band-mean equal to 3 decimals). |
| 22 | Reproducibility | PASS | Cold quick run in a fresh directory reproduced the saved band_metrics.csv byte for byte. |
| 23 | IPR does not predict band TL within random ensemble | PASS | Spearman rho 0.11 to 0.28 (notes); consistent with claims 8 to 11. |
| 24 | Every figure carries the label | PASS | One `savefig` in `plots.py`, called only through `_save`, which stamps "research simulation, nondimensional, not validated against experiment" plus the limitation line. Viewed fig_tl_curves_kappa10.png and fig_verification.png: label visible. Applies equally to quick figures. |
| 25 | Notes avoid novel/first/proven and qualify "beats" | PASS | No "novel", "proven", "first-ever", "state of the art", "beats", "outperform" in `09_ACOUSTIC_NOTES.md`; closing line "Nothing here supports a claim of a better barrier". See defect D8 for residual wording. |

## 3. Defects

Severity: High = changes how the main result should be read; Medium = misleading but disclosed or easily fixed; Low = cosmetic or wording.

| ID | Sev | Defect | Evidence / fix |
|---|---|---|---|
| D1 | High | The random baselines (smooth and 4x4 blocks) are not of the same structure type as the optimised design (single soft island in stiff matrix). Against equal-volume random soft islands the kappa 10 advantage is not significant (5/24 islands >= optimised; rank p 0.48). The notes' "equal-volume fair null" is therefore not fair in the sense that matters. | Claim 8. Add an island-type null to `designs.py` and report it alongside smooth/blocks. |
| D2 | High | No optimiser-free baseline. A direct random search or small ES on the forced TL, with 60 to 300 forward solves, reaches 6.3 to 7.9 dB at kappa 10 (eigen/IPR optimiser 6.1) and 3.8 dB at kappa 3 (3.5). The eigen/IPR pipeline (cost about 7 min) is not shown to add anything over a few hundred TL evaluations. | Claim 9. |
| D3 | Medium | Effective sample size is one design per kappa (7 of 8 starts coincide; the 8th is a different design with similar mean TL). Variation between independent optimiser runs (N = 32 vs N = 48 re-run) is about 1.5 dB, comparable to the margin over the best random fields at eta 0.05 for kappa 3. The p = 0.049 floor is an artefact of 40 random samples. Disclosed in the notes. | Claims 7 and 16. |
| D4 | Medium | The optimiser objective (Dirichlet eigenvalues + IPR) is mismatched to the forced rigid-duct problem; shifting the island by 2 cells raises band TL from 6.12 to 6.86 and the peak is not at any constrained eigenfrequency. Disclosed in the notes as a limitation, but its consequence (design is not even locally TL-optimal) is not stated. | Claims 12, 18. |
| D5 | Low | Notes sec. 4 and sec. 5 give the peak as 5.3 to 5.5 and the task brief as about 5.4; measured peak is 5.28 to 5.31 for 7 of 8 starts (start 6 peaks at 8.9). | Claim 10. |
| D6 | Low | Notes sec. 5 says band means "carry sampling error" at eta 0.01 due to a 0.03 frequency step; measured error is below 0.01 dB (240 vs 720 points). The warning is harmless but over-cautious. | Claim 13. |
| D7 | Low | PML quality near mode cutoffs (reflection 2e-3 to 4e-3, evanescent return up to 6 %) can ripple TL locally around omega = 3.14, 6.28, 9.42; defaults (sigma0 = 40, thickness 0.5) matter: with sigma0 = 20 or thickness 0.25 the worst reflection is 1.3e-2 to 1.5e-2. Not a problem for the band means checked, but TL values within about 2 % of a cutoff should not be read quantitatively. | Claim 17. |
| D8 | Low | Notes sec. 4 uses "designed advantage over uniform/random" and `analysis.py` flags `designed_better_than_random` and `designed_useful` from a single rank test. These flags are True in `summary.json` for all six cells and could be quoted without the one-design caveat. Rename or add the caveat to the field. | Claim 7. |
| D9 | Low | Kappa 3 designs fail the bsp localisation acceptance (IPR 3.7 < 6) yet are reported as "designed" winners; flagged in the notes, repeated here because the TL advantage there is then not attributable to localisation at all. | Notes sec. 4; claim 11 (alpha 0 designs at kappa 3 are at the random level, 2.5 dB, so IPR weight does contribute there). |

No defect of severity High affects numerical correctness. No defect was found in the solver, the flux definition, the PML, the loss model or the metric computation.

## 4. Reproduction commands

```
cd biospectral/acoustic
python -m pytest -q                                  # 20 author tests + 6 fast adversarial tests (3 slow skipped)
PYTHONPATH=src python -m acoustic.cli run --quick --out /tmp/qcold   # cold quick run, about 35 s
PYTHONPATH=src python -m acoustic.cli verify
ADV_FULL=1 python -m pytest tests/test_adv_probes_full.py -q -s      # island null, direct TL search, N refinement (82 s)
git diff --stat 3e08261 HEAD -- ../src ../tests      # bsp and existing tests unchanged (empty)
```
Fast adversarial tests (`test_adv_checks.py`) cover: headline recomputation from `spectra.npz`, energy balance / reciprocity / flux closure on the optimised design, PML reflection on two grids, frequency-grid convergence (240 vs 480), tolerance (2 % and 5 % correlated noise, island shifts, c scaling), and wording/figure-label checks. The slow file asserts the unfavourable findings (some random island >= optimised; best-of-60 TL-selected island beats the optimiser; N refinement stable). Larger probes (720-frequency sweep, 24-island null at all eta, 300-trial random search, ES hill-climbs, perturbation grid, N = 48 re-optimisation) were run with throw-away scripts whose settings are described in the table above; random seeds: islands rng(7), search rng(123).

## 5. Plain-language summary (5 lines)

1. The simulation sends a plane sound wave through a damped 2D panel in a rigid duct and measures how much energy gets through; the solver is accurate (checked against exact slab formulas, energy conservation, absorbing-boundary tests).
2. In this model, one panel designed by the eigenvalue/localisation optimiser blocks more sound, averaged over the band, than 40 random panels of equal material, mainly through one soft-island resonance near omega 5.3, and this gap survives 2 to 5 % design errors and finer grids.
3. It does not show that localisation or the optimiser is the reason: random panels built from the same kind of island sometimes do as well, a direct search on the transmission loss does better, and designs without any localisation goal do nearly as well.
4. It is one design per contrast, a scalar 2D duct with constant loss, no real materials, no manufacturing limits, and no experiment.
5. Treat it as a working test bench and a cautionary benchmark (disorder and simple search are strong competitors), not as evidence for a better barrier.
