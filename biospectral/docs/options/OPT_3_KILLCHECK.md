# OPT 3 kill-check: squeeze-aware antibacterial barrier

Research simulation, order-of-magnitude only, not a medical device. Date 2026-11-30. Effort: well under the 2-day budget. All literature items are search snippets only (no full texts read). Items marked **[U]** are unverified assumptions (textbook/memory values or sweeps), not sourced here.

## 1. Verdict table

| ID | Kill criterion | Verdict | One-line reason |
|---|---|---|---|
| K1 | A simple dense thin skin with pore < ~0.2-0.4 um already meets blocking AND O2/MVTR with margin | **KILLED for the dry-gas-pore regime; INCONCLUSIVE for wet pores** | Dry pores: O2 flux 7e-3 to 5 mol/m2/s and MVTR 2.8e3 to 3.7e4 g/m2/d across the whole sweep, i.e. >=3-4 orders above any plausible O2 demand and >=0.5x to 7x the 5000 g/m2/d exudate-scale target even at the worst corner. Wet pores: flux 5e-8 to 2e-5 mol/m2/s is set by porosity x thickness and is independent of pore radius, so there is no pore-size trade-off to optimise. |
| K2 | Grow-through time < wear time (1-7 d) for any pore size that admits useful O2 flux | **SURVIVES, but reframed** | If a connected path of passable pores exists, traversal takes ~0.1-3 d (exponential-column model) up to 1-60 d (single-file model); timing is not what protects. Protection is existence of a path (tail statistics of the pore-size distribution). Pores with d50 <= ~0.15-0.2 um and CV <= 0.2 give essentially no passable path while O2/MVTR are unchanged, so a barrier-compatible size exists. The problem is a defect-tail problem, not a time-to-breach problem. |
| K3 | A graded pore field changes the Pareto frontier vs uniform | **KILLED as a "pore-field optimisation" claim; weak residual** | Pore-size grading itself gives no gain in wet flux. Differences vs uniform come only from (i) thickness/porosity profile under a mechanical minimum thickness (dry flux 2-5x, irrelevant given the 10^3-10^6x margin) and (ii) stacking two tight layers to decorrelate defects (up to ~4.5x wet flux at S<=1e-6 for CV=0.3; this is classical cascade filtration). |

**Go/no-go: NO-GO for building the squeeze-aware pore-field optimisation prototype as framed.** Confidence about 75%. The narrow residual that survives (a tail/defect-statistics model for how pore-size CV, thickness and layer stacking set the probability of a bacterial through-path, validated by a cheap grow-through test) is a 3-5 day analytic/MC study, not a 25-35 day inverse-design build. Do not spend the S1 adjoint effort on it.

## 2. K1 details (script `k1_transport.py`)

Model: effective diffusivity D_eff = (eps/tau) D_pore. Dry gas-filled pores use Bosanquet D_pore = 1/(1/D_m + 1/D_K), D_K = (2r/3) sqrt(8RT/(pi M)), D_m(O2 in air) = 2.0e-5, D_m(H2O in air) = 2.5e-5 m2/s **[U, textbook]**. Wet pores use dissolved O2, D = 2.6e-9 m2/s, c = 0.2 mol/m3 at 37 C air-saturated **[U, textbook]**, times a Renkin hindrance factor (formula coefficients from memory **[U]**; a search confirmed only the (1-lambda)^2 partition term and Renkin 1954 / Beck-Schultz 1972 as origin). Hindrance is irrelevant here: O2/H2O radius ~0.17 nm vs pore radius 50-400 nm gives lambda ~1e-3, hindrance 0.986-0.998. (Renkin hindrance matters for bacteria/large solutes, not gases.) Sweep: L = 10, 30, 100 um; eps = 0.05, 0.2, 0.5; r = 0.05, 0.1, 0.2, 0.4 um; tau = 1.5, 3, 5 (108 combinations). MVTR: driving force 35 g/m3 (saturation at 37 C is about 44 g/m3 **[U]**), membrane in series with an external air boundary layer of 1-5 mm.

