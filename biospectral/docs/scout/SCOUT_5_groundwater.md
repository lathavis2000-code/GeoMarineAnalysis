# SCOUT 5: groundwater and contaminant barriers (PRB, liners, GCL, sediment caps)

Research note, order-of-magnitude only. Date 2026-11-30. All literature items are web-search snippets only (no full texts opened); no authors/years beyond what snippets stated. "Not found" means "we could not find prior work" in about 8 US-only searches, a weak negative.

## Gate (evaluated first)

- **G1 Modes meaningful: PASS (trivially).** Diffusion/sorption is linear and cannot be overdamped in the gel/cell sense; relaxation time is a real quantity. Check: clay/GCL layer L = 1 m, effective diffusivity De ~ 1e-10 m2/s (typical order for clay, [U] from memory), retardation R = 1 to 50. Diffusive time L^2/(6 De/R) = 1.7e9 s (53 yr) at R = 1 up to ~2600 yr at R = 50; slowest relaxation mode tau1 = R L^2/(pi^2 De) ~ 1e9 to 5e10 s. Timescales match the decades-to-centuries service life. So mode-time is observable, but it is a derived quantity, not what regulators or designers specify.
- **G2 Spectral targeting adds value over direct end-metric optimisation: WEAK / lean FAIL.** The end metric (breakthrough time at 1% of source, or flux limit) is cheap to compute directly: 1D layered analytics (time lag, Barrer/Crank-type) or 1D/2D FV. The lowest eigenvalue is only a proxy for late-time decay, not for first breakthrough at a concentration threshold (breakthrough is an early-tail quantity, dominated by high modes and by the source boundary). Where 2D heterogeneity truly matters (geomembrane holes, cracks, preferential paths) the physics is advective/discrete-defect, not a smooth coefficient field. Nothing in the problem needs the eigenvalue formulation.
- **G3 Inputs sourceable, validation exists: PASS.** Typical De, Kd, R, K ranges are tabulated; CapSim (cap model), a 14-year field leachate-lagoon clay profile, and column studies exist as benchmarks.

Result: G1 and G3 pass; G2 is a soft fail. The brief says stop only on a clear failure; G2 is borderline-to-clear for the eigenvalue part, but the diffusion-reach-with-hard-cap + feasibility-map part is separable, so the full review below is done.

## 1. Field snapshot

