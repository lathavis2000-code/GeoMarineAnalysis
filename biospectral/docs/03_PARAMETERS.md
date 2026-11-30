# 03_PARAMETERS: Verified parameter table (Biochemist output)

RESEARCH SIMULATION only. Not a medical device. Nothing here shows that anything works on cancer. Wording rule: "I/we could not find prior work combining ..." never "novel/first".

## 0. How verification was done (read this first)

- Tools: web search (snippets) for all items; direct page fetch only worked for arxiv.org (abstracts of 1512.03320 and 1911.12407). pmc.ncbi.nlm.nih.gov did NOT resolve from this session (network allowlist), so no PMC page was opened in full. Every number below is therefore taken from a search-result snippet, not from a read of the full paper. The Release verifier should re-check against the primary papers once PMC is reachable.
- `verified` codes: **Y** = number and source both seen and consistent; **P** = partial (a source in the search results supports the value or range, but the exact locator, substrate, or the mapping of snippet to URL is not confirmed); **N** = no source found, the value is an explicitly labelled ASSUMPTION (order-of-magnitude or design choice).
- No entry is Y at full-text level, because no full text could be read. The only Y-grade items are the context-claim checks in section 3 that rest on fetched arXiv abstracts or a clearly attributed bibliographic record.
- "URL (candidate)" means the URL appeared in the search results for that query but the snippet-to-URL mapping could not be confirmed; treat it as a lead, not a citation.
- Quantities marked "computed" are my own arithmetic (Stokes-Einstein, unit conversion), not literature values.

## 1. Parameter table

Units are as in the plan (um, s inside stage 1/1b; SI for stage 2/3).

### 1.1 Cell and squeeze

