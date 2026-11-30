# OPTION 3: Antibacterial barriers (wound dressings, implant coatings, catheters)

**Research simulation, not a medical device, parameters unverified.** Search date 2026-11-30, about 7 web searches, US-only engine. Everything below was seen only as search snippets or summaries; no full text or patent claims were read. "We could not find prior work" describes this search only.

## 1. Field snapshot
- Dominant practice: a dense or microporous outer skin with pores smaller than a bacterium (sub-0.5 um quoted in a review snippet) over a spongy absorbent layer, e.g. bilayer polyurethane/propolis + PCL/gelatin nanofibre dressing https://www.nature.com/articles/s41598-020-59931-2 (snippet only).
- Asymmetric/Janus/gradient dressings for exudate management are an active review topic: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11729271/ and https://www.sciencedirect.com/science/article/abs/pii/S0079642524000975 ; a 2025 bioRxiv trilayer uses pore-size and wettability gradients to drive exudate outward (capillary/Laplace argument, qualitative) https://www.biorxiv.org/content/10.64898/2025.12.09.692244v1.full.pdf (preprint, not peer reviewed).
- A 2025 biomimetic dressing argues interconnected pores inherently weaken the barrier and uses a non-porous "brick-and-mortar" layer instead: https://www.sciencedirect.com/science/article/abs/pii/S0142961225005587 (snippet only). This directly challenges a pore-size-only strategy.
- Bacteria are not rigid spheres: S. aureus found in bone channels 2-3x narrower than the cell; E. coli (0.8 um wide) traversed 0.4 um channels by growth/division; B. subtilis failed below 0.75 um; flagellar swimming stops near cell width. https://www.biorxiv.org/content/10.1101/2025.03.07.642077v1 ; https://www.pnas.org/doi/pdf/10.1073/pnas.0907542106 ; https://pubmed.ncbi.nlm.nih.gov/42023834/ ; membrane transfer by cell-wall deformation https://www.researchgate.net/publication/309204272_Bacteria_transfer_by_deformation_through_microfiltration_membrane
- Pore-scale biofilm/clogging models exist for porous media (pore-network, Damkohler framing) but for soils/felts, not dressing membranes: https://link.springer.com/article/10.1007/s11242-025-02261-6 ; https://agupubs.onlinelibrary.wiley.com/doi/full/10.1002/2014wr016322 (snippets).
- Standards: EN 13726 (2023 revision) covers fluid handling, MVTR; critics note poor clinical relevance (https://pmc.ncbi.nlm.nih.gov/articles/PMC12074859/). A bacterial-barrier part existed in the 2002 series (Part 5); we could not confirm it in the 2023 scope. ASTM F1608 (airborne, packaging, LRV 1.7-4.3, caution on cross-lab comparability) https://store.astm.org/f1608-21.html is a packaging method, not a dressing method. Practical dressing tests: glass-hemisphere S. aureus model, phi-X174 phage penetration (https://www.cjter.com/EN/Y2023/V27/I25/3937). We could not verify ASTM F2101 (BFE) or ISO 11737 applicability.

## 2. Prior art closest to our toolkit
| Capability | Closest prior art | Verdict |
|---|---|---|
| S1 inverse design of c(x,y) with hard pore cap | Scaffold topology optimisation for target modulus/diffusivity (Kang/Lin/Hollister, see 08_NOVELTY); gradient-pore dressings are hand-designed (above). We found no adjoint design of a pore field with a hard bacteria-exclusion cap plus exudate/O2 targets. | partial |
| S1b blocking vs transport trade-off map | Qualitative "balance" statements in reviews (O2 flux set by pore size); no quantitative bacteria-blocking vs O2/exudate Pareto map found. Caveat: our own finding that pore size did not affect transport when gel mesh dominates may not hold for open dressings. | none found |
| S2 eigenvalue/localisation | No link to bacterial barriers found; physically irrelevant (no resonance requirement). | none found (and no rationale) |
| S3 degradation-driven erosion | Bioabsorbable dressings exist (e.g. US7041868B2 https://patents.google.com/patent/US7041868, snippet); biofilm-clogging/grow-through time models in porous media (above). Barrier lifetime under enzymatic/hydrolytic pore growth is a natural fit. | partial |

## 3. Genuine gap
We could not find prior work that formulates the pore-size distribution of a graded dressing as a constrained inverse-design problem, with a bacterial-exclusion constraint that includes cell-deformation and growth-through (not a rigid-sphere cutoff) and a time-dependent grow-through penetration time, against oxygen and exudate throughput; a defensible claim is a quantitative Pareto frontier of grow-through time vs oxygen/exudate flux for gradient-pore barriers. Why it matters: current gradient dressings are tuned empirically and reviews describe the barrier/breathability trade-off only qualitatively.

## 4. Required modifications
- Physics (about 10-15 d): replace the hard pore cap by a species-specific effective exclusion width w_eff = f(cell width, envelope stiffness, pressure, growth) with thresholds from the confinement literature (about 0.4-0.75 um for E. coli/B. subtilis; 65% of width for S. aureus division). Add a stochastic/branching "first-passage + growth" module for bacterial penetration time through a pore network (pore-network or random-walk on the 2D grid; 2D is a major limitation since real fibrous mats are 3D with tortuosity).
- Transport (about 5-8 d): oxygen steady diffusion-consumption through dressing into a wound bed with sink (reuse S1 solver, change units to O2 diffusivity in air-filled vs water-filled pores); exudate by Darcy/Lucas-Washburn (new, about 5 d); MVTR as a vapour diffusion output so it maps to EN 13726 numbers.
- Scales: pore 0.1-10 um (barrier skin), 10-300 um (absorbent layer), thickness 0.1-5 mm, grid must resolve sub-um pores (homogenised cells cannot; needs a subgrid effective-conductance rule).
- S3 reinterpreted (about 4 d): pore widening by hydrolysis/enzymes, and biofilm occlusion; time to breakthrough.
- Drop or demote S2 (0 d, but it removes a headline capability).
- Total about 25-35 days to a credible first result; 10 days for a rigid-pore-only screening version.

## 5. Parameter verifiability (5 most critical)
1. Effective squeeze threshold per species/pressure (cell envelope stiffness, turgor): measurable in microchannels; literature exists but conditions (agar, nutrients, force) differ from dressing. Confidence medium.
2. Bacterial growth rate/lag in wound exudate and under nutrient limitation (drives grow-through time): measurable, strain-dependent, highly variable. Medium-low.
3. Pore-size distribution and tortuosity of real membranes (SEM, porometry, mercury intrusion): measurable but 3D; our 2D map is a proxy. Medium.
4. Oxygen diffusivity/permeability of wet membranes and wound-bed consumption: dressing O2/MVTR measurable; wound-bed O2 demand weakly sourced. Medium for dressing, low for tissue.
5. Exudate rate and viscosity (chronic vs burn wounds): wide clinical range (order of magnitude); no single value. Low-medium.
All of the above are currently not backed by primary full texts in this repository.

## 6. Validation route
Cheapest credible: fabricate or purchase track-etched/electrospun membranes with graded pore sizes (0.2, 0.45, 0.8, 1.2 um) and run a grow-through/penetration challenge with E. coli and S. aureus on agar or in a diffusion chamber, plus MVTR (EN 13726 methods) and an O2 permeability measurement; compare time-to-breakthrough and flux against model with only the squeeze threshold fitted. Optionally the phi-X174 phage method as a viral analogue. Who: any wound-care/biomaterials microbiology lab or contract lab (the NHS Wales test service lists dressing testing; https://nwssp.nhs.wales/ourservices/smtl/services/testing-services/medical-device-testing/wound-dressings/ , snippet). Timeline 2-4 months, low cost (hundreds to low thousands USD in materials).

## 7. Impact and applications
- Beneficiaries: chronic/burn wound care, vascular access and urinary catheter dressings, implant coatings (porous cap over antibiotic reservoir), ostomy/barrier films.
- Downstream: design rules for pore skin thickness and graded layers; combination with a drug layer (links to Option 4).
- Friction: unclassified FDA product code FRO ("Dressing, wound, drug"), 510(k) route; barrier claims appear in cleared indications and some clearances rest on bench data only (https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfPCD/classification.cfm?ID=FRO , snippet). Any antimicrobial agent may trigger combination-product review (we did not confirm current guidance). Standards are fragmented; a simulation tool would not substitute for bench testing but could reduce prototype iterations. The market is crowded and incumbent products rely on simple bilayers, so a modelling-only contribution has limited commercial pull.

## 8. Risks (kill criteria)
- If microchannel/membrane experiments show penetration is dominated by defects, edges, adhesive seams, or wet-state pore swelling rather than nominal pore size, a pore-field optimiser is irrelevant.
- If a simple analytic bound (thin skin with pore < 0.2-0.4 um) already meets both blocking and O2/MVTR needs with margin, the optimisation adds nothing (the dense skin is cheap; trade-off may be trivial). Check this first, in 1-2 days, with an analytic estimate.
- If growth-through time in exudate is shorter than dressing wear time (1-7 days) for any pore size that admits useful O2 flux, the passive barrier cannot work without biocide.
- If 2D homogenised transport cannot reproduce measured MVTR within a factor of about 2 on commercial dressings.
- Our own earlier finding (pore size irrelevant to transport under gel mesh) suggests the trade-off could be flat for hydrogel-type dressings.

## 9. Scores (1-5)
- Novelty: 3 (graded-pore dressings are well studied; a quantitative grow-through/squeeze-aware Pareto map was not found).
- Fit-with-prototype: 3 (S1/S1b/S3 reusable; S2 irrelevant; needs 3D/subgrid and stochastic bacterial module).
- Verifiability: 3 (membrane and bacteria parameters are measurable; wound-bed ones are not).
- Validation-ease: 4 (cheap commercial membranes, standard microbiology, existing test labs).
- Impact: 3 (real clinical need, but crowded market and incumbents are good enough).
- Time-to-first-result: 4 (rigid-pore screening in about 10 days; credible version 25-35 days).

## 10. Recommendation
**Pursue-with-changes** (confidence medium, about 60%). Reframe from eigenvalue design to a squeeze-aware bacterial barrier vs O2/exudate trade-off map, start with the 1-2 day analytic kill-check, then a membrane grow-through experiment. Do not claim S2 relevance. Before any paper or patent, run a proper patent search (CPC A61L 15, A61F 13) because we only saw incidental patent hits.
