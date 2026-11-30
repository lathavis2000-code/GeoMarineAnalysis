# biospectral: Laplacian scaffold design, research-simulation prototype

**Research simulation, not a medical device, parameters unverified.** Nothing in this repository shows that any scaffold, stiffness field or resonance has an effect on cancer. 46 parameters are catalogued in `src/bsp/parameters.json`; none is fully verified against a primary full text (30 are labelled assumptions, 16 partially supported by search snippets). Stage 1b flags 24 of them as unverified inputs.

## What this is

A small Python package (`src/bsp`) that explores one idea on a 2D finite-volume grid: design a spatially varying coefficient field c(x,y) (pore structure or stiffness) by gradient-based inverse design, using the operator -div(c grad u) = lambda u and its diffusion/transport relatives. We could not find prior work combining Laplacian-eigenvalue scaffold design with cancer-cell migration; that is a statement about what we found, not a claim about the literature.

| stage | question | model |
|---|---|---|
| 1 | Can a pore-structure field give a target, anisotropic enzyme (MMP-like) reach while a hard pore-size cap (nuclear squeeze threshold minus 1 um margin) is never violated? | steady reaction-diffusion with binding, adjoint-gradient optimisation |
| 1b | How large is the parameter region where squeeze-blocking, nutrient viability, drug transport and enzyme reach are all satisfied? | 2500-sample sweep over literature ranges (reduced 1D radial model) |
| 2 | Can low eigenmodes of -div(c grad u) = lambda u be localised (inverse participation ratio, IPR) while the first three eigenvalues stay within 1% of targets? | scalar anti-plane Dirichlet problem, 3 stiffness contrasts kappa = 3, 10, 100 |
| scale | Which Hz regimes does c_s = sqrt(G/rho) give for G = 1-100 kPa, L = 0.1-100 mm? | analytic table plus numerical check |
| 3 | How fast does a static design erode under enzyme-driven stiffness loss? | coupled transport, degradation, eigenvalue tracking |

Modelled: passive barrier only (enzyme transport, early force transmission). Not modelled: active nonlinear cell remodelling, full elasticity (scalar anti-plane model only), resolved nm mesh and um pores (homogenised), cell biology of any kind.

## How to run

```
cd biospectral
pip install numpy scipy matplotlib pytest
python -m pytest -q                      # about 3 min, full suite
PYTHONPATH=src python -m bsp.cli stage1 --out results   # also: stage1b, stage2 (about 47 min), scale, stage3, all; --quick for a smoke run
```
Results are written under `results/` (seed 0 by default). Every figure carries the red label "research simulation, not a medical device, parameters unverified".

## Results summary (from `results/*/summary.json`, seed 0)

- **Stage 1.** Target reach Rx 63.18 um, Ry 40.44 um. At the converged grid (N = 640) the worst axis error is 1.6% (N = 80: 2.4%); successive grid changes shrink 0.61%, 0.09%, 0.09%. Best uniform (non-designed) field misses the anisotropic target by 22.0% (thin margin over the 20% criterion). Pore cap never violated. The earlier "0.02% / 0.21%" figure was a coarse-grid artefact and is superseded.
- **Stage 1b.** 19 of 2000 admissible samples (0.95%, 95% CI 0.6-1.4%) lie in the workable window; 6.65% for a thin 400 um scaffold. This is a fraction of an unverified parameter box with an arbitrary 50 um target, not a statement that any scaffold is workable. Viability (oxygen) is the dominant failure (1865 of 2000). Pore size does not influence transport in this model (pores far larger than the nm mesh), so the squeeze and transport scores are decoupled by construction.
- **Stage 2 (IPR of optimised mode).** kappa = 3: IPR 3.75, localisation NOT claimed. kappa = 10: IPR 6.97, localisation claim valid (best of 20 random smooth baselines 3.02). kappa = 100: IPR 22.86, localisation claim NOT valid because 25% of random smooth and 5% of random block baselines reach an equal or higher IPR (best 33.2).
- **Scale check.** f_11 = 2236 Hz at G = 10 kPa, L = 1 mm (matches analytic to 2.5e-5). Reaching 0.1-100 Hz needs L of centimetres to metres at these G; 80 kHz-0.67 MHz needs micrometres to tens of micrometres. Damping verdict depends on an unverified viscosity (underdamped at 0.2 Pa s, overdamped at 2 Pa s).
- **Stage 3.** Max pore reaches the (unverified, swept) 3 um threshold at about 925 s (905 s with feedback off); single-parameter sweeps range from 338 s to 9019 s, and the fast corner case breaches at about 88 s. Absolute times are meaningless; only the direction (erosion is fast relative to a static design) is a model output.

## Known failing test

`tests/test_adv_results.py::test_stage2_ipr_ratio_vs_equal_volume_random_not_just_median` is red on purpose. It asserts that no random equal-volume baseline reaches the optimised IPR at kappa = 100. That is false for this problem (25% do), so the test correctly reports a scientific limitation, not a code bug. It is not skipped, xfailed or edited. The software result is that the stage 2 verdict at kappa = 100 says "localisation claim NOT made". Details: `docs/06_FIX_LOG.md` (D5) and `docs/07_RELEASE.md`.

## What this cannot conclude

- Anything about efficacy against cancer, tumour spread, patients, or treatment.
- That any pore size, stiffness or frequency is biologically right (24+ parameters are unverified, including the squeeze threshold, MMP decay and binding constants, viscosity).
- That the oncotripsy-style resonance idea works in gels: the cited experiments are on cells in suspension, and the cited press text says it was less effective in solid gels.
- That the designs are manufacturable, or that the scalar model transfers to 3D elasticity.
- Anything about spatially varying designs from the reduced 1D model in stage 1b (validated on uniform fields only).

## Limitations

Mesh dependence at the percent level remains (stage 1 error 1.6-2.4% across grids; stage 2 eigenvalue errors below 0.6% at 4x refinement, IPR within 1.1%). Stage 1b sensitivity panel is a rank correlation dominated by the binding constraint and is not a global sensitivity analysis. Mesh-size relation (kT/G)^(1/3) is unconfirmed. Single soft-island localisation mode only. Run-times: stage 2 took about 47 min on the reference machine.

## Documentation map

`docs/00_CONTEXT.md` scope, `01_PLAN`, `02_DESIGN`, `03_PARAMETERS` (parameter sources), `04_BUILD_NOTES` and `05_TEST_REPORT` (numbers superseded where marked), `06_FIX_LOG`, `07_RELEASE` (verification checklist, citations, go/no-go).
