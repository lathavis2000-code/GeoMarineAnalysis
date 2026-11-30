# OPTION 5: Tissue-regeneration scaffolds (infiltration + transport + mechanical signal)

**Research simulation, not a medical device, parameters unverified.** Search date 2026-11-30; 7 web searches (standard mode, US-only engine). **Every item below was seen only as a search-result snippet; no full text was opened, no patent claims read.** Some hits carry far-future-looking arXiv numbers or inconsistent dates; reported as returned, not checked. A negative result here is weak evidence.

## 1. Field snapshot
- Computational scaffold design is crowded. Established lines: homogenisation-based topology optimisation for target stiffness plus maximal permeability, incl. hierarchical two-scale target-matching (https://escholarship.mcgill.ca/downloads/gh93h269s; inverse homogenization https://web.aeromech.usyd.edu.au:443/WCSMO2015/papers/1433_paper.pdf; Kang/Hollister, see 08_NOVELTY); TPMS (gyroid/diamond) with graded variants (https://www.frontiersin.org/articles/10.3389/fbioe.2025.1503582/full; https://orca.cardiff.ac.uk/id/eprint/134611/1/P-2020-5.pdf; https://pmc.ncbi.nlm.nih.gov/articles/PMC10215532); non-periodic MMC designs (https://elib.bsu.by/bitstream/123456789/338798/1/5.pdf); generative/ML inverse design (https://arxiv.org/pdf/2610.25565; https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9815236/; review https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11630859/).
- Mechanobiology-in-the-loop optimisation exists: Perier-Metz, Duda, Checa framework (https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9490117/), strain-targeted/graded scaffolds (https://www.ncbi.nlm.nih.gov/pmc/articles/PMC4714836/; https://pmc.ncbi.nlm.nih.gov/articles/PMC8450217), time-dependent bone-growth topology optimisation, and a caution that optimal initial mechanics do not ensure regeneration (https://pubmed.ncbi.nlm.nih.gov/34097188/).
- Pore-size windows are empirical rules of thumb: ~100 um for in vitro migration, ~200-300+ um for ingrowth/vascularisation, strength falling as pores grow, drops near 600 um in Ti (https://pmc.ncbi.nlm.nih.gov/articles/PMC5802344; https://doi.org/10.3389/fchem.2023.1190630; https://pubmed.ncbi.nlm.nih.gov/22401817/). Models say porosity and interconnectivity may matter more than pore size (https://pmc.ncbi.nlm.nih.gov/articles/PMC3770300; https://pmc.ncbi.nlm.nih.gov/articles/PMC5144865); oxygen-limited infiltration depth models exist (https://pmc.ncbi.nlm.nih.gov/articles/PMC3145227; unreviewed thesis https://math.dartmouth.edu/theses/undergrad/2026/Nikhar-thesis.pdf).
- Mechanotransduction: stiffness steers MSC fate (Engler 2006, https://cmgm-new.stanford.edu/biochem/biosci214/papers/Engler.pdf) via YAP/TAZ, but the evidence conflicts (stiffer is not always better; ligand density confounds; 3D differs; https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6236916/).
- kHz resonance in porous metal scaffolds has been explored (Deering/Grandfield, https://macsphere.mcmaster.ca/bitstream/11375/26670/1/2020_JMBBM_Deering_Grandfield.pdf), with minor damping sensitivity reported.

## 2. Prior art closest to our toolkit
- **S1 (target-reach design under a hard pore cap):** partial. The goal is REVERSED here: regeneration needs a lower bound on pore size (infiltration, ~100-300 um) plus an upper bound (strength, ~400-600 um), not a cap only. Constrained design of a coefficient field for transport targets is covered by permeability/diffusivity topology optimisation; the enzyme-reach framing has no regeneration analogue (growth-factor reach would be the analogue; we could not find a source posing it as a hard-window inverse problem, weak evidence).
- **S1b (trade-off map):** partial/known concept. Pore-size windows and oxygen-vs-infiltration trade-offs are routinely discussed and modelled; a parameter-box feasibility fraction with uncertainty is a workflow contribution, not a finding. Prototype's own result (pore size irrelevant to transport when gel mesh dominates) is a nm-mesh hydrogel statement; in 100-500 um macroporous solids pore size does matter, so this result does not transfer.
- **S2 (eigenvalue-targeted design, localization):** partial. Eigenfrequency/modal design of scaffolds for vibration stimulation: closest are Deering/Grandfield resonance simulations; we could not find eigenvalue-constrained inverse design of the coefficient field for this. Localization has no obvious regeneration use (we want uniform strain, not localised modes).
- **S3 (degradation-driven erosion):** partial/known. Degradation-coupled mechanics and time-dependent bone-growth optimisation exist (see section 1). Degrading scaffold while tissue replaces it is central here and the S3 coupling is conceptually apt, but PLGA/PCL/bioglass kinetics are well covered by FE models.

## 3. Genuine gap
We could not find prior work that poses a lower-bounded (infiltration) and upper-bounded (strength) pore-size window together with a prescribed local mechanical-stimulus target, and the low-order eigenfrequencies of the scaffold-tissue system, as one constrained inverse problem on a coefficient field with an explicit uncertainty-propagated feasibility fraction; it matters only if the stimulus (strain/frequency) window is credible, which is the weakest link.

## 4. Required modifications to the prototype
- Flip the constraint logic: pore size in [d_min, d_max] (infiltration/vascularisation floor, strength ceiling), plus connectivity/throat size, not a cap only (3 d).
- Replace squeeze/MMP physics with cell-infiltration (haptotaxis/proliferation, oxygen-limited Fisher-type front) and oxygen/nutrient consumption by cells; gradually revising S1b viability model, which already has oxygen (5-8 d).
- Mechanics: scalar anti-plane model is inadequate; need 2D/3D linear elasticity with homogenised E(porosity) (Gibson-Ashby-type or computed), strain/fluid-shear targets in the Prendergast octahedral-strain sense (8-12 d).
- Rescale to um-mm and MPa-GPa (bone 0.1-20 GPa vs hydrogels kPa); rewrite the scale check (2 d).
- S2 role: eigenfrequencies as a vibration-stimulation or avoid-resonance constraint; optional (3 d).
- S3: scaffold degradation vs tissue ingrowth co-evolution (5 d).
- Benchmark against a standard TPMS/gyroid and a published topology-optimisation scaffold (5 d). Total about 30-35 days; realistically a rebuild of the physics, not a retarget.

## 5. Parameter verifiability (5 most critical)
1. Pore-size window for infiltration (100-300 um) - medium; many experiments, but cell type, material and in vivo vs in vitro differ.
2. Mechanical stimulus window (strain, e.g. mechanoregulation thresholds) - low; model-dependent, conflicting evidence in 3D.
3. Cell oxygen consumption/proliferation/migration rates - medium for bulk values, low for in situ.
4. Scaffold effective modulus and degradation rate under load - medium-high for measured materials, low for new designs.
5. Vascular ingrowth and in vivo loading (patient, site, healing stage) - low; time-varying.

## 6. Validation route
Cheapest credible: benchmark against published scaffold data (compressive modulus and permeability vs pore size/porosity for gyroid/lattice; MSC infiltration depth in 3D-printed gradient scaffolds) as a retrospective test of the model, no new wet lab. Then a prospective test: PCL or hydroxyapatite printed lattices of 2-3 pore windows, seeded with MSCs/MC3T3, measure infiltration depth, viability at depth, compressive modulus. Who: a biofabrication/orthopaedic biomechanics lab (groups cited above, e.g. Checa, Grandfield, Hollister lines). A mechanotransduction test (strain target) is expensive and the answer would be long-term (animal study).

## 7. Impact & applications
Bone-graft and osteochondral scaffolds, craniofacial, spinal cages, dental; patient-specific printing; benefits orthopaedics and device makers. Friction: orthopaedic implants are regulated (FDA 510(k)/PMA, EU MDR), materials/degradation certification, and the field is mature with entrenched TPMS and commercial design software (e.g. general lattice-design tools). A research tool has low commercial pull; a design service would need a validated predictive claim.

## 8. Risks (kill criteria)
- Optimised designs do not beat a standard gyroid/TPMS or published topology-optimised scaffold on infiltration depth + strength at equal porosity (likely given crowded field): kill.
- Pore size remains a secondary variable to porosity/interconnectivity in the calibrated model, making the "window" claim trivial.
- Mechanical-signal target cannot be sourced consistently (conflicting YAP/stiffness literature, 3D vs 2D): the mechanotransduction leg then has no credible objective; drop that leg.
- Eigenvalue/localisation angle has no biological use here (uniform stimulation preferred): S2 contributes nothing; the project reduces to commodity topology optimisation.
- Prototype's scalar model fails for elasticity; a rebuild erases most reuse.

## 9. Scores (1-5)
- Novelty 2: crowded field; only the combined windowed + spectral + uncertainty framing might be open.
- Fit-with-prototype 2: physics, scales and constraint direction all change; reuse is the adjoint machinery and sweep workflow.
- Verifiability 3: bulk scaffold properties well documented; stimulus thresholds weak.
- Validation-ease 4: abundant published data and cheap printing; benchmarks exist.
- Impact 3: large field, but incremental and well served.
- Time-to-first-result 2: ~30 days for a credible rebuild.

## 10. Recommendation
**Drop (or pursue-with-changes only as a narrow methods note), confidence medium.** Computational scaffold design is among the most crowded of the options, the goal direction reverses, and the prototype's distinctive pieces (localisation, squeeze/protease reach) have little regeneration use. If pursued, limit to: uncertainty-propagated feasibility maps for pore-window + strength + oxygen with retrospective validation against published data, and treat mechanotransduction targets and eigenfrequency stimulation as exploratory.