| name | low / nominal / high | unit | source (title, URL) | conf | verified | notes |
|---|---|---|---|---|---|---|
| `d_nucleus_squeeze_um` | 2.5 / 3.0 / 7.0 | um | Wolf et al. 2013, "Physical limits of cell migration", J Cell Biol 201:1069, https://rupress.org/jcb/article-pdf/201/7/1069/698875/jcb_201210152.pdf ; myosin-II study with 3 vs 8 um pores, https://par.nsf.gov/servlets/purl/10125375 | L | P | Wolf: protease-independent migration declined linearly with pore size and arrested at ~10% of nuclear cross-section (tumor cells 7 um^2, which is about 3.0 um equivalent diameter, computed); HT1080 squeezed through ~2.5 um pores. Nuclear envelope rupture reported near 3 um confinement (search snippet, source URL not pinned). NOT a universal threshold: depends on cell line, lamin A/C, contractility, adhesion. Keep swept; upper end 7 is a design hedge, not a literature number. |
| `cell_diameter_um` | 10 / 15 / 20 | um | none found | L | N | ASSUMPTION (suspended-cell order of magnitude). Not used in physics beyond context. |
| `nucleus_diameter_um` | 10 / 12.5 / 15 | um | search snippet states typical nuclei 10-15 um (source URL not pinned; candidate https://www.nature.com/articles/nrc.2016.42) | M | P | Nucleus/cell diameter ratio 0.54-0.68 for MCF-7, PC-3, MDA-MB-231 (imaging study, absolute sizes not seen). |
| `squeeze_margin_um` | 0.5 / 1.0 / 2.0 | um | design choice | n/a | N | Rationale only: a margin below the swept squeeze threshold covers cell-line variability (2.5 um HT1080 vs ~3 um tumor-cell arrest) and nucleus deformability. Must be >= grid-level uncertainty of the homogenized pore size. |
| `pore_min_um` | 0.5 / 1.0 / 2.0 | um | none found | L | N | ASSUMPTION (lower limit of printable/porogen macropores). |
| `pore_cap_um` | derived | um | derived: d_nucleus_squeeze_um - squeeze_margin_um | n/a | N | Design cap, not a measurement. With nominal values: 3.0 - 1.0 = 2.0 um. |
| `pore_max_phys_um` | 10 / 30 / 100 | um | none found. Reported collagen-gel pore sizes vary by 1-2 orders with measurement method (white paper https://advancedbiomatrix.com/public/White paper_Collagen gel pore size_v1.pdf, snippet only) | L | N | ASSUMPTION. Used only as a numerical clip in stage 3. |

### 1.2 Enzyme (class: MMP-2/-9 soluble gelatinase; MT1-MMP tethered is NOT modelled)

| name | low / nominal / high | unit | source | conf | verified | notes |
|---|---|---|---|---|---|---|
| `D_mmp_free_um2_s` | 0.8 / 10 / 66 | um^2/s | Low end: a tissue-invasion model uses D = 8e-9 cm^2/s (0.8 um^2/s, computed conversion) attributed to Saffarian and co-workers, https://arxiv.org/pdf/2509.12413 (UNVERIFIED: not confirmed to support this value). MT1-MMP surface diffusion on collagen fibrils 0.6e-8 cm^2/s = 0.6 um^2/s, https://www.ncbi.nlm.nih.gov/pmc/articles/PMC3164694/ . High end computed: Stokes-Einstein, r = 3.7 nm, 298 K, 0.89 mPa s gives 66 um^2/s | L | P | CONFLICT: ~2 orders between the model value (0.8) and free-solution Stokes-Einstein (66). The 0.8 is an effective/surface value, not free diffusion in solution. Nominal 10 is a geometric-ish ASSUMPTION. I found no direct measurement of free MMP-2/-9 diffusion in a hydrogel. Reach length scale l = sqrt(D/k) spans a decade or more because of this. |
| `r_mmp_nm` | 3.0 / 3.7 / 5.0 | nm | none found for MMP-2/-9 hydrodynamic radius | L | N | ASSUMPTION for a ~65-72 kDa globular protein; MMP-9 dimerizes (larger). Do not present as measured. |
| `k_mmp_decay_s` | 1e-6 / 1e-4 / 1e-3 | 1/s | none found. Searches returned TIMP-1 IC50 and autolysis qualitatively only (https://core.ac.uk/download/12174633.pdf, snippet) | L | N | ASSUMPTION, 3 decades. Half-life range 12 min to ~8 days. This sets the reach length sqrt(D/k): at nominal D=10, k=1e-4 gives ~316 um; k=1e-3 gives 100 um. Dominant unknown for stage 1. |
| `K_bind_mmp` | 0 / 10 / 1000 | dimensionless (R = 1 + K) | none quantitative. Qualitative support only: affinity/heparin-binding systems retard proteins via reaction-diffusion (https://pmc.ncbi.nlm.nih.gov/articles/PMC3541683, candidate) | L | N | ASSUMPTION. The "orders of magnitude" claim in 00_CONTEXT.md is plausible but I did not find a measured retardation number. |
| `mmp_source_rate` | 1 (normalized) | a.u. | n/a | n/a | N | Only relative; solution scales linearly. Report reach via relative threshold `E_thr_rel`, never absolute concentration. |
| `E_thr_rel` | 0.05 / 0.10 / 0.20 | fraction of max E | design choice | n/a | N | Effective activity threshold is not measured. Reach is monotone in this choice. |
| `spread_target_um` | 10 / 50 / 100 | um | none found. No measured proteolytic-zone width around cells or spheroids found (searches returned only localization at the lamellipodial edge and fibril-surface mobility) | L | N | DESIGN TARGET. The plan's "~10 to 100s um" is unsupported as a literature range; label it a design target. |
| `spread_target_y_um` | 5 / 25 / 50 | um | design choice | n/a | N | Anisotropic target; must differ from x target by a factor of about 2. |

### 1.3 Nutrient and drug

| name | low / nominal / high | unit | source | conf | verified | notes |
|---|---|---|---|---|---|---|
| `D_o2_free_um2_s` (in gel) | 240 / 1700 / 2700 | um^2/s | Fibrin gel 1.7e-9 m^2/s measured; alginate table ~1.2-1.4e-9; hydrogel COMSOL model 2.7e-9; silated HPMC 2.4-3.4e-10 (decreases with polymer content). Candidates: https://pmc.ncbi.nlm.nih.gov/articles/PMC3638538 , https://pmc.ncbi.nlm.nih.gov/articles/PMC3071535/table/T1 , https://hal.archives-ouvertes.fr/inserm-01844285 | M | P | Values span ~10x with polymer concentration. Snippet-to-URL mapping not confirmed. |
| `D_glucose_free_um2_s` (in gel) | 300 / 600 / 680 | um^2/s | Alginate 1.5% review table: 6.0e-6 cm^2/s = 600 um^2/s (computed conversion); candidates as above. Stokes-Einstein check (r = 0.36 nm): 680 um^2/s (computed) | M | P | Free-water SE check agrees within ~12%. Low end 300 is an ASSUMPTION for denser gel. |
| `D_nutrient_free_um2_s` | = O2 or glucose entry | um^2/s | see above | M | P | Plan has one generic name; code should use the two specific ones. |
| `r_glucose_nm` | 0.30 / 0.36 / 0.45 | nm | none found as literature; 0.36 is consistent with the glucose D (computed) | L | N | Not independently sourced. |
| `q_nutrient_demand` (O2) | 6.7e-4 / 6.7e-3 / 6.7e-2 | mol m^-3 s^-1 | Per-cell tumor O2 consumption 6.7e-17 mol/cell/s (about 240 fmol/cell/h, computed), citing Wagner et al. 2011, [MIS-CITED, removed: arXiv 2606.04004 is a radiotherapy paper, not an O2-consumption source; value is an UNVERIFIED assumption] | L | P | Times `cell_density_per_mm3`: 1e7 / 1e8 / 1e9 cells/mL (ASSUMPTION; 1 mL = 1e-6 m^3). Single secondary source; per-cell rate is on the high side of what I recall for cultured cells but I could not verify that. Dominant for nutrient viability. |
| `cell_density_per_mm3` | 1e4 / 1e5 / 1e6 | cells/mm^3 | none found | L | N | ASSUMPTION (equals 1e7-1e9 cells/mL). |
| `K_m_nutrient` (O2) | 0.5e-3 / 1.3e-3 / 5e-3 | mol/m^3 | Km(O2) = 1 mmHg in a steady-state tumour model table, https://www.ncbi.nlm.nih.gov/pmc/articles/PMC4448765/ | M | P | mmHg to mol/m^3 uses O2 solubility ~1.3e-3 mol m^-3 mmHg^-1 (my recollection of the standard value, NOT web-verified). Low/high bracket other published Km values that I did not retrieve. |
| `nutrient_boundary_conc` (O2) | 0.04 / 0.13 / 0.20 | mol/m^3 | Tissue pO2 range 3-100 mmHg reported in a cell-culture paper (snippet, source not pinned). Conversion with the solubility above (unverified) | L | N | ~30 mmHg / ~100 mmHg / air-saturated medium (~0.2). ASSUMPTION for the high end. |
| `nutrient_crit_frac` | 0.01 / 0.05 / 0.10 | fraction of boundary | Hypoxia classes: <1 mmHg extreme, <10 mmHg moderate, <20 mmHg mild (snippet; https://Www.wikipedia.org/wiki/Tumor_hypoxia, weak source) | L | P | Fraction of a ~100 mmHg boundary. Wikipedia-grade source; replace with a primary review. |
| `D_drug_free_um2_s` (small molecule) | 400 / 600 / 700 | um^2/s | none for a specific drug. Doxorubicin free-water D not found | L | N | ASSUMPTION by SE for r ~0.5-0.8 nm. Antibody case: 45-55 um^2/s (computed, r 4.7-5.5 nm). |
| `r_drug_nm` | small 0.5 / 0.7 / 1.0 ; antibody 4.7 / 5.0 / 5.5 | nm | IgG Stokes radius 4.7 nm in a protein table (snippet; candidate https://pmc.ncbi.nlm.nih.gov/articles/PMC3010216/table/Tab1); small-molecule radius not sourced | M (IgG) / L | P | Report small molecule and antibody separately. |
| `K_bind_drug` | 0 / 1 / 100 | dimensionless | none | L | N | ASSUMPTION. |
| `drug_time_budget_s` | 3600 / 86400 / 604800 | s | design choice | n/a | N | 1 h / 1 d / 7 d. |

### 1.4 Hydrogel and transport

| name | low / nominal / high | unit | source | conf | verified | notes |
|---|---|---|---|---|---|---|
| `eps_min` / `eps_max` | 0.5 / 0.7 / 0.9 ; 0.8 / 0.9 / 0.97 | - | none found | L | N | ASSUMPTION for macroporous scaffold. |
| `bruggeman_exp` | 1.5 / 1.5 / 2.0 | - | COMSOL "Diffusion in Porous Media", https://doc.comsol.com/6.3/doc/com.comsol.help.fce/fce_ug_chemsptrans.08.157.html ; [arXiv 2606.18028 removed: ion-exchange membrane paper, not a Bruggeman source] | M | P | CONFLICT in definition: D_eff/D = eps^1.5 (Bruggeman) versus eps/tau^2 with tau = eps^-1/2 which gives eps^2. Sweep 1.5 to 2. |
| `mesh_size_nm` | 3.4 (G=100 kPa) / 7.4 (G=10 kPa) / 16 (G=1 kPa) | nm | computed from xi = (kT/G)^(1/3), kT = 4.11e-21 J (298 K) | L | N | The formula G ~ kT/xi^3 is textbook rubber elasticity from memory; the search did NOT confirm it, and a 2021 paper notes "mesh size" is ambiguously defined. Prefactor uncertain by a factor of order 1. |
| `hindrance_model` | Renkin: (1-l)^2 (1 - 2.104 l + 2.09 l^3 - 0.95 l^5), l = r_solute/r_pore | - | Renkin 1954 (not retrieved) | M | N | Coefficients are the commonly cited ones; no source seen. Note: for micron pores, l ~ 1e-3 for MMP, hindrance is ~1. See flag F6. |
| `phi_polymer` | 0.02 / 0.05 / 0.20 | volume fraction | none | L | N | ASSUMPTION. |

### 1.5 Mechanics

| name | low / nominal / high | unit | source | conf | verified | notes |
|---|---|---|---|---|---|---|
| `G_min_kPa` / `G_max_kPa` | 1 / 3 / 10 ; 10 / 30 / 100 | kPa | Bioprinted alginate gradient 39.8 to 60.6 kPa, https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12734296/ ; blended bioinks 57-258 kPa and photo-gradients 1-240 kPa (snippets, URLs not pinned, candidate https://pmc.ncbi.nlm.nih.gov/articles/PMC8207502) ; PEG 1-50 kPa | M | P | 1-100 kPa is supported as a reachable window across methods, but not within one printed gel. |
| `rho_kg_m3` | 1000 / 1020 / 1100 | kg/m^3 | none (water-like hydrogel) | M | N | Standard assumption, not web-checked. |
| `nu_poisson` | 0.5 (not used) | - | none | L | N | Scalar anti-plane model does not use it. |
| `tan_delta` | 0.01 / 0.1 / 0.5 | - | Qualitative: agarose lowest and collagen highest loss tangent among Matrigel/collagen/agarose; storage > loss modulus in all (snippet, source not pinned). No numbers | L | N | ASSUMPTION. |
| `eta_hydrogel_Pa_s` | 0.02 / 0.2 / 2 | Pa s | none. Derived from eta = G tan_delta / omega (e.g. G = 10 kPa, tan_delta 0.1, f = 2 kHz gives 0.08 Pa s, computed) | L | N | Frequency dependent; treat as a swept parameter. Overdamping conclusion depends on it. |
| `k_perm_m2` | 1e-18 / 1e-15 / 1e-12 | m^2 | Polyacrylamide ~9.7e-18 m^2 (RSC supp. data, bulk modulus 7 kPa sample), https://pubs.rsc.org/en/content/articlehtml/2022/sm/d2sm01215d ; collagen 1.0e-12, fibrin 5.7e-13 m^2, https://pmc.ncbi.nlm.nih.gov/articles/PMC4623072/table/Tab1 | M | P | Permeability scales roughly as polymer mass fraction^-2 in PAAm (snippet). Nominal 1e-15 is a geometric midpoint ASSUMPTION. |
| `mu_fluid_Pa_s` | 0.7e-3 / 0.89e-3 / 1.0e-3 | Pa s | standard water value; not web-checked | M | P | 310 K ~0.69e-3, 298 K ~0.89e-3. |
| `c_contrast_max` | 1.5 / 5 / 100 | ratio G_max/G_min | single printed alginate gel ~1.5x (PMC12734296); photopatterned or concentration gradients 10x to 240x (not single printed gel) | M | P | Finding: realistic single-gel contrast is a few-fold; 100 is only reachable by photopatterning or multi-material. Sweep {1.5, 3, 10, 100}. |

### 1.6 Degradation

| name | low / nominal / high | unit | source | conf | verified | notes |
|---|---|---|---|---|---|---|
| `k_cat_mmp` | 1e-3 / 3.8e-2 / 7.25e-2 | 1/s | kcat 7.25e-2 (MMP-2), 3.83e-2 (MMP-9), https://pmc.ncbi.nlm.nih.gov/articles/PMC6735613/table/i1552-5783-60-1-282-t02 | L | P | SUBSTRATE NOT IDENTIFIED in the snippet; do not label it gelatin or collagen. Triple-helical peptides: kcat/Km 1.4e4 to 8e4 M^-1 s^-1 (https://pmc.ncbi.nlm.nih.gov/articles/PMC6204916/table/T2). Low end 1e-3 is an ASSUMPTION for slowly cleaved native matrix. |
| `K_M_mmp` | 3.3 / 3.9 / 4.4 | uM | same table as above (3.31 MMP-2, 4.43 MMP-9) | L | P | Same substrate caveat. Native collagen I: MMP-9 could not cleave soluble or fibrillar collagen I in one abstract (https://sigmaaldrich.com/KZ/en/tech-docs/paper/484358); MMP-2 can (no numbers). Specify which MMP and substrate in stage 3. |
| `alpha_G` | 1 / 1.5 / 2 | - | none | L | N | ASSUMPTION (G ~ crosslink density to a power 1-2). |
| `beta_pore` | 0.33 / 0.33 / 0.5 | - | none; consistent with xi ~ G^-1/3 ~ X^(-alpha/3) (derived) | L | N | Derived, not sourced. |
| `X_floor` | 0.01 / 0.02 / 0.05 | - | numerical choice | n/a | N | |
| `enzyme_sink_per_cleavage` | 0 | - | design choice | n/a | N | Default 0 (flagged). |

## 2. Sanity checks performed

- Stokes-Einstein (computed, 298 K, 0.89 mPa s): glucose r = 0.36 nm gives 6.8e-10 m^2/s (matches alginate-table value 6.0e-10 within 12%); IgG r = 5.5 nm gives 4.5e-11 m^2/s; MMP r = 3.7 nm gives 6.6e-11 m^2/s (66 um^2/s). The literature-style MMP value 0.8 um^2/s is ~80x below that, so it must be an effective/hindered or surface value.
- Mesh size: (kT/G)^(1/3): 1 kPa -> 16 nm, 10 kPa -> 7.4 nm, 100 kPa -> 3.4 nm. All are far below the micron pores of the plan and comparable to an antibody (r ~5 nm); a G = 100 kPa gel nanoscale mesh already excludes antibodies regardless of macropores.
- Scale check anchor (computed): c_s = sqrt(G/rho) = 3.2 m/s at G = 10 kPa, f_11 = c_s/(sqrt2 L) = 2.2 kHz at L = 1 mm. With eta = 0.2 Pa s, zeta = omega eta/(2G) = 0.14 (underdamped); with eta = 2 it is 1.4 (overdamped). The conclusion therefore depends on an unverified viscosity.
- Reach length: l = sqrt(D/k) for D = 10 um^2/s and k = 1e-4 /s is 316 um; k = 1e-3 /s gives 100 um. So a target of 10-100 um needs k of 1e-3 to 1e-1 /s at D=10, or lower D. The sweep box in the plan should include this.

## 3. Context and plan claims: verification

| claim | status | finding |
|---|---|---|
| Oncotripsy, arXiv 1512.03320 (Heyden and Ortiz) exists, selectively targets cancer cells by harmonic excitation | Y | Abstract fetched: "selectively targeting cancer cells by means of ultrasound harmonic excitation"; "fully nonlinear analysis confirms that cancerous cells can be selectively taken to lysis". https://arxiv.org/abs/1512.03320 |
| Follow-up arXiv 1911.12407 | Y (title) | Fetched title: "A Dynamical Model of Oncotripsy by Mechanical Cell Fatigue: Selective Cancer Cell Ablation by Low-Intensity Pulsed Ultrasound (LIPUS)". It is a modelling paper. Abstract has no frequency values. https://arxiv.org/abs/1911.12407 . The separate Heyden-Ortiz viscoelasticity paper is a different item and I did not pin it. |
| "ultrasound ~80 kHz to 0.67 MHz" | P | 80 kHz (and 70 us pulses) comes from the THEORY preprint per a search snippet of the ar5iv text; 0.5-0.67 MHz comes from the experiment by Mittelstein et al., "Selective ablation of cancer cells with low intensity pulsed ultrasound", Appl. Phys. Lett. 116, 013701 (2020), DOI 10.1063/1.5128627, https://authors.library.caltech.edu/records/tnhgj-me123 (cells in suspension, ISPTA < 5 W/cm^2). The band is a union of two different studies, not one. |
| "resonance targeting is in-vitro/theory" | Y | Supported (cells in suspension). Press/thesis text says it "wasn't as effective" in solid gels (snippet), which directly matters for a gel scaffold. |
| "selectivity weaker than predicted" | UNSUPPORTED | I found no source stating this. Experiments report selectivity in suspension; the mechanism was found to need standing waves and cavitation (necessary but not sufficient). Remove or cite a source. |
| "64% vs 36% stiffness-invasion" | Y (secondary) | Micalet, Moeendarbary, Cheema, ACS Biomater Sci Eng 2021 (PubMed 34081437, https://www.pubmed.gov/34081437/ ; review text https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10336749/): 64% of studies report more invasion with higher stiffness, 36% the opposite; literature 2004 to June 2020; in vitro 3D models of epithelial cancers. Authors attribute spread partly to matrix properties (stiffness vs porosity) not being decoupled. |
| Small pores favour protease-dependent, large pores protease-independent migration | P | Supported qualitatively by Wolf et al. 2013 (MMP-independent migration falls with pore size and stops at ~10% of nuclear cross-section; residual migration under confinement depended on MMP-driven pore widening). Mind: that is collagen gel and specific cell lines. |
| Nuclear squeeze threshold ~3-5 um | P | Evidence points to roughly 2.5-3 um for arrest or rupture in the cited systems; "3-5 um" is not a verified single number. Keep swept (2-7). |
| Binding in hydrogels slows molecules by orders of magnitude | UNSUPPORTED (quantitatively) | Mechanism supported qualitatively; no measured multiple found. |
| Cell-scale rhythms 0.1-100 Hz | NOT CHECKED | I did not search this. Treat as a framing assumption, not a fact. |
| "~10 to 100s um" MMP pericellular range (plan section 5) | UNSUPPORTED | No measured proteolytic zone width found. It is a design target only. |

## 4. Flags: wrong or unsupported items in the plan

- F1. Renkin hindrance with micron pores is ~1 for every solute here (l ~ 1e-3 for MMP, ~1e-3 to 1e-2 for antibody). The pore size p then barely changes D_eff, so stage 1 cannot show a pore-size effect on transport through Renkin; transport is controlled by eps, tortuosity, binding, and the nanometer hydrogel mesh (3-16 nm from G = 1-100 kPa) which the plan's single p variable does not capture. Add a separate mesh-hindrance term or state this limitation.
- F2. The plan treats stiffness G and pore size/mesh as independent design fields in stage 1 versus stage 2. In a real hydrogel they are coupled (mesh ~ (kT/G)^(1/3); PAAm permeability ~ mass fraction^-2). This coupling is unmodelled.
- F3. `D_mmp_free_um2_s`: literature-style value 0.8 um^2/s versus Stokes-Einstein 66 um^2/s. Sweep the whole range; do not use one number in headlines.
- F4. `bruggeman_exp` 1.5 versus 2 depending on tortuosity definition; sweep.
- F5. `c_contrast_max` = 100 is not reachable in one printed gel (reported ~1.5x single-material alginate gradient). Treat contrast 100 as an upper-bound thought experiment only.
- F6. k_cat / K_M source lacks a named substrate; the plan's "for collagen I / gelatin / PEG peptide" cannot be filled from what I found.
- F7. In 00_CONTEXT.md: the oncotripsy frequency band mixes theory (80 kHz) and experiment (0.5-0.67 MHz); "selectivity weaker than predicted" is unsupported; "64/36" is correct but secondary and confounded by porosity.
- F8. Mesh-size relation `(kT/G)^(1/3)` was not confirmed by search; treat as order-of-magnitude.

## 5. Parameters that dominate expected outcomes

1. `k_mmp_decay_s` and `D_mmp_free_um2_s` (set reach length, both unverified, span 2+ decades).
2. `K_bind_mmp` (unverified; multiplies arrival time).
3. `q_nutrient_demand` and `cell_density_per_mm3` (set nutrient penetration depth sqrt(2 D C / q); e.g. D=1.7e-9 m^2/s, C=0.13 mol/m^3, q=6.7e-3 mol/m^3/s gives ~260 um (computed, zero-order uptake); this is well below the 1000 um default domain, so interior viability is likely to fail at the nominal cell density, i.e. a diffusion-limited scaffold).
4. `d_nucleus_squeeze_um` (sets pore cap).
5. `eta_hydrogel_Pa_s` / `tan_delta` (decide the overdamping verdict in stage 2).

## 6. Recommended sweep and nominal case

- Nominal (all flagged): d_squeeze 3.0, margin 1.0 (cap 2.0), D_mmp 10, k_mmp_decay 1e-4, K_bind_mmp 10, eps 0.9, bruggeman 1.5, D_o2 1700, q 6.7e-3, cell_density 1e5 per mm^3, G 10 kPa, rho 1020, tan_delta 0.1, k_cat 3.8e-2, K_M 3.9 uM.
- Sweep ranges: as low/high columns above, log-uniform for D, k, K_bind, q, k_perm, G.

## 7. What the simulation can NOT support (biological conclusions)

- It cannot show that any scaffold, stiffness field, or resonance limits cancer spread, invasion, metastasis, or survival. It models passive transport and linear elasticity only.
- It cannot decide whether cells migrate through a given pore size: migration depends on adhesion, contractility, nuclear mechanics, lamin A/C, cell line, and active matrix remodeling (all out of scope). A pore cap below the nuclear threshold only blocks the squeeze route in the model; cells can still use protease-dependent migration and widen pores.
- It cannot resolve the conflicting stiffness-invasion evidence (64% vs 36%). Stiffness and porosity are confounded in that literature.
- It cannot support any claim of selective resonant killing: oncotripsy evidence is theory plus cells in suspension, reduced in solid gels, and a scalar hydrogel mode frequency says nothing about cell response.
- It cannot give absolute MMP concentrations, absolute reach distances, or absolute viability times for real tissue; most kinetic inputs are assumptions. Only relative trends and feasibility windows (including an empty window) are meaningful.
- It cannot represent immune cells, vasculature, flow, poroelastic two-phase effects, cell secretion gradients, TIMP dynamics, or in-vivo conditions.
- Homogenized micron-pore model on a ~10 um grid and scalar anti-plane mechanics are modelling choices that limit quantitative accuracy.

## 8. "Could not verify" list

`cell_diameter_um`, `pore_min_um`, `pore_max_phys_um`, `r_mmp_nm`, `k_mmp_decay_s`, `K_bind_mmp`, `mmp_source_rate`, `E_thr_rel`, `spread_target_um`, `spread_target_y_um`, `r_glucose_nm`, `cell_density_per_mm3`, `nutrient_boundary_conc`, `D_drug_free_um2_s`, `K_bind_drug`, `drug_time_budget_s`, `eps_min/max`, `mesh_size_nm` relation, `hindrance_model` constants, `phi_polymer`, `rho_kg_m3`, `nu_poisson`, `tan_delta`, `eta_hydrogel_Pa_s`, `alpha_G`, `beta_pore`, `X_floor`, `enzyme_sink_per_cleavage`, `squeeze_margin_um`, `pore_cap_um` (derived).

## 9. Machine-readable block

`verified` is one of "Y", "P" (partial), "N" (assumption). Builder: map "P" and "N" to `verified=False` in code, and print the count of those used. `source` is a URL, a short tag, or "ASSUMPTION".

```json
{
  "d_nucleus_squeeze_um": {"low": 2.5, "nominal": 3.0, "high": 7.0, "unit": "um", "verified": "P", "source": "https://rupress.org/jcb/article-pdf/201/7/1069/698875/jcb_201210152.pdf"},
  "cell_diameter_um": {"low": 10, "nominal": 15, "high": 20, "unit": "um", "verified": "N", "source": "ASSUMPTION"},
  "nucleus_diameter_um": {"low": 10, "nominal": 12.5, "high": 15, "unit": "um", "verified": "P", "source": "https://www.nature.com/articles/nrc.2016.42 (candidate)"},
  "squeeze_margin_um": {"low": 0.5, "nominal": 1.0, "high": 2.0, "unit": "um", "verified": "N", "source": "ASSUMPTION (design choice)"},
  "pore_min_um": {"low": 0.5, "nominal": 1.0, "high": 2.0, "unit": "um", "verified": "N", "source": "ASSUMPTION"},
  "pore_max_phys_um": {"low": 10, "nominal": 30, "high": 100, "unit": "um", "verified": "N", "source": "ASSUMPTION"},
  "D_mmp_free_um2_s": {"low": 0.8, "nominal": 10, "high": 66, "unit": "um^2/s", "verified": "P", "source": "https://arxiv.org/pdf/2509.12413 (low end, UNVERIFIED); high end computed Stokes-Einstein"},
  "r_mmp_nm": {"low": 3.0, "nominal": 3.7, "high": 5.0, "unit": "nm", "verified": "N", "source": "ASSUMPTION"},
  "k_mmp_decay_s": {"low": 1e-6, "nominal": 1e-4, "high": 1e-3, "unit": "1/s", "verified": "N", "source": "ASSUMPTION"},
  "K_bind_mmp": {"low": 0, "nominal": 10, "high": 1000, "unit": "dimensionless", "verified": "N", "source": "ASSUMPTION"},
  "mmp_source_rate": {"low": 1, "nominal": 1, "high": 1, "unit": "a.u. (normalized)", "verified": "N", "source": "ASSUMPTION"},
  "E_thr_rel": {"low": 0.05, "nominal": 0.10, "high": 0.20, "unit": "fraction", "verified": "N", "source": "ASSUMPTION (design choice)"},
  "spread_target_um": {"low": 10, "nominal": 50, "high": 100, "unit": "um", "verified": "N", "source": "ASSUMPTION (design target)"},
  "spread_target_y_um": {"low": 5, "nominal": 25, "high": 50, "unit": "um", "verified": "N", "source": "ASSUMPTION (design target)"},
  "D_o2_free_um2_s": {"low": 240, "nominal": 1700, "high": 2700, "unit": "um^2/s", "verified": "P", "source": "https://pmc.ncbi.nlm.nih.gov/articles/PMC3638538 (candidate)"},
  "D_glucose_free_um2_s": {"low": 300, "nominal": 600, "high": 680, "unit": "um^2/s", "verified": "P", "source": "https://pmc.ncbi.nlm.nih.gov/articles/PMC3638538 (candidate)"},
  "r_glucose_nm": {"low": 0.30, "nominal": 0.36, "high": 0.45, "unit": "nm", "verified": "N", "source": "ASSUMPTION (consistent with Stokes-Einstein)"},
  "q_nutrient_demand": {"low": 6.7e-4, "nominal": 6.7e-3, "high": 6.7e-2, "unit": "mol m^-3 s^-1", "verified": "P", "source": "none verified (earlier arXiv 2606.04004 citation was wrong); per-cell rate and density are ASSUMPTIONS"},
  "cell_density_per_mm3": {"low": 1e4, "nominal": 1e5, "high": 1e6, "unit": "cells/mm^3", "verified": "N", "source": "ASSUMPTION"},
  "K_m_nutrient": {"low": 5e-4, "nominal": 1.3e-3, "high": 5e-3, "unit": "mol/m^3", "verified": "P", "source": "https://www.ncbi.nlm.nih.gov/pmc/articles/PMC4448765/ (Km = 1 mmHg; solubility conversion unverified)"},
  "nutrient_boundary_conc": {"low": 0.04, "nominal": 0.13, "high": 0.20, "unit": "mol/m^3", "verified": "N", "source": "ASSUMPTION"},
  "nutrient_crit_frac": {"low": 0.01, "nominal": 0.05, "high": 0.10, "unit": "fraction", "verified": "P", "source": "https://Www.wikipedia.org/wiki/Tumor_hypoxia (weak)"},
  "D_drug_free_um2_s": {"low": 400, "nominal": 600, "high": 700, "unit": "um^2/s", "verified": "N", "source": "ASSUMPTION (small molecule; antibody ~45-55)"},
  "r_drug_nm": {"low": 0.5, "nominal": 0.7, "high": 1.0, "unit": "nm", "verified": "N", "source": "ASSUMPTION (small molecule); antibody 4.7-5.5 nm, candidate https://pmc.ncbi.nlm.nih.gov/articles/PMC3010216/table/Tab1"},
  "K_bind_drug": {"low": 0, "nominal": 1, "high": 100, "unit": "dimensionless", "verified": "N", "source": "ASSUMPTION"},
  "drug_time_budget_s": {"low": 3600, "nominal": 86400, "high": 604800, "unit": "s", "verified": "N", "source": "ASSUMPTION (design choice)"},
  "eps_min": {"low": 0.5, "nominal": 0.7, "high": 0.9, "unit": "dimensionless", "verified": "N", "source": "ASSUMPTION"},
  "eps_max": {"low": 0.8, "nominal": 0.9, "high": 0.97, "unit": "dimensionless", "verified": "N", "source": "ASSUMPTION"},
  "bruggeman_exp": {"low": 1.5, "nominal": 1.5, "high": 2.0, "unit": "dimensionless", "verified": "P", "source": "https://doc.comsol.com/6.3/doc/com.comsol.help.fce/fce_ug_chemsptrans.08.157.html"},
  "mesh_size_nm": {"low": 3.4, "nominal": 7.4, "high": 16, "unit": "nm", "verified": "N", "source": "computed (kT/G)^(1/3); formula not confirmed"},
  "phi_polymer": {"low": 0.02, "nominal": 0.05, "high": 0.20, "unit": "volume fraction", "verified": "N", "source": "ASSUMPTION"},
  "G_min_kPa": {"low": 1, "nominal": 3, "high": 10, "unit": "kPa", "verified": "P", "source": "https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12734296/"},
  "G_max_kPa": {"low": 10, "nominal": 30, "high": 100, "unit": "kPa", "verified": "P", "source": "https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12734296/"},
  "rho_kg_m3": {"low": 1000, "nominal": 1020, "high": 1100, "unit": "kg/m^3", "verified": "N", "source": "ASSUMPTION (water-like)"},
  "nu_poisson": {"low": 0.45, "nominal": 0.5, "high": 0.5, "unit": "dimensionless", "verified": "N", "source": "ASSUMPTION (unused in scalar model)"},
  "tan_delta": {"low": 0.01, "nominal": 0.1, "high": 0.5, "unit": "dimensionless", "verified": "N", "source": "ASSUMPTION"},
  "eta_hydrogel_Pa_s": {"low": 0.02, "nominal": 0.2, "high": 2.0, "unit": "Pa s", "verified": "N", "source": "ASSUMPTION (derived from G tan_delta/omega)"},
  "k_perm_m2": {"low": 1e-18, "nominal": 1e-15, "high": 1e-12, "unit": "m^2", "verified": "P", "source": "https://pubs.rsc.org/en/content/articlehtml/2022/sm/d2sm01215d ; https://pmc.ncbi.nlm.nih.gov/articles/PMC4623072/table/Tab1"},
  "mu_fluid_Pa_s": {"low": 0.0007, "nominal": 0.00089, "high": 0.001, "unit": "Pa s", "verified": "P", "source": "standard water value, not web-checked"},
  "c_contrast_max": {"low": 1.5, "nominal": 5, "high": 100, "unit": "ratio", "verified": "P", "source": "https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12734296/ (1.5x single gel); photopatterning 10-240x snippets"},
  "k_cat_mmp": {"low": 1e-3, "nominal": 3.83e-2, "high": 7.25e-2, "unit": "1/s", "verified": "P", "source": "https://pmc.ncbi.nlm.nih.gov/articles/PMC6735613/table/i1552-5783-60-1-282-t02 (substrate unidentified)"},
  "K_M_mmp": {"low": 3.31, "nominal": 3.9, "high": 4.43, "unit": "uM", "verified": "P", "source": "https://pmc.ncbi.nlm.nih.gov/articles/PMC6735613/table/i1552-5783-60-1-282-t02 (substrate unidentified)"},
  "alpha_G": {"low": 1, "nominal": 1.5, "high": 2, "unit": "dimensionless", "verified": "N", "source": "ASSUMPTION"},
  "beta_pore": {"low": 0.33, "nominal": 0.33, "high": 0.5, "unit": "dimensionless", "verified": "N", "source": "ASSUMPTION (derived from mesh ~ G^-1/3)"},
  "X_floor": {"low": 0.01, "nominal": 0.02, "high": 0.05, "unit": "dimensionless", "verified": "N", "source": "ASSUMPTION (numerical)"},
  "enzyme_sink_per_cleavage": {"low": 0, "nominal": 0, "high": 0, "unit": "dimensionless", "verified": "N", "source": "ASSUMPTION (default 0)"}
}
```
