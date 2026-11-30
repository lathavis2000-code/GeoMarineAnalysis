# OPT 6: original cancer-cell migration barrier (anti-invasive scaffold / in-vitro mechanobiology tool)

Research simulation, not a medical device, parameters unverified. Search: 3 new web searches (1 extended) plus the 08_NOVELTY snippet set; everything is snippet-only, no full text opened. "We could not find prior work" describes this search only.

## 1. Field snapshot
- Two invasion modes are textbook: protease-dependent (MT1-MMP) vs protease-independent squeeze. Wolf et al. JCB 2013 (https://rupress.org/jcb/article/201/7/1069/37186/Physical-limits-of-cell-migration-Control-by-ECM): MMP-independent migration arrests at roughly 10% of nuclear cross-section (snippet).
- The pore-cap leg is contested. Wisdom et al. Nat Commun 2018 (https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6175826/): in synthetic matrices cells migrate protease-independently if the matrix is mechanically plastic (force-dilated pores); low-plasticity networks block them.
- 2025 PNAS / bioRxiv work (https://www.pnas.org/doi/10.1073/pnas.2520717123, https://www.biorxiv.org/content/10.1101/2025.10.24.684403v1.full), snippet only: protease-independent invasion in collagen needs low density / telopeptide-deleted (less cross-linked) collagen; enlarging pores of intact collagen did not restore it; pan-MMP inhibitors blocked both mesenchymal and amoeboid invasion in that setup. Implies cross-linking/plasticity, not pore size, is the controlling variable.
- Older view: pore size controls the phenotype (https://www.researchgate.net/publication/273321493_The_phenotype_of_cancer_cell_invasion_controlled_by_fibril_diameter_and_pore_size_of_3D_collagen_networks). Amoeboid melanoma migration reportedly does not need MMP-9 catalytic activity (snippet).
- Spheroid invasion assays in tunable collagen/alginate gels are routine (https://pmc.ncbi.nlm.nih.gov/articles/PMC11665421/ , snippet); stiffness effect on invasion flips sign with pore size (snippet, stiffness via glutaraldehyde).
- Matrix force transmission / mechanical cell-cell communication: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9280074/ , https://www.biorxiv.org/content/10.1101/2021.08.17.456669.full.pdf. Anti-metastatic capture scaffolds (different strategy): https://www.nature.com/articles/ncomms9094.
- Clinical reality: anti-MMP drugs failed in trials (general knowledge, not searched here), and any implanted barrier faces tumour heterogeneity, immune and foreign-body response.

## 2. Prior art closest to our toolkit
- S1 (reach under pore cap, inverse design): partial. Protease reaction-diffusion in hydrogels and invasion models with pore size exist (PMC4972608, PMC3615222 via 08). We could not find the constrained inverse-design framing.
- S1b (trade-off / feasibility window): partial. Concept routine; a sweep is a weak contribution by itself. Our window (0.95% of an unverified box) and "pore size does not enter transport" are model artefacts.
- S2 (eigenvalue-targeted stiffness field, IPR vs random baselines): method known in phononics (arXiv 1802.07214, 2605.26435, via 08). Application to mechanobiology: we could not find prior work. Physical link from modes to cell behaviour: none found, none established.
- S3 (degradation erosion): partial/known in degradable-hydrogel modelling; our version has meaningless absolute times.
- Verdict overall: components known; the cancer-barrier combination not found, but the biological premise is contested (section 8).

## 3. Genuine gap
A paper could safely claim: "We pose protease reach plus a hard pore cap as a constrained inverse-design problem and report, with random-disorder baselines, when optimised stiffness fields add anything, within an explicitly unverified parameter box" (a simulation-framework claim, no efficacy). Matters because the baseline-vs-optimisation negative result (kappa=100) is a reusable methodological caution, and because the framing makes plasticity-override testable as a falsifier.

## 4. Required modifications (therapeutic path vs tool path)
Both paths:
- Add matrix plasticity / stress-relaxation as a state variable (pore dilation by cell force, irreversible). Without it the pore cap is a false constraint given Wisdom 2018. New module `plasticity.py`: pore radius evolving with cell force and relaxation time; cap becomes dynamic. 6-8 days.
- Replace squeeze threshold with nuclear cross-section/area criterion (~10% of nuclear area, Wolf) and a cell-type distribution. 2 days.
- Cross-link/telopeptide state as a parameter in the transport and plasticity coupling. 2 days.
Therapeutic path adds: heterogeneous cell population (mixed mesenchymal/amoeboid, fractions, switching rate), MMP-independent route probability, tumour-side boundary conditions, foreign-body response, 20+ days and still unvalidatable computationally.
Tool path adds: map to a printable/castable gel recipe (e.g. collagen density, cross-linker, PEG-MMP-cleavable fraction) -> predicted invasion-distance readout; export design as a spec table. 5-7 days. Drop S2 resonance leg entirely (08: weakest leg).
Total tool path ~15-20 days to a predictions-ready package.

## 5. Parameter verifiability (5 most critical)
1. Squeeze threshold / nuclear deformability: LOW-MED confidence; Wolf gives an area criterion, varies by cell line (swept 2-7 um).
2. Matrix plasticity / stress relaxation time and its coupling to cell force: LOW; measurable by rheometry (creep-recovery) but the cell-force coupling is the unknown and may dominate.
3. MMP effective diffusivity, binding, decay in gel: LOW; measurable (fluorogenic substrate, FRAP) but in-situ MT1-MMP is membrane-bound, so a diffusive-reach model is questionable for the main invasive protease.
4. Fraction of protease-independent / amoeboid cells and switching rate: LOW; line-specific, plastic, heterogeneous in vivo.
5. Collagen cross-linking state and true pore distribution (SEM/confocal): MED for gels in vitro, LOW in vivo tissue.
None is verified at full-text level in this repo; 24 inputs flagged unverified.

## 6. Validation route (cheapest credible)
Cheapest 3D invasion assay: spheroid-in-gel invasion (08 Test A, reduced). One cell line (MDA-MB-231 or HT-1080, both commonly used for invasion; choose per lab stock), ~500-cell spheroids in 96-well ULA plates, embedded in collagen I at a matched-stiffness series varying (a) pore size via collagen concentration/polymerisation temperature and (b) cross-linking (telopeptide-intact vs pepsin-treated, or transglutaminase/glutaraldehyde), +/- pan-MMP inhibitor (e.g. GM6001) vs vehicle. Readout: brightfield time-lapse, invasion area / radial distance at 24/48/72 h (ImageJ, free). Rough cost: low hundreds to ~1,500 USD of consumables, 2-3 weeks, any cell-culture lab with a microscope (bioengineering/oncology core). Prespecified falsifiers: (i) invasion with MMP inhibitor is not reduced in high-plasticity gels while pore cap holds -> pore-cap leg dead; (ii) no invasion difference across designed vs random stiffness patterns -> spectral leg dead. Stronger but costlier: microfluidic confinement channels (Wolf-style), fluorogenic MMP reach (Test B), traction force microscopy (Test D). Benchmark data: Wisdom 2018 and Wolf 2013 datasets could be digitised for retrospective checks of a plasticity-extended model (no raw data access confirmed).

## 7. Impact & applications
- Tool framing: mechanobiology/organoid labs get a design-of-experiments aid for matrix recipes that isolate protease vs squeeze vs plasticity routes; a "negative-control matrix" for invasion assays. Users: matrix-biology and bioengineering labs, CRO assay developers. Friction: low (research use only), but crowded with commercial matrices (Matrigel, tunable PEG/HA kits).
- Therapeutic framing (anti-metastatic implant or post-resection barrier): large nominal impact, but regulatory path is a combination-device/biologic with oncology endpoints, 10+ years, and a design that must block heterogeneous, plastic cells in vivo. Not credible from this prototype.
- Downstream: spin-offs to Options 2/5 (selective-transport / scaffold), reuse of baseline-vs-optimised methodology.

## 8. Risks (kill criteria)
- Plasticity override: if cells in a plastic or poorly cross-linked matrix invade despite a hard pore cap and despite an MMP inhibitor (Wisdom 2018), the pore-cap leg is not a barrier. Design must then control plasticity/cross-linking, which our PDE does not model. Kill the therapeutic framing if experiment shows this at relevant conditions.
- Opposite risk: if 2025 results hold (invasion needs MT1-MMP in dense native collagen), then pore size is secondary and the protease reach leg matters, but MT1-MMP is cell-surface-tethered so diffusive "reach" is the wrong model. Kill if reach does not correlate with invasion distance.
- Cell heterogeneity: sub-populations (amoeboid, leader/follower, collective strands) evade a single mechanism; a barrier effective on the median cell can fail on a rare clone, which matters for metastasis. In vitro mean invasion hides this; report tail (furthest-invader) statistics.
- Matrix remodelling by cells (deposited/cross-linked ECM, fibroblasts) rewrites the designed field within days; stage-3 erosion times are meaningless as is.
- Protease-independent migration may bypass the reach leg entirely; reach-limited design only addresses the mesenchymal route.
- Nutrient window (<1% of box, viability dominant) suggests barrier thick enough to block invasion may starve host tissue; unresolved.
- Mechanical-signalling leg: no evidence linking designed modes to cell behaviour; at kappa=100 random disorder beats the optimised design; resonance in gels unsupported (08). Treat as high-risk and defer.
- Dual-use/safety: no concern identified for the in-vitro tool; therapeutic claims would need strict hedging.

## 9. Scores (1-5)
- Novelty: 3. Combination not found, but components known and premise contested.
- Fit-with-prototype: 3. S1/S1b/S3 fit; plasticity and heterogeneity missing; S2 loosely related.
- Verifiability: 2. Key inputs (plasticity coupling, protease route fractions) low confidence.
- Validation-ease: 4 (tool framing) / 2 (therapeutic). Spheroid assay is cheap and standard.
- Impact: 3 as research tool; 5 nominal but unreachable as therapy. Net 3.
- Time-to-first-result: 4. Spheroid assay in weeks; model extension ~2-3 weeks.

## 10. Recommendation
Pursue-with-changes, as an in-vitro-only "design tool for dissecting protease vs squeeze vs plasticity invasion routes in 3D matrices", not as an anti-metastatic therapeutic. The tool framing is more defensible: it needs no efficacy claim, uses the pore-cap-vs-plasticity controversy as the testable question, and the spheroid assay can falsify the central assumption in weeks and cheaply. Drop the resonance leg and any therapy language. Make plasticity the first modification; run the 3x2 spheroid experiment before any further modelling. Confidence: medium (60%) that the tool path yields a publishable, honest result; low (<10%) that a therapeutic path survives plasticity and heterogeneity. If the assay shows invasion despite the cap + MMP inhibitor, pivot the paper to "pore cap is insufficient", which is still a result.
