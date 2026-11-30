# OPTION 1: Acoustic and vibration barriers

Status: desk review by a skeptical domain reviewer. All sources are search-result snippets unless stated; none was opened in full. No claim here is verified at full-text level.

## 1. Field snapshot
- Phononic/sonic crystals and elastic metamaterials are mature. Topology optimisation of band gaps dates from Sigmund and Jensen, Phil. Trans. R. Soc. A 361 (2003) (citation from snippet); survey: https://link.springer.com/article/10.1007/s00158-016-1520-4. Target-frequency band-gap design: https://www.mdpi.com/1996-1944/19/3/581 (snippet only).
- Fractal/Sierpinski sonic-crystal barriers claim wider attenuation bands because several periodicities are embedded (Castineira-Ibanez et al., Archives of Acoustics 2012, snippet): https://www.journals.pan.pl//Content/101619/PDF/06_paper.pdf. Sierpinski porous absorbers: https://iris.polito.it/retrieve/handle/11583/3009247/b7baae06-440c-4519-ab80-019ee7962a0f/Kuznetsova%20-%20Sierpi%C5%84ski%20carpet-inspired%20hierarchical%20patterning%20of%20porous%20materials%20for%20sound%20absorption.pdf
- Anderson localisation of elastic waves is experimentally established in rods and beams: https://www.nature.com/articles/s41598-019-39623-2 and https://arxiv.org/pdf/1203.4241. 3D elastic transition: https://arxiv.org/pdf/1803.10134. Localisation is frequency dependent (mobility edge), strongest at high frequency, weak near omega=0.
- Disorder versus optimised grading: correlated disorder in rainbow metamaterials reportedly beats an optimised graded design (https://lirias.kuleuven.be/server/api/core/bitstreams/98b9f32f-d3aa-43d7-959b-4ee60e5d4a83/content, snippet); random arrangements widen the gap on average but not for every realisation (https://arxiv.org/html/1703.08522, snippet).
- Underwater: bubble curtains are the baseline and are expensive and operation-sensitive; Helmholtz-type resonator arrays are narrowband (TU Delft thesis, https://repository.tudelft.nl/record/uuid:960b174b-3124-472a-a91b-6dea9d9664e2, snippet). Pile-driving measurement benchmark: https://repository.tudelft.nl/record/uuid:06b6b184-6e48-4c81-b3f7-e4eb2892dab3
- Closest to eigen-design with IPR as an objective: an IPR-fitness network-rewiring study (graph spectra, not structures): https://journals.aps.org/pre/abstract/10.1103/PhysRevE.96.022312 (snippet). Defect-spectrum topology optimisation preprint, not opened: https://arxiv.org/abs/2605.26435.
- Key players (from snippets only): Sigmund/Jensen group (DTU), TU Delft offshore acoustics, sonic-crystal groups in Valencia.

## 2. Prior art closest to our toolkit
| Capability | Verdict | Notes |
|---|---|---|
| S1 diffusion/binding/decay with pore cap | none found (not acoustic) | Not transferable. Nearest acoustic analogue is porous absorber design with a pore-size constraint (Biot/JCA models); not searched in depth. |
| S1b trade-off map (blocking vs transport) | partial | Acoustic analogue is transmission loss vs weight/flow resistance (ventilated barriers, noise vs airflow). Pareto studies exist generally; we did not search specifically. |
| S2 eigenvalue targeting + IPR localisation vs random baselines | partial | Eigenfrequency/band-gap topology optimisation is known (Sigmund and Jensen line). Anderson localisation by random disorder is known. We could not find work that optimises a localisation measure (IPR) under fixed-eigenvalue constraints and compares it against equal-volume random baselines by percentile. The search was shallow (a few queries). |
| S3 degradation-driven erosion | none found | Acoustic analogue (ageing of porous or viscoelastic absorbers) not searched; weak relevance. |

## 3. Genuine gap
We could not find prior work that tests, with an equal-material random-disorder ensemble as the null model, whether eigenvalue-constrained IPR optimisation of a scalar stiffness field localises modes better than random disorder as a function of contrast, and that connects the result to measured barrier transmission/insertion loss. This matters because inverse-design papers commonly omit the random-ensemble null; our kappa=100 result (25% of random smooth fields reach equal or higher IPR) suggests that claimed "designed" localisation can be indistinguishable from disorder.

Honest caution: the gap is a methodological benchmark, not a better barrier. Our own data: localisation optimisation helps only at kappa=10. The prior art (correlated disorder beating optimised grading) already points the same way, so "disorder can beat optimisation" is likely expected, not surprising, to specialists.

## 4. Required modifications to the prototype
- Physics (largest change): scalar anti-plane -div(c grad u) = lambda u is the SH-wave / membrane / 2D acoustic pressure problem (with c = 1/rho, mass term 1/K). Acoustic version: -div((1/rho) grad p) = (omega^2/K) p, which maps directly, so S2 transfers cheaply; elastic plates need flexural (biharmonic) or full elasticity. 3 days for acoustic Helmholtz mapping; 10-15 days for plates/full elasticity.
- Add a frequency-domain forced solver (Helmholtz with source and absorbing boundary/PML) to compute transmission loss/insertion loss, not just eigenvalues. 5-8 days.
- Add loss: complex modulus (Kelvin-Voigt or constant-eta), or viscothermal porous model. Needed to separate localisation from damping (section 8). 3-5 days.
- Replace the nm/um bio scales with m/mm scales; air (c ~343 m/s) or water (~1500 m/s); mapping to Hz is trivial. 1 day.
- Add finite-size transmission statistics: ensemble of random designs, localisation length from transfer-matrix or from exponential decay of |u|; compare against optimised. 4-6 days.
- Drop S1/S3 for this option or relabel S3 as erosion/ageing (optional).
- Total to a credible 2D simulated paper: about 15-25 days.

## 5. Parameter verifiability
| Parameter | Confidence |
|---|---|
| Air/water density and sound speed | very high (tabulated) |
| Stiffness/density of barrier materials (steel, rubber, foam, concrete) | high for elastic; medium for polymers |
| Loss factor / viscoelastic modulus vs frequency (frequency-dependent) | medium-low; must be measured on the actual sample (DMA) |
| Porous-material flow resistivity, tortuosity (JCA parameters) | medium; measurable but batch-variable |
| Contrast kappa realisable in a fabricated structure (3D printing, voids vs solid) | medium; print tolerances matter, and kappa=100 is hard to realise as a continuous field |
All acoustic inputs are far better sourced than the bio inputs, a genuine advantage over Options 2-6.

## 6. Validation route
- Cheapest credible: 2D plate or beam strip with printed/drilled disorder; laser Doppler vibrometer scan gives mode shapes and decay length; compare designed vs random-equal-volume samples. Example prior experiment type: notched beams (https://www.nature.com/articles/s41598-019-39623-2). Cost: a few weeks with university vibration lab access.
- Airborne: impedance tube (ISO 10534-2) for absorption/transmission of small panels; EN 1793-5/-6 for barriers (cited via snippet only), and reverberation chamber for panels. Needs a lab such as an acoustics group.
- Public data: for underwater, the offshore pile-driving measurements from TU Delft (https://repository.tudelft.nl/record/uuid:06b6b184-6e48-4c81-b3f7-e4eb2892dab3, snippet only; availability of raw data not confirmed). We did not find a public benchmark dataset for localisation-optimised barriers.
- Who: a vibration/acoustics lab (mechanical engineering) or the sonic-crystal groups listed; a student project can do the beam experiment.

## 7. Impact & applications
- Road/rail/industrial noise barriers, machinery mounts, building vibration isolation, offshore pile-driving noise mitigation (regulatory driver in EU/German waters), marine-mammal protection.
- Commercial friction: field barriers are certified to EN 1793 and judged on cost and mass; sonic crystals have struggled to beat mass-law/bubble curtain on cost. Underwater deployment is expensive and conservative. Localisation tends to be narrowband and frequency specific, a poor fit for broadband traffic or pile-driving noise.
- Realistic near-term output: a methodological paper and open benchmark, not a product.

## 8. Risks (kill criteria)
- Damping vs localisation (key risk). In real structures with viscoelastic loss, attenuation is exponential in distance regardless of localisation. If the loss length is shorter than the localisation length, disorder or optimisation adds nothing measurable. Kill criterion: in simulation with realistic loss factor (e.g. 0.01-0.1), transmission of designed samples is not statistically separable from a uniform damped slab or random disorder at equal mass.
- Scalar anti-plane model not representative of airborne sound at barrier scale or flexural waves; if results change qualitatively with full elasticity, drop.
- IPR of a single low eigenmode is a poor proxy for transmission loss across a band; low modes in a finite domain are boundary-confined resonances, not Anderson-localised states. Kill criterion: IPR does not correlate with broadband insertion loss across the random ensemble.
- Our finding (optimisation loses to random at kappa=100) may simply replicate known disorder results, giving no publishable novelty.
- Contrast above about 10 may be unmanufacturable as a smooth field; the only regime where optimisation wins is a narrow one.
- Literature search was shallow (about 7 queries, snippets only); prior art on localisation-targeted optimisation may exist.

## 9. Scores (1-5)
- Novelty: 2. Optimisation vs random-disorder is partly known; the equal-volume random-null benchmark is a modest contribution.
- Fit-with-prototype: 4. Eigen solver and IPR map directly to Helmholtz; need forced response and loss.
- Verifiability: 4. Inputs are measurable and tabulated, except loss factor.
- Validation-ease: 4. Beam/plate vibrometry and impedance tube are cheap and standard.
- Impact: 3. Real demand (noise, offshore regulation), but a localisation barrier must beat cheap mass/absorption.
- Time-to-first-result: 4. Acoustic reinterpretation of existing S2 within about 1 week; full-loss study 3-4 weeks.

## 10. Recommendation
Pursue-with-changes. Reframe as a benchmark of "optimised vs random disorder vs damping" with a forced-response solver and realistic loss; do not claim a better barrier. Confidence: medium (about 60%) that it yields a publishable methods note, low (about 25%) that it yields a practical barrier advantage. This is the best-sourced option on parameters, but the weakest on novelty.