- Breakthrough-time-based design of landfill composite liners is established, with design curves in two dimensionless parameters (concentration and flux) for GMB/CCL, GCL/SL and GMB/GCL/SL systems (Chen, Wang, Xie line): https://www.sciencedirect.com/science/article/abs/pii/S0266114415000060 ; PDF https://faculty.sustech.edu.cn/wp-content/uploads/2021/01/2021011517210355.pdf
- Analytical/semi-analytical models for diffusion + sorption + defects + cracks + mobile-immobile effects are plentiful (e.g. https://doi.org/10.3390/pr12071486 ; https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9135880/ ; https://link.springer.com/article/10.1007/s11356-023-27921-2).
- Probabilistic breakthrough: a 2025 Monte Carlo + analytical framework with random geomembrane defects gives failure probability vs attenuation-layer thickness (77.7% at 1.0 m to 35.5% at 3.0 m over 50 yr, per snippet): https://link.springer.com/article/10.1007/s11431-025-3330-3 . Clay-liner Monte Carlo of K, D, thickness: https://link.springer.com/article/10.1007/s44288-026-00812-y
- PRB design: multi-layer (activated carbon / zeolite / ZVI) thickness optimisation for cost vs residence time https://iopscience.iop.org/article/10.1088/1757-899X/245/7/072017 ; optimal in-situ PRB https://www.witpress.com/elibrary/wit-transactions-on-ecology-and-the-environment/216/36126 ; 2D analytical PRB breakthrough with optimal location/thickness https://doi.org/10.2166/wst.2022.423 ; simulation-optimisation Pareto designs (length, width, cost, remediation time).
- Sediment caps: breakthrough time, steady-state flux, time to steady state are the standard design outputs; CapSim and analytical models exist; Monte Carlo for active caps in mixed contaminants; amended caps in ITRC guidance: https://www.sciencedirect.com/science/article/abs/pii/S0883292709001164 ; https://www.ncbi.nlm.nih.gov/pmc/articles/PMC4802735/ ; https://projects.itrcweb.org/contseds_remedy-selection/Content/5%20Conventional%20and%20Amended%20Capping.htm
- Adjoint topology optimisation of reaction-diffusion exists but maximises reaction, not blocks transport: https://www.sciencedirect.com/science/article/abs/pii/S0017931022011930

## 2. Prior art per capability

| Capability | Closest found | Verdict |
|---|---|---|
| Eigenvalue-targeted design | none for barriers; phononics/applied math only (see 08_NOVELTY) | none found, but no demand either |
| Mode localisation | not relevant to barriers (no wave physics) | none found, not meaningful |
| Diffusion-reach / breakthrough-time / service-life design | standard in liner (Chen/Wang/Xie), cap (CapSim, 1% breakthrough), PRB (residence time, multilayer) | **KNOWN** |
| Feasibility map / probability of meeting criteria | Monte Carlo failure probability vs thickness (liners, caps); Pareto simulation-optimisation (PRB). No sweep over layering/heterogeneity under a hard material cap seen | **PARTIAL** |
| Fair-null benchmarking (random layering, direct search) | PRB layer-sizing papers use simple algorithms; none seen comparing to random/equal-volume nulls | partial / none found |
| Spatially varying 2D coefficient-field inverse design with hard cap | adjoint TO exists for reactors; none for contaminant barriers found | none found (snippet-level) |

## 3. The gap (one sentence we could safely claim)

"We could not find prior work that poses barrier layering/heterogeneity as an adjoint inverse-design problem under a hard bound on the transport coefficient (e.g. a maximum achievable sorption or minimum diffusivity set by a material), benchmarked against equal-volume random and direct-search nulls." Why it matters: only to the extent a real barrier has non-trivial heterogeneous design freedom, which is doubtful (see kill test); breakthrough-time and service-life design themselves are standard and must not be claimed.

## 4. Prototype modifications (days)

1. Replace eigen objective by transient breakthrough time t_b at a threshold at the downstream face (adjoint of 1D/2D transient diffusion with linear sorption R(x) and first-order decay k).
2. Add decay term and R(x); keep hard cap on D_min and R_max (material limits).
3. Validate against Chen/Wang/Xie closed-form time-lag/breakthrough for 1-3 layers and against CapSim for a cap case.
4. Nulls: layer-order permutations and random layerings (1D); equal-volume random inclusions (2D); Nelder-Mead on 3-5 layer parameters.

## 5. Validation route

Published closed forms for layered media (liner papers above), CapSim runs (public tool; Reible group lineage, not verified here), the 14-year clay lagoon profile cited in the liner literature, and column breakthrough datasets. Experiment would need a geotechnical lab (diffusion cell, weeks to months); not cheap.

## 6. Kill test (1 day, numpy)

Compute breakthrough time for 3-layer 1D stacks with fixed total thickness and fixed total "sorption budget" (sum of R_i L_i), over all permutations and all thickness splits, with and without decay. Prediction: (a) the best layering is the known one (high-R layer near the source / or decay-dominated ordering) and a 3-parameter direct search or enumeration finds it in seconds, so adjoint design is unnecessary; (b) the gain over uniform is within a modest factor (order 1 to 2x at fixed budget; not computed here). If enumeration matches the adjoint optimum and 2D heterogeneity gives no extra gain over best 1D layering (cross-flow averaging in a low-gradient diffusive field makes 2D structure largely irrelevant for a laterally uniform source), the idea is dead. Defect/crack-controlled breakthrough in real liners further reduces relevance of smooth fields. We expect the kill to trigger (confidence ~70%).

## 7. Scores (1-5)

Novelty 2 (only for the narrow adjoint+hard-cap+null framing); Gate-fit 2; Verifiability 4 (closed forms exist); Validation-ease 3; Impact 2; Time-to-first-result 4.

## 8. Recommendation

**Drop** (confidence ~75%), or at most a short methods note framed as a fair-null study of layering optimisation. Breakthrough-time and service-life design are already standard in liners, caps and PRBs, and probabilistic failure analysis is active; the toolkit's distinctive piece (eigen targeting/localisation) has no physical role here. A residual niche: a feasibility-map of cap thickness x amendment dose x seepage with a hard material cap, but Monte Carlo cap/liner design already covers most of it, and we could only partly confirm that from snippets.
