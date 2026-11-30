# OPT 7: passive squeeze-sorting / squeeze-sensing hydrogel read through eigenmodes

**Research simulation, not a medical device, parameters unverified.** All literature below was seen only as search-result snippets (about 10 searches, 2026-11-30, US-only engine, no full texts, no patent claims read). "We could not find prior work" describes this search only.

## 1. Field snapshot
- Deformability cytometry is mature. RT-DC reports a pleural-effusion study (119 patients, >3000 single-cell measurements) with 91% sensitivity / 86% specificity for malignant vs immune activation, and cancer cells on average 3.5x more compliant than donor cells (snippet; different study than the 82.9% random-forest healthy-vs-MDS figure): https://www.nature.com/articles/s41598-022-04939-z, https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11616701/ (title: real-time viscoelastic deformability cytometry).
- Constriction channels read deformability as entry/transit time; confounded by size and wall friction (PNAS 2013, https://pubmed.ncbi.nlm.nih.gov/23610435/). Multi-constriction channels discriminate better than single ones; spiked-blood and one patient sample sorting shown (https://pubmed.ncbi.nlm.nih.gov/26999591/). Electronic or optical readout is the norm.
- Micropore/microfilter CTC capture works by size plus limited deformability: larger, stiffer tumour cells are retained and smaller deformable blood cells pass; holes small enough for high capture retain non-tumour cells; clogging is the recurring limit (https://arxiv.org/pdf/1601.01927, https://www.nature.com/articles/s41598-017-00232-6.pdf).
- Squeezing in matrices: nuclear size/stiffness is rate limiting; plastic matrices let cells open channels, defeating pore cap (https://link.springer.com/10.1038/s41467-018-06641-z). Whether soft cells migrate faster is cell-line and matrix dependent (https://pmc.ncbi.nlm.nih.gov/articles/PMC6175826).
- Forces: 3D traction microscopy of constricted migration (https://www.pnas.org/doi/10.1073/pnas.2509535122), pull/push force balance on the nucleus (https://www.science.org/doi/10.1126/sciadv.adm9195). Snippets gave no single nN figure; AFM probes use 2-5 nN.
- Force-responsive gels: cell-traction-triggered crosslinking ("cryptic") hydrogel abstract (https://aiche.org/conferences/aiche-annual-meeting/2018/proceeding/paper/33b-force-responsive-cryptic-hydrogels-sense-and-respond-cell-traction), DNA-hairpin tension probes in gels, light-driven actuated gel with TFM (https://pubmed.ncbi.nlm.nih.gov/41486733/). Passive mechanical logic in metamaterials exists, mostly single gates (https://patents.google.com/patent/US20230325614A1, https://pmc.ncbi.nlm.nih.gov/articles/PMC6382908/).
- Acoustic single-cell mechanics uses a fluid-filled resonator, not a gel (Kang et al., https://doylegroup.mit.edu/wp-content/uploads/sites/68/2022/11/Non-invasive-monitoring-of-single-cell-mechanics-by-acoustic-scattering.pdf).

## 2. Prior art closest to our toolkit
- S1 (diffusion/pore cap design): partial. Pore-size gating of cells is routine (filters, 6 um baseline pores); our adjoint pore-field design for it: we could not find prior work, but nothing here needs it.
- S1b (trade-off map): partial. A swept window of blocking vs viability vs clogging is a sweep, weak by itself; clogging is the known failure and our model does not contain it.
- S2 (eigenvalue/localization design): none found for cell sorting or cell-force sensing in gels. Phononic defect-mode design is known (see 08_NOVELTY). No source found linking Laplacian eigenmodes of a gel to a cell-squeeze signal. The absence is plausibly because no readout exists (Section 4).
- S3 (erosion): not relevant; the idea needs a reversible or one-shot trigger, not degradation.
- Patents (Google Patents, claims unread): US8771933 continuous-flow deformability separation (microfluidic, https://patents.google.com/patent/US8771933); US9758598 photopolymerised hydrogel with stiffness zones for discriminating healthy/cancer cells by migration toward stiffer zones (https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/9758598); US20130316390A1 diagnosis by tumour-cell mechanics. We could not find a patent for a passive, electronics-free hydrogel that senses squeeze force by eigenmodes; thin search, not a patentability opinion.

## 3. Genuine gap
We could not find prior work that analyses the forced response (time-domain squeeze load vs Laplacian eigenmodes, with damping) of a stiffness-designed hydrogel to decide whether a single-cell squeeze is spectrally separable; the defensible contribution is at most a quantitative feasibility/negative result. Why it matters: it would show whether "eigenmode readout" adds anything over a plain threshold gate. This is a feasibility note, not a device claim.

## 4. Required modifications to the prototype
See the dedicated section 11. Core physics problem: the prototype has no transducer. A gel that deforms 10-300 nm under a cell has no passive way to report it without a fluorescent/chemical mechanophore (a different technology) or optics/electronics (excluded by premise). Eigenmodes do not by themselves "read" anything; something must convert displacement to a signal. Effort: 8-15 days for forced-response study; the sorting claim cannot be built in the current model.

## 5. Parameter verifiability (5 most critical)
1. Cell/nuclear stiffness ratio cancer:healthy (ratio 1.3-3.5, snippets only): low-medium confidence; strongly cell-type and method dependent, direction not universal.
2. Single-cell stiffness spread (ln-sigma 0.3-0.7 assumed; a DC snippet reports substantial single-parameter overlap, no number): low.
3. Squeeze force and duration (assumed 1-50 nN, 10 ms flow-driven to 10-1000 s migration-driven): low; see estimates.
4. Gel loss/viscosity (0.01-2 Pa s; already flagged unverified in 07_RELEASE): low; it decides over/underdamping.
5. Pore/nucleus geometry and friction (confounds transit; size and friction not stiffness may dominate): low.

## 6. Validation route
Cheapest credible test, no gel physics needed: soft vs stiff bead or cell-line pairs (e.g. matched-size cell lines, or hydrogel microbeads of known modulus) through a hydrogel/PDMS or track-etched pore membrane of 3-10 um at fixed pressure; read passage fraction and entry time by microscopy (a lab instrument is fine for validation). If the passive gate does not separate the pair with AUC > 0.8, stop. Optional second test: AFM or optical-tweezer force on a gel wall during a squeeze to see whether 10-300 nm displacements and ms-s timescales are real. Who: any mechanobiology/microfluidics group with RT-DC or constriction chips; ~3-6 weeks.

## 7. Impact & applications
Potential: low-cost, power-free pre-enrichment of CTC-like cells at point of care. Friction: clogging, throughput, sample prep, cell-type heterogeneity, regulatory path for any diagnostic (IVD) is long. Electronics-free sorting already exists as filters and DLD; the spectral element adds no obvious benefit. Impact limited unless a chemical self-reporting step is added, which is outside this toolkit.

## 8. Risks (kill criteria)
- No transducer: eigenmodes cannot be read without optics/electronics. Kill unless a passive chemical/optical-free readout is specified.
- Direction conflict. Same-size softer cells pass pores more easily, so a pore gate passes cancer and blocks stiffer healthy cells, the opposite of "capture the tumour cell". Filtration literature shows tumour cells are often larger and trapped, so size can invert the sign. A gate sorts on size x deformability x friction; the idea's "squeeze force" signature is the same variable as the gate threshold, so the spectrum is redundant. The interesting variant, the squeezed cell stiffens the gel locally to trap itself, would trap soft cells that passed easily, i.e. positive feedback on the wrong population unless inverted.
- Overlap: plausible single-cell accuracy is moderate (below).
- Time-scale mismatch: migration squeezes last seconds to minutes (bandwidth <1 Hz); mode frequencies are 0.7-70 kHz and overdamped for eta >= 0.2 Pa s at 1-10 kPa (below). No resonance is excited.
- Plasticity/degradation: cells open channels in plastic gels, a leak for any pore gate.

## 9. Scores (1-5)
- Novelty: 2. Components known; the spectral readout combination was not found but is probably unfound because it does not work.
- Fit-with-prototype: 2. Needs forced response, viscoelasticity, a cell load model and a transducer; existing eigen/IPR tools only give mode shapes.
- Verifiability: 2. Force, damping and stiffness ratios all weak.
- Validation-ease: 3. Gate part is cheap (membrane/chip); spectral part has no assay.
- Impact: 2. Only if it beat existing filters/DLD/RT-DC, which no estimate supports.
- Time-to-first-result: 3. A feasibility calc is days; a lab pass/fail gate test is weeks.
Score vector (Nov, Fit, Ver, Val, Imp, TTR) = 2, 2, 2, 3, 2, 3.

## 10. Recommendation
**Drop** as framed (spectral/eigenmode readout); optional 3-day quantitative note to document why. Confidence: medium-high. Not worth the pursuit unless a passive transduction mechanism (mechanophore, force-triggered crosslinking per the cryptic-gel line) is added, which would be a different project.

## 11. What an extension of the prototype would need
| item | content | days |
|---|---|---|
| Forced-response solver | time-domain or frequency-domain solve of rho u_tt = div(G* grad u) + f(t), Kelvin-Voigt G* = G + i w eta, modal superposition with viscous damping zeta_n = w_n eta / (2G) | 3-4 |
| Cell-squeeze load model | moving localized load f(x,t): amplitude 1-50 nN, rise time and dwell (10 ms flow-driven to 10-1000 s migration-driven), tied to pore radius and cell/nucleus stiffness via F ~ E A eps | 2-3 |
| Cell population model | log-normal stiffness, size, friction distributions, cancer:healthy ratio; classifier AUC/ROC vs gate threshold | 2 |
| Vector elasticity (optional) | replace scalar anti-plane model with 2D plane-strain; scalar model cannot represent a normal wall push correctly | 4-6 |
| Noise model | thermal (kT) displacement, hydrodynamic and neighbouring-cell loads; SNR per mode | 1-2 |
| Transducer stub | mechanophore/chemical activation threshold as a function of local strain (required to define any "read") | 2-3 |
| Tests/docs | tests, honest-negative result file | 2 |
Total about 8-12 days for the scalar version, 12-18 with plane-strain.

## 12. Order-of-magnitude feasibility (python in scratchpad, est.py; solver not changed)
- Mode frequencies f11 = c_s sqrt2/(2L), c_s = sqrt(G/rho): G 1-100 kPa and L 1 mm give 0.7-7 kHz; L 100 um gives 7-71 kHz. Damping zeta = w eta/(2G): at G 10 kPa, L 1 mm, 2.2 kHz: 0.007 (eta 0.01), 0.14 (0.2), 1.4 (2 Pa s). At G 1 kPa or L 100 um with eta >= 0.2 almost everything is overdamped (zeta 0.4-44). Real gel loss is usually dominated by polymer viscoelasticity at kHz, so modes are likely broad or absent; unverified.
- Load: stress E eps with E 0.5-10 kPa over a 5 um radius contact (79 um^2) gives 40 nN to 800 nN at unit strain; realistic strain 0.05-0.3 and partial contact gives about 1-50 nN. Static wall displacement u = F/(pi G a): 6 nm (1 nN, 10 kPa) to 300 nm (50 nN, 10 kPa); 60 nm to 3 um at 1 kPa. Thermal rms displacement sqrt(kT/(G a)) is 0.1-0.9 nm, so SNR for a single event is fine physically; the readout is the problem, not noise.
- Timescales: flow-driven squeeze 1-100 ms is only comparable to mode periods of 0.1-1.5 ms in the stiff, centimetre-free regime and is overdamped for eta >= 0.2; migration-driven squeeze (seconds to minutes) is entirely quasi-static (bandwidth 0.01-1 Hz), two to four decades below mode frequencies. In that regime the response is the static compliance; eigenmodes add nothing beyond the Green's function. A spectral signature separable from a threshold readout: not plausible except in a narrow impulsive, underdamped corner (eta <= 0.01-0.05, G >= 10 kPa, ms-scale impacts).
- Classification (log-normal stiffness, balanced accuracy = Phi(d'/2), d' = ln r / sigma): ratio 1.5 with sigma 0.5: 66% (AUC 0.72); ratio 2: 76% (AUC 0.84); ratio 3.5: 90% (AUC 0.96); with sigma 0.3 and ratio 2: 88%. Plausible single-cell accuracy is therefore 65-90%, likely 70-80% for a realistic ratio of about 2 and spread 0.5, before size/friction confounds. Consistent in order of magnitude with snippet accuracies (82.9% healthy vs MDS using seven features; 91/86% sens/spec for pleural effusions), but those use multiple parameters and imaging.
- Passive gate sorting would amount to a threshold at the stiffness quantile: at 76% accuracy a pure gate leaks about a quarter of cells to the wrong side per pass, so enrichment, not diagnosis.

## 13. Kill test
Run a forced-response toy (1 mm gel, G 10 kPa, wall load 10 nN, durations 1 ms, 100 ms, 10 s) over eta 0.01-2 Pa s with ln-sigma 0.5 and ratio 2. Kill if either (a) spectral features give AUC no better than the static displacement/threshold for the same cell population (expected: yes, because the quasi-static response dominates), or (b) the dominant mode has zeta > 1 for eta >= 0.2 Pa s in the parameter ranges considered credible by a gel rheologist (measured loss tangent at kHz needed). Plus wet kill test from Section 6: no bead/cell pair separation with AUC > 0.8 through a 3-10 um pore at fixed pressure.