| Quantity | Range over sweep (min / median / max) |
|---|---|
| O2 flux, dry pores [mol/m2/s] | 0.0071 / 0.21 / 4.7 |
| O2 flux, wet pores [mol/m2/s] | 5.1e-8 / 8.6e-7 / 1.7e-5 |
| MVTR, 5 mm external BL [g/m2/d] | 2.8e3 / 1.3e4 / 1.5e4 |
| MVTR, 2 mm external BL [g/m2/d] | 3.1e3 / 2.7e4 / 3.7e4 |

Pore-radius dependence (medians): wet O2 flux 8.55e-7 (r=0.05 um) to 8.65e-7 (r=0.4 um); dry O2 flux 0.12 to 0.24; MVTR 1.19e4 to 1.33e4. That is, over 0.05-0.4 um, pore size changes flux by <2x, while eps/L/tau change it by 10^2-10^3. This repeats our earlier "pore size did not affect transport" finding for a different reason (porosity and path length dominate, not gel mesh).

Requirements used (all weakly sourced):
- O2 demand: Q x h with Q = 1e-4 to 1e-2 mol/m3/s and h = 0.2-2 mm gives 2e-8 to 2e-5 mol/m2/s; central 2.6e-6 (based on whole-body average 3.5 mL O2/kg/min **[U, memory]**). This is an upper bound on what topical O2 must supply, since blood supplies most. Snippet-only: reviews cite 30 mmHg for cell division and <20 mmHg anaerobic shift, and pO2 ~50 mmHg at 3-4 mm depth in air-exposed wounds (PubMed 20394633 and PMC reviews, snippet only). The search found no quantitative wound-bed consumption rates.
- MVTR: EN 13726 is a test-method standard; the search did NOT confirm any prescribed target range (the "2000-3000" intact-skin figure could not be verified). Product figures seen in snippets: foam dressings 80-1620 g/m2/24 h upright; one patent suggests >=500. https://evs.ee/en/evs-en-13726-2023 (snippet). I used 500-5000 g/m2/d as a sweep **[U]**. Exudate-scale demand likewise **[U]**.
- Reference: an uncovered wound with a 0.1-1 mm water film passes 5e-7 to 5e-6 mol/m2/s. Wet-pore membranes (5e-8 to 2e-5) sit in the same band: a wet thick/low-porosity skin can be worse than no dressing; a thin high-porosity one is comparable. That is the only regime where there is a non-trivial constraint, and in it the lever is eps and L, not pore size.
- Fraction of sweep with dry O2 flux >=10x central demand: 100%. Wet O2 flux >=1x demand: 26%; >=10x: 0%. MVTR >=2000: 100%; >=5000: 95%.
- Hydrophobic dry pores stay dry: Laplace entry pressure 0.9-9.5 bar for r = 0.4-0.05 um (gamma 0.05-0.07 N/m, theta 110 deg **[U]**). Exudate proteins/surfactants and hydrophilic coatings lower this, so the wet-pore case may be the real operating state for hydrophilic skins. Which regime applies is the key unverified question. Note a dense polymer (PU) film transmits vapour by solution-diffusion, not pores; this analysis covers porous skins only.

Verdict reasoning: where a dry skin works, margin is >=3 orders for O2 and about 1x-7x for the heaviest MVTR corner; no trade-off for the optimiser to resolve. Where pores are wet, flux is flat in pore size.

## 3. K2 details (script `k2_growthrough.py`)

Squeeze thresholds (snippets from the Option 3 report, not re-verified): E. coli (0.8 um wide) crossed 0.4 um channels by growth; S. aureus ~65% of width; B. subtilis failed below 0.75 um. Sweep w_c = 0.3, 0.4, 0.52, 0.65, 0.75 um. Pore widths log-normal, CV = 0.1, 0.2, 0.3, 0.5 (sigma = sqrt(ln(1+CV^2))). Challenge density 1e4-1e8 cells/cm2 **[U]**, dressing area 10 cm2 **[U]**. Expected number of seeds S = rho A eps p_pass.

(a) Straight-through pores (track-etched-like; conservative for the barrier). log10 S at rho = 1e6, eps = 0.2 (S<1e-3 means blocked):

