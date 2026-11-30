# OPTION 4: Controlled drug release (hydrogel / porous depots, graded matrices, inverse design of kinetics)

**Research simulation evaluation, not a medical claim. All items below were seen only as search-result snippets/summaries (about 6 searches, 4 extended, US-only engine); no full text opened. "Could not find prior work" describes this search only.**

## 1. Field snapshot
- Diffusion-controlled release from hydrogels/matrices is mature textbook territory (Fickian, Higuchi, Korsmeyer-Peppas, Weibull fits; swelling/erosion models). Zero-order release is a long-standing design target (reservoir, osmotic, geometry, gradient designs).
- Spatial inverse design of release already exists. (a) "Shape from Release" (Panetta et al., MPI-Inf / UC Davis): gradient-based topology optimisation of a 3D-printable shape to hit a target release curve, with printed prototypes reported close to targets; also licensed via UC (https://julianpanetta.com/pdf/shape_from_release.pdf, https://techtransfer.universityofcalifornia.edu/NCD/33798.html, snippet only). (b) 2026 Pharm Res paper on diffusion-controlled capsules: inverse design of initial drug distribution and/or spatially varying diffusivity (Bezier parameterisation, imperialist competitive algorithm); reports uniform loading is suboptimal for zero-order and that graded diffusivity gave no advantage for zero-order (https://link.springer.com/article/10.1007/s11095-026-04149-6, PMC13642407, snippet only).
- Optimal loading: "Optimal loading of hydrogel-based drug-delivery systems" (Penn et al., Bristol, https://arxiv.org/html/2202.02025.pdf); Georgiadis and Kostoglou (as named in snippet) allowed spatially non-uniform diffusivity as a free variable. Optimal initial profile: central core plus packets near the boundary (snippet).
- PILL-CoDe: automatic-differentiation inverse design of polypill geometry and excipient distribution for prescribed release; computational only (https://arxiv.org/pdf/2512.09154, preprint, snippet only).
- 3D printing: zero-order printlets (https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7465712/), material-gradient tablets with barrier layers giving near-linear release (https://www.sciencedirect.com/science/article/abs/pii/S0022354916323474), SA/V models (https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8471793/), review of ML/GA/ANN for 3DP release (https://doi.org/10.3390/pharmaceutics17050551, snippet; mentions GA inverse problems and ANN release-to-geometry).
- Local-depot penetration with binding is classical: Tzafriri et al. 2009, diffusion-limited binding, penetration depth falls with affinity, effective diffusivity reduced by (1+binding potential) (https://pubmed.ncbi.nlm.nih.gov/19438899/).
- Verdict: the field is crowded and already has PDE-constrained inverse design with printing and some experiments. This is the most competitive option for novelty.

## 2. Prior art closest to our toolkit
| Cap. | Closest prior art | Verdict |
|---|---|---|
| S1 (diffusion/binding/decay field c(x,y) to hit a target reach, hard pore cap) | Shape-from-Release and PILL-CoDe (adjoint/AD design of release from a depot, but target is a release-vs-time curve at the device boundary, not a tissue-side spatial reach); Tzafriri binding-limited penetration (analysis, not design); optimal loading/graded diffusivity papers (design of c and initial load, target flux). | **Partial**. Design of a coefficient field by adjoint is known; targeting anisotropic tissue-side reach (concentration/penetration length) with binding as a design variable and a hard pore cap: we could not find prior work. |
| S1b (trade-off map swept over ranges, sensitivity) | Generic parametric sweeps, DoE / response surfaces in formulation; Pareto fronts in 3DP release design (not verified). | **Known** as method; our specific blocking-vs-transport axes are cancer-specific and not meaningful here. |
| S2 (eigenvalue targeting, localization) | Eigenvalue/spectral view of diffusion release exists implicitly (release curve = sum of exp(-lambda_k t) modes; release time scales set by Dirichlet eigenvalues). Explicit eigenvalue-spectrum-targeted design of release kinetics: we could not find prior work. | **None found** (but plausible and mathematically natural; see Sec. 3). Localization (IPR) has no obvious drug-release use. |
| S3 (degradation-driven erosion) | Erosion/degradation-coupled release models are extensive (bulk/surface erosion, Monte Carlo pore models). | **Known**. |

## 3. Genuine gap
Single sentence a paper could claim: "A PDE-constrained design of a spatially varying binding-site density and diffusivity field in a hydrogel depot that targets a prescribed anisotropic tissue-side penetration length (reach) and a spectrally specified release-time hierarchy, subject to a hard pore-size cap, validated against a uniform-loading and a random-field baseline in a fluorescent-tracer release assay" (we could not find prior work posing the reach-plus-binding formulation; the release-curve-only inverse problem is clearly prior art and must not be claimed).
Why it matters: existing inverse designs match flux at the device surface; they do not control where the drug goes after release. For local delivery (tumour resection cavity, periodontal, ocular, perineural, intra-articular), penetration depth and anisotropy matter and are governed by binding (Tzafriri). Honest caveat: the 2026 capsule paper's result that graded diffusivity does not help zero-order release warns that our field may add little for pure release-rate targets; the value lies in the reach target, not the release curve.

## 4. Required modifications to the prototype
- Physics (3-4 d): swap cancer-specific framing for a depot geometry (source cavity plus tissue/hydrogel domain), time-dependent diffusion-binding with reversible binding (kon/koff, finite capacity) and optional first-order loss; the S1 steady-reach model is insufficient, need transient release curve M(t)/M_inf and spatial concentration profile at fixed times.
- Objectives (3 d): add release-curve objective (zero-order over 20-80% window, or target checkpoints), reach objective retained, and combined Pareto objective; adjoint through time stepping or reuse existing gradient with checkpointing.
- Manufacturability (3-4 d): map c(x,y) onto printable/fabricable parameters (crosslink-density gradient via layered casting, 2-4 layer step function, or infill-density), replacing the pore cap with a min-feature/max-gradient constraint; pore cap becomes a mesh-size window if a size-selective cargo (protein) is used.
- Baselines (2 d): uniform design, optimal initial loading (Georgiadis/Penn type), shape-optimised only. Must beat these, otherwise no claim.
- Parameter set (2 d): choose fluorescein/dextran or BSA-FITC as tracer in agarose/alginate/PEG-DA; literature D values. Optional: spectral S2 as release-time-scale analysis (2 d).
- Total: roughly 13-16 days to a defensible in-silico result; +10-20 d wet lab (external).

## 5. Parameter verifiability (five most critical)
1. Diffusivity D(x) of cargo in gel vs crosslink density: measurable by FRAP/release; literature good for dextran/agarose/PEG-DA. Confidence high (about 4/5).
2. Binding constants (kon, koff, capacity) of cargo to the hydrogel/tissue: measurable by ITC/SPR/equilibrium dialysis, but for tissue-like targets highly variable. Medium (3/5); for model tracer-gel pairs high.
3. Mapping fabrication parameter (crosslinker %, print infill) to D and binding: needs a calibration curve per material; easy to measure. Medium-high (3.5/5).
4. Degradation/swelling rates (S3): material-specific, measured by mass loss/swelling; changes D over time. Medium (3/5).
5. Tissue-side transport (porosity, clearance, convection, perfusion) for in vivo reach: poorly known, tissue-specific. Low (2/5); restrict to in-vitro gel-in-gel or tissue-phantom claims.
Unlike the cancer options, every input has a standard assay, so verifiability is far better than the existing prototype's 24 unverified parameters.

## 6. Validation route (cheapest credible)
- Assay A (1-2 weeks): cast agarose/alginate or PEG-DA depot with fluorescent tracer (fluorescein, FITC-dextran, FITC-BSA) in a receiver bath; sample, plate-reader quantification. Compare uniform, optimal-loading, and our designed 2-4 layer gradient to predicted M(t) curves; metric: deviation from zero-order (R^2 of linear fit over 20-80%, max error vs target). Pre-register acceptance (e.g., design beats uniform by >30% in target-error and baselines by a margin outside replicate CV).
- Assay B (2-3 weeks): reach test, depot cast adjacent to a drug-free gel slab (or tissue phantom/agarose with binding sites, e.g., heparin- or charge-functionalised), image fluorescent front by confocal/widefield time-lapse; fit penetration length and anisotropy; test predicted c(x) pattern vs uniform.
- Assay C: calibration of D and K_D for the tracer-gel pairs (FRAP, equilibrium dialysis) to remove free parameters before testing; model must predict, not fit, the designed gel.
- Optional: 3D-printed layered discs (extrusion bioprinter, GelMA/alginate or PCL/PVA infill) for the fabrication claim.
- Who: any pharmaceutics, biomaterials or chemical-engineering lab with a plate reader and hydrogel casting; no animals, no ethics, a few thousand EUR in consumables. Existing collaborators such as the Panetta/Pharmaceutical groups are competitors/partners rather than reviewers.

## 7. Impact and applications
- Beneficiaries: local-delivery products (post-resection chemotherapy wafers/gels, periodontal and ocular inserts, perineural/nerve-block depots, antibiotic bone cement, intra-articular), 3D-printed personalised dosage forms where gradient structures are already printable.
- Downstream: design software for release-profile and reach co-design; graded-matrix printing recipes.
- Friction: regulatory path for any product is long (drug-device combination); a method paper/open tool has none. Commercial space is occupied (UC patent licensing for Shape from Release; many 3DP pharma companies). Freedom-to-operate for gradient design needs a patent check (we read no claims).

## 8. Risks / kill criteria
- Released-curve-only designs add nothing beyond Shape-from-Release / optimal loading / PILL-CoDe: if our optimised c-field does not beat optimal-loading plus uniform gel on zero-order error by a clear margin, drop that angle (the 2026 paper already suggests graded D does not help).
- Reach target is only meaningful if penetration beyond the depot is measurable in a simple assay; if designed anisotropy is not reproducible in gel-in-gel (e.g., within 20% of prediction after calibration), drop.
- Mesh/binding mismatch: as in the cancer prototype, finding that pore size/gradient has no effect when gel mesh dominates would kill the pore-cap element (already seen once).
- Fabrication cannot realise the designed gradient at needed resolution (layer step coarser than design features) so optimal field collapses to near-uniform.
- Reviewer risk: claims of "novel inverse design of release" will be rejected; contribution must be framed as reach/binding co-design plus experimental validation.
- Check that spectral targeting offers a benefit over simply tuning geometry; if no, S2 is unused.

## 9. Scores (1-5)
- Novelty: 2. Release-curve inverse design with printing and optimal loading is well covered; only the reach/binding/hard-cap formulation is open.
- Fit-with-prototype: 3. S1 transport/binding/decay and S3 map directly; need transient release and manufacturability; S2 weakly used.
- Verifiability: 4. Standard tracers, FRAP, dialysis; in-vitro parameters are measurable.
- Validation-ease: 5. Cheap release and diffusion-front assays, no ethics, weeks.
- Impact: 3. Real field with real products, but crowded and incremental versus existing tools.
- Time-to-first-result: 4. In-silico comparison against baselines in about 2 weeks; assays in 1 month.

## 10. Recommendation
**Pursue-with-changes** (confidence moderate, about 55%). Drop any claim about generic inverse design of release curves; reposition as binding-aware reach plus release co-design under fabrication constraints, benchmark against optimal-loading and Shape-from-Release-style baselines, and run Assays A-C early. Best option for fast, cheap, falsifiable validation, but weakest on novelty; if the first benchmark shows no gain over optimal loading, drop.
