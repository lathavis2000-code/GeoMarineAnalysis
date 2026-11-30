# SCOUT 3: brain-geometry eigenmodes and stimulation

Research-scouting note, not a medical claim. Date 2026-11-30. All literature is search snippets only (no full text opened). Estimates: numpy one-liner, order-of-magnitude, parameters from memory and marked [U].

## Result: DROPPED AT GATE (G2 fails clearly; G1 marginal; G3 partial)

## G1: are eigenmodes physically meaningful? Marginal, mode-dependent

- Cortical neural-field wave model (Robinson-type): (d_t + gamma)^2 phi - v^2 lap phi = gamma^2 Q. Modes oscillate at v*k and decay at gamma. Numbers [U, from memory of Robinson parameters]: gamma ~ 116 /s, v ~ 10 m/s, effective cortical radius ~ 0.1 m. Quality factor Q = v*k/(2*gamma): l=1: 0.6 (22 Hz), l=2: 1.1, l=3: 1.5, l=5: 2.4 (87 Hz). So the lowest geometric modes are critically/over-damped and higher ones only mildly underdamped. Modes are real in the sense of a basis for spatial patterns, not sharp resonances. The lessons from the gel/cell kills (overdamping) apply almost directly.
- Pang et al. (Nature 2023, https://pmc.ncbi.nlm.nih.gov/articles/PMC10266981 ; snippet) use the Laplace-Beltrami operator on the cortical mesh with constant coefficient, i.e. the geometry is the object, not a coefficient field c(x). Two bioRxiv commentaries (https://www.biorxiv.org/content/10.1101/2023.07.20.549785.full.pdf , https://www.biorxiv.org/content/10.1101/2023.10.06.561240.full.pdf) argue the eigenmode advantage may reflect generic mathematical properties of smooth-shape bases, and that individual-specific modes add little. So even the descriptive picture is contested.
- A neural-field analysis of alpha (Frontiers Comput Neurosci 2024, https://www.frontiersin.org/journals/computational-neuroscience/articles/10.3389/fncom.2024.1335130/pdf ; snippet) and an older study argue main EEG rhythms come from corticothalamic feedback loops, with cortical modal effects giving only weak substructure. Mode picture is partial.
- Brain mechanics (MR elastography): shear speed c = sqrt(G/rho), G ~ 1-3 kPa [U], rho ~ 1040 gives 1-1.7 m/s; lowest mode of a ~0.3 m path is ~3-6 Hz; MRE drives at 25-60 Hz and snippets report loss-dominated (viscoelastic) response and one eigenfrequency analysis near 38 Hz (http://cds.ismrm.org/protected/14MProceedings/PDFfiles/4270.pdf, snippet). Loss tangent order 0.3-0.5 [U] gives Q of a few at best, plus CSF/skull boundaries. Not a clean eigen-resonance regime.
- Stimulation regime: tDCS/tACS fields are quasi-static (div(sigma grad V)=0), no eigenproblem at all. TMS/TES/FUS act through nonlinear thresholded neurons; the linear eigenmode picture is valid only for small perturbations around a state.

## G2: does eigen-targeting beat direct optimisation of the end metric? No

- The knob a stimulation designer controls is the source (coil/electrode/array geometry and currents), not the coefficient field c(x,y). Given a linear forced response, the eigenmode projection of a source is a linear map; choosing a source to excite chosen modes is a linear least-squares problem solved directly (and already is, in coil and electrode optimisation: depth/focality/energy trade-offs, https://www.biorxiv.org/content/10.1101/300616.full.pdf ; multi-locus TMS https://www.biorxiv.org/content/10.1101/2021.09.20.461045.full.pdf ; snippets). No eigenvalue-targeted c-design is needed.
- Designing c itself (tissue stiffness, conductivity, coupling) is not possible in vivo. Only an implant or an acoustic lens/hologram changes local c, and those are designed for the field metric (focal pressure, skull-aberration correction) directly. This is the same failure as the acoustic prototype (docs/10): optimiser-free selection on the end metric matched or beat the eigenvalue/IPR machinery.
- Mode localisation of a Laplace-Beltrami mode in gyri/sulci: our search found nothing directly (only eigenfunction level sets used for folding indices, Shishegar et al. NeuroImage 2021, snippet), but localisation by a stiff-contrast island in a real brain would be dominated by white/grey contrast already, and our own kappa=100 result says random disorder localises as well.

## G3: inputs and validation: partial

Geometry (HCP/fsaverage meshes), TMS-EEG and fMRI data exist and are open, so a descriptive eigenmode test is cheap. But the target variable of a designed intervention (which mode does a stimulation excite, and does that matter for behaviour) has no cheap ground truth; wave speed v, gamma, coupling are fit parameters, and the 2D flat-grid solver does not represent folded 3D cortex or head conductor geometry.

## Prior art snapshot (searches this session, snippet only)

- Eigenmode-based coil/electrode design: the search "eigenmode-based design of brain stimulation electrode or TMS coil" returned no work using cortical eigenmodes as design targets; coil work optimises field depth/focality/energy. We could not find prior work, but the method would be redundant with direct optimisation.
- Eigenmodes with neural fields/TMS: eLife 2023 TMS-evoked responses via SVD modes and recurrent network dynamics (https://elifesciences.org/articles/83232/figures); TMS E-field to neural-state coupling preprint (https://www.biorxiv.org/content/10.1101/2025.08.11.669601.full.pdf); cortical eigenmodes as basis for source imaging (arXiv 2609.00809, odd future-looking number, unchecked). Active area, descriptive/decoding.

## What a pure simulation note could honestly claim

At most: "On a 2D grid, designed stiffness/coupling islands localise a low eigenmode at moderate contrast; at high contrast random fields match this." That repeats the existing 08_NOVELTY finding and has no brain-specific content. We could not support any statement about stimulation efficacy, mode selectivity in vivo, or clinical relevance. Ethics/clinical friction: any implant or stimulation design touches device regulation and human-subject limits; a simulation note cannot cross that, and speculative mode-selective stimulation claims would be unsafe to publish.

## Scores (1-5)

Novelty 2 (as framed; none found, but because redundant) | Gate-fit 1 | Verifiability 2 | Validation-ease 2 | Impact 2 | Time-to-first-result 3

## Recommendation: DROP (confidence ~80%)

Residual 1-2 day kill test, if anyone insists: on a 2D annulus/ellipse "cortex", compare mode-selective stimulation by (a) projecting onto eigenmodes with source-only least squares versus (b) any c-field redesign; expectation is (a) is sufficient, and Q of the low modes under gamma=116/s stays below ~2.
