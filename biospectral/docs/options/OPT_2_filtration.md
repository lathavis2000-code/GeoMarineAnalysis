# OPTION 2: Size-selective filters and membranes

**Research simulation, parameters unverified.** All literature below was seen only as web-search snippets (about 6 searches, 2 extended, US-only engine); no full text or patent claims were read. "We could not find prior work" describes this search only.

## 1. Field snapshot
- The central framework is the selectivity-permeability trade-off with an empirical "upper bound": Robeson for gases; Mehta and Zydney for ultrafiltration (UF), comparing BSA selectivity vs hydraulic permeability, with the bound's shape matching parallel cylindrical pores with log-normal size distribution (https://pure.psu.edu/en/publications/permeability-and-selectivity-analysis-for-ultrafiltration-membran/). Follow-up on pore geometry: Kanani, Fissell, Roy, Zydney et al. (https://pure.psu.edu/en/publications/high-performance-ultrafiltration-membranes-pore-geometry-and-char/). Park, Kamcev, Robeson, Elimelech, Freeman review: https://www.fkit.unizg.hr/_download/repository/elimelech_review_on_membranes.pdf. TFC desalination bound: https://agris.fao.org/search/en/records/65de37a963b8185d9ca7a453.
- Isoporous / narrow pore-size distribution as a route to shift the bound: https://www.sciencedirect.com/science/article/abs/pii/S0376738821003379 ; pore size/shape distribution effects: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5041031/.
- Hindered transport: Renkin (1954) and Beck and Schultz (1972) (https://deepblue.lib.umich.edu/items/ce92d833-a2a6-43fb-baf6-9cc0fe72823d); sieving-coefficient cutoffs are standard in dialysis (SC 0.1 cutoff, 0.9 retention onset).
- Pore-size-graded filters: Gu, Kondic, Cummings pore-network model, Phys Rev Fluids 2023 (https://doi.org/10.1103/physrevfluids.8.044502; arXiv 2211.11125); sieving + adsorption follow-up (arXiv 2508.11820). Graded porosity optimisation of filter media by evolutionary strategies (https://www.sciencedirect.com/science/article/pii/S2352492824004902); data-driven inverse design of double-layer air filters (https://pubs.acs.org/doi/10.1021/acs.iecr.5c05154).
- 2025 in-silico work showing internal flow channeling limits microfiltration selectivity (https://www.sciencedirect.com/science/article/abs/pii/S0376738825010609; snippet only).
- Industry is dominated by manufacturing-controlled pore size (phase inversion, track-etch, isoporous block copolymers); design software is rarely the bottleneck.

## 2. Prior art closest to our toolkit
- **S1 (c(x,y) design with hard pore cap):** partial. Graded-pore filter design and optimisation exist (Gu et al.; evolutionary filter-media optimisation). A hard maximum pore size is simply the membrane nominal cutoff; it is the defining specification of every filter, not a novel constraint. Our diffusion/binding/decay reach model does not map to filtration (convective, sieving physics). Verdict: partial (concept known, our PDE not the right one).
- **S1b (trade-off map swept over parameters):** known. This is the upper-bound plot (Robeson/Mehta-Zydney) plus parametric design-space studies. Our "feasibility window as fraction of parameter box" is a different presentation of the same idea. Verdict: known.
- **S2 (eigenvalue targeting, localization):** none found for filtration. Also no physical role: filtration has no resonance or mode-localization objective. Possible peripheral link: acoustic/ultrasonic cleaning (out of scope). Verdict: none found, and not relevant.
- **S3 (degradation-driven erosion):** partial. Membrane aging/chemical degradation and fouling evolution are modelled in the literature (pore blocking, cake, adsorption in Gu et al.). Our erosion model is a coefficient-field decay, not fouling. Verdict: partial.
- Topology optimisation of porous filter/microchannel flow exists (Turing-pattern flow design, https://link.springer.com/article/10.1007/s00158-020-02580-w; snippet only). We found no level-set or density-based topology optimisation of an ultrafiltration membrane against the upper bound.

## 3. Genuine gap
Does a spatially graded pore field with a hard pore cap and feasibility window add anything beyond the upper-bound framework? Skeptical answer: very little as stated. The upper bound already is the feasibility frontier; a hard cap at the cutoff is the definition of the selectivity side; grading is explored (Gu et al.) mainly for fouling and lifetime, not selectivity-permeability. The only defensible claim: "We could not find prior work that computes, for a continuous graded pore-size field under a hard maximum pore size, the Pareto set of sieving coefficient vs permeability vs fouled-lifetime using Renkin-type hindered transport, and tests whether it exceeds the ideal parallel-pore bound." Prior expectation from theory: for a fixed pore-size distribution cut at a cap, selectivity is set by the largest pores and permeability by the smallest-resistance path, so grading in depth cannot beat a uniform isoporous layer on selectivity-permeability, only on lifetime. A well-posed negative or "bound is not exceeded" result is publishable only as a verification of the bound, a small contribution. Matters little unless lifetime under fouling is the objective.

## 4. Required modifications
- Replace diffusion-binding PDE with: Darcy/Stokes flow through pore field (hydraulic permeability from Hagen-Poiseuille per pore, series/parallel network), Renkin/Ferry hindered partition and diffusion, sieving coefficient S = Phi*K_c with concentration polarization (stagnant-film). 8-12 days.
- Pore-size distribution (log-normal) per cell, with hard cap and cap-violation tail probability. 3 days.
- Fouling module: standard pore blocking (complete, intermediate, standard) and cake with depth-dependent deposition, following Gu et al. pore-network adsorption. This is the heart of any graded-pore value. 10-15 days. Without it, drop the option.
- Replace S2 spectral module (not used). 0 days, but then prototype fit is just the optimisation scaffolding.
- Benchmarks: reproduce Mehta-Zydney bound with uniform pores; reproduce Gu et al. graded-lifetime result. 5 days.
- Total about 30-40 days to a credible first result; a toy version (no fouling) in about 10 days.

## 5. Parameter verifiability (5 most critical)
1. Pore size distribution (mean, sigma, cap): measurable (SEM, bubble point, dextran/PEG retention). Confidence high.
2. Solute hydrodynamic radius (proteins, viruses, particles): tabulated, high.
3. Hydraulic permeability / membrane resistance: directly measured, high.
4. Fouling rate constants (blocking coefficients, adsorption): feed-specific, must be fitted per feed; medium-low.
5. Pore tortuosity, surface porosity, and charge/adsorption effects (non-steric retention): medium; steric Renkin model fails for charged or adsorbing solutes.
Overall much better verified than the biological options, since all inputs are standard membrane characterisation.

## 6. Validation route
- Cheapest: compare against published UF datasets (Mehta-Zydney commercial membrane BSA selectivity vs Lp) and published isoporous membrane data; no wet lab needed for the uniform-pore benchmark.
- Graded design: buy or fabricate two-layer or graded track-etch/phase-inversion membranes and run dextran sieving + constant-flux fouling tests (a few weeks in any membrane lab). Candidate groups: Zydney (Penn State), Fissell, Cummings/Kondic (NJIT; modelling), isoporous groups (Wiesner/Elimelech-type labs). We have not contacted anyone.

## 7. Impact & applications
- Water and wastewater UF, virus filtration in bioprocessing, hemodialysis (cutoff design), air/mask filters, microplastics capture.
- Value mostly in fouling-limited lifetime and process cost; selectivity gains unlikely. Friction: manufacturing, not design, limits adoption; regulatory (NSF/ANSI, biopharma validation) is heavy but separate from a modelling paper.
- A pore-field optimiser would at best be a design-aid tool; membrane makers have in-house empirical know-how.

## 8. Risks (kill criteria)
- If the optimised graded field never exceeds the uniform-pore (isoporous) design on the selectivity-permeability plane and gives no lifetime gain beyond Gu et al. results, drop.
- If the novelty reduces to re-plotting the upper bound, drop.
- Fouling is feed-specific and poorly predictable; a model without calibrated fouling constants will not persuade membrane engineers.
- Our prototype's own finding (pore size did not matter when mesh dominates) shows the toy physics does not transfer; the filtration physics must be rebuilt, leaving little reused code.
- Steric-only models ignore charge and deformable solutes; applicability narrow.
- Manufacturing realisability of arbitrary c(x,y) fields is poor (membranes are made by self-organisation, not voxel placement).

## 9. Scores (1-5)
- Novelty: 2, graded pores, bounds and filter optimisation all exist; only a narrow combination remains.
- Fit-with-prototype: 2, S1 optimiser reusable but PDE, S2, S3 mostly irrelevant.
- Verifiability: 4, standard membrane characterisation inputs.
- Validation-ease: 4, public datasets and cheap lab tests.
- Impact: 3, large field, but design software not the bottleneck.
- Time-to-first-result: 3, toy in about 10 days, credible with fouling 30-40 days.

## 10. Recommendation
Drop as a standalone direction, or at most pursue-with-changes as a narrow fouling-lifetime study of graded pores with calibrated blocking models; the "pore cap plus feasibility window" framing adds little beyond the established upper-bound framework. Confidence: moderate (about 65%), limited by snippet-only literature review.
