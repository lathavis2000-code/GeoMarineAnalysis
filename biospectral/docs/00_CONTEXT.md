# Biospectral Laplacian Scaffold Prototype: Shared Context

All agents read this first. Work only inside `biospectral/` (docs/, src/, tests/, results/). Do not touch other repo files. Do NOT commit, push or open PRs.

## Idea (user's concept)
Use Laplacian-based inverse design to engineer a porous scaffold/matrix that limits cancer-cell spread. "Biospectral Laplacian" = designing the operator -div(c(x,y) grad u) = lambda u (eigenvalues/eigenmodes) via the coefficient field c(x,y) and pore geometry.

## Agreed scope and honesty rules
- This is a RESEARCH SIMULATION prototype, not a medical device. It cannot show that anything works on cancer. State this in every report.
- Stage 1 (build first): DIFFUSION model. Design pore structure c(x,y) so a diffusing enzyme (e.g. MMP) has a target spreading distance, with a pore-size CAP so cells cannot take the protease-independent "squeeze" route.
- Stage 1b: TRADE-OFF MAP. Sweep literature ranges (pore size, nuclear squeeze threshold, enzyme/nutrient diffusion coefficients, binding strength, nutrient demand). Score squeeze-blocking vs nutrient/drug transport/viability. Plot the workable window; an empty window is a valid negative result.
- Stage 2: MECHANICAL LOCALIZATION (the spectral part): optimize c(x,y) so low eigenmodes of -div(c grad u)=lambda u are localized (inverse participation ratio) and eigenvalues hit targets. Include a unit/scale check translating eigenvalues to Hz for realistic hydrogel parameters (wave speed ~ sqrt(G/rho), G ~ 1-100 kPa) to show which frequency regimes are reachable. Expect overdamping/scale mismatch to be reported honestly.
- Stage 3: DEGRADATION test: crude enzyme-driven stiffness loss to show how fast a static design erodes.
- Model only the passive barrier (enzyme transport, early force transmission); active nonlinear cell remodeling is out of scope and must be listed as a limitation.

## Known literature caveats (from prior research; cite and verify, do not invent)
- Oncotripsy (Heyden & Ortiz, arXiv 1512.03320; dynamical-model follow-up Schibber et al., arXiv 1911.12407): resonance targeting is theory plus in-vitro work on cells in suspension. Theory used ~80 kHz; experiments (Mittelstein et al., Appl Phys Lett 2020) used 0.5-0.67 MHz. A claim that selectivity is weaker than predicted is NOT supported by sources checked.
- Stiffness vs invasion evidence conflicts (64% of studies stiffer promotes invasion, 36% opposite).
- Small pores favor protease-dependent migration; large pores allow protease-independent migration.
- Binding inside hydrogels can slow molecules by orders of magnitude.
- The nuclear squeeze threshold is UNVERIFIED (evidence points to roughly 2.5-3 um in the systems checked, not a single number); treat as a swept range.
- Cell-scale 0.1-100 Hz rhythms vs hydrogel mode frequencies: scale mismatch expected.
- No prior work found combining Laplacian-eigenvalue scaffold design with cancer migration; phrase as "I/we could not find", never "novel/first".

## Handoff files (each agent writes its own, next agent reads)
- 01_PLAN.md (Planner)
- 02_DESIGN.md (Designer)
- 03_PARAMETERS.md (Biochemist: every parameter with value range, source URL, confidence, verified Y/N)
- 04_BUILD_NOTES.md (Builder)
- 05_TEST_REPORT.md (Tester)
- 06_FIX_LOG.md (Fixer)
- 07_RELEASE.md (Release verifier; final citations list, limitations, reproduction steps)

## Tech
Python 3 with numpy, scipy, matplotlib (install via pip if missing). Code in `biospectral/src/`, tests in `biospectral/tests/` (pytest), outputs in `biospectral/results/`.