| w_c = 0.40 um | CV 0.1 | CV 0.2 | CV 0.3 | CV 0.5 |
|---|---|---|---|---|
| d50 = 0.10 | -37 | -5.6 | +0.4 | +3.5 |
| d50 = 0.15 | -16 | -0.1 | +2.9 | +4.6 |
| d50 = 0.20 | -5.4 | +2.7 | +4.3 | +5.2 |
| d50 = 0.30 | +3.6 | +5.2 | +5.5 | +5.7 |

Key: the controlling variable is the tail of the pore-size distribution (CV and d50/w_c ratio), not the mean. A nominal "0.2 um" membrane with CV 0.3 contains ~1 um pores among 1e9 pores/cm2 (log-normal extrapolation, **[U]** real tails are usually truncated by manufacturing, but rated membranes are known to be penetrated: snippets from the PDA Journal report B. diminuta passing 0.45 um filters, consistent penetration of 0.2/0.22 um-rated filters by some organisms at 18-24 h challenges, and size shrinkage of B. diminuta in nutrient-poor media; a strain misidentification caveat applies to the H. pseudoflava result. https://journal.pda.org/content/55/2/65.full.pdf (snippet)).

(b) Layered 3D pore network (independent segments, 1 um long, 50 um thick, 5 neighbours/layer), Monte Carlo on 150-200 lattice, extrapolated below percolation threshold (rough). Directed-percolation threshold for this lattice is p_c ~ 0.2 (fraction of top sites connected at n=100: 1.5e-1 at p=0.3, 0 below ~0.2). So a network skin blocks if the passable-segment probability p stays below ~0.2, meaning d50/w_c <~ 0.75 at CV 0.3. Network log10 S (w_c = 0.4, L = 50 um): d50 0.15-0.2 all CV <= 0.3: <= -16 to -99; d50 0.3, CV 0.3: -3; d50 0.3, CV 0.5: +5; d50 0.4: +6. Independent segments over-estimate blocking (real pores are correlated along their length), so truth lies between (a) and (b). Not a validated model; 3D tortuous fibrous mats are not captured.

(c) Timing, if a path exists (cell length 2 um, tortuosity 1.5, lag 2-8 h, doubling time 0.5-2 h with 1-5x nutrient slowdown **[U]**). Model A (exponentially growing column, t = lag + td log2(Lp/l0)): 0.14-3.4 days across L = 10-200 um. Model B (single-file, t = lag + td Lp/l0, pessimistic for the bacterium): 0.24-63 days; for L = 50 um: 0.9-16 days. Both are crude; neither includes nutrient depletion by the colony, adhesion, host defences or pressure-driven squeeze. Verdict: grow-through time overlaps the 1-7 day wear window, so timing alone cannot be relied on; barrier function must come from exclusion (no passable path), which a sufficiently small d50/low-CV skin achieves with no loss of O2/MVTR (K1). This is why K2 is not killed, but also why optimisation reduces to "keep the extreme tail below w_c".

Dependence on unverified inputs: results (a)-(b) depend strongly on w_c (snippet-only), the log-normal tail assumption, challenge density and area; (c) on td, lag, nutrient limitation. Sensitivity: shifting w_c from 0.3 to 0.75 um moves the blocking boundary by a factor ~2.5 in d50 and tens of orders in log10 S for CV 0.1-0.2, i.e. w_c is the top sensitivity, then CV.

## 4. K3 details (script `k3_graded.py`)

Toy: layer 1 (skin: d1, L1 >= 5 um, eps1 <= 0.5) over layer 2 (support), flux from series resistance (wet and dry), blocking from the straight-pore tail model (layer 1 sets S). Random search 40000 designs per case, Pareto of (log10 S, flux). Three families: uniform (single layer), graded (tight skin + open support, eps capped 0.5 for fairness), stacked (two tight layers; second layer must contain a passable pore within lateral reach Z = 10, toy). Best wet O2 flux [mol/m2/s] at log10 S <= -6:

| Case (CV, w_c, thickness rule) | uniform | graded | stacked |
|---|---|---|---|
| 0.2, 0.40, free (>=5 um) | 1.7e-5 | 1.4e-5 | 8.6e-6 |
| 0.2, 0.40, total >=100 um | 8.6e-7 | 8.6e-7 | 8.6e-7 |
| 0.3, 0.40, free | 3.1e-6 | 3.5e-6 | 8.6e-6 |
| 0.3, 0.40, total >=100 um | 1.9e-7 | 5.2e-7 | 8.6e-7 |
| 0.3, 0.65, free | 1.7e-5 | 1.4e-5 | 8.6e-6 |
| 0.3, 0.65, total >=100 um | 8.2e-7 | 8.6e-7 | 8.6e-7 |

Wet flux with graded vs uniform is within random-search noise in four of six cases, because wet flux does not depend on pore size. Gains appear only for CV 0.3 at tight targets (graded 1.1-2.7x, stacked up to 2.8-4.5x), via thickness or defect decorrelation. Dry O2 flux at S<=1e-6 under the 100 um mechanical rule: graded 2-5x uniform (e.g. 0.09 vs 0.016), but absolute values (>=0.016 mol/m2/s) exceed demand by >=3 orders. A first run of the script had an artifact (support porosity cap 0.9 vs 0.5, skin min 2 um) that inflated graded gains to ~1.8x; it was corrected in the script as committed in the scratchpad. Caveat: toy treats pore size and porosity as independent; real membranes couple them.

## 5. Sensitivity summary and unverified inputs

- Highest sensitivity: w_c (snippet-only, conditions differ from dressings), pore-size CV/tail shape, wet vs dry state of pores. Moderate: eps, L, tau (all matter for flux, not for blocking).
- Unverified: all O2 and MVTR requirement bands, wound-bed consumption, exudate rate, challenge density, bacterial td/lag/nutrient slowdown, D and solubility values (textbook), Renkin polynomial, contact angle/surface tension.
- Not checked: edge/seam leakage, pore swelling when wet, adhesive failure, host-driven pressure (the Option 3 risk list's first item). These would only make a nominal pore-size optimiser less relevant.
- The "no tradeoff" finding rests on thin porous skins with 5-50% porosity and gas-filled pores. A wet or hydrogel-dominated dressing is flat in pore size (consistent with the earlier finding), so the answer is no different there.

## 6. Reproduce

Scripts (numpy only, Python 3, seeds fixed; run time under about 1 minute each):
```
cd /tmp/claude-0/-home-user-GeoMarineAnalysis/5be1362a-3052-58c8-ab69-ae3adc068b39/scratchpad
python3 k1_transport.py
python3 k2_growthrough.py
python3 k3_graded.py
```
Files: `/tmp/claude-0/-home-user-GeoMarineAnalysis/5be1362a-3052-58c8-ab69-ae3adc068b39/scratchpad/k1_transport.py`, `.../k2_growthrough.py`, `.../k3_graded.py`. The scratchpad can be cleared; copy them to a durable location if kept. Nothing under biospectral/src or tests was changed; nothing was committed.

Literature checks this session (snippets only): EN 13726:2023 is a test-method standard with no confirmed MVTR target (https://evs.ee/en/evs-en-13726-2023); wound oxygen thresholds (https://pubmed.ncbi.nlm.nih.gov/20394633/); sterilizing-filter penetration history (https://journal.pda.org/content/55/2/65.full.pdf); Renkin 1954 / Beck-Schultz 1972 (via imagwiki/NIBIB and deepblue.lib.umich.edu result pages, polynomial not shown). The 2025 papers in OPT_3_antibacterial.md were not re-checked.

## 7. Recommendation

No-go for the squeeze-aware pore-field optimiser. If anything is pursued, do (a) a 3-5 day tail-statistics/stack-of-layers study using the K2 model with measured pore-size distributions (SEM/porometry) and (b) the cheap membrane grow-through challenge in OPT_3 section 6 to measure w_c under dressing-like conditions and test whether defects/seams dominate. Only if the experiment shows that real membranes at 0.2-0.45 um rating are penetrated through distribution tails would a stochastic tail model be worth building; that is a different, smaller product than the S1 inverse-design toolkit.
