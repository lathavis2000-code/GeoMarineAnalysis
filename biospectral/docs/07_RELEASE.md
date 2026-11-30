# 07_RELEASE (Release verifier)

**Research simulation, not a medical device, parameters unverified.** Nothing here shows that anything works on cancer. Wording rule observed: "we could not find prior work combining Laplacian-eigenvalue scaffold design with cancer-cell migration" (a search statement, not a claim about the literature). Nothing was committed or pushed by the verifier.

## 1. Verification checklist

| # | check | result | evidence |
|---|---|---|---|
| 1 | Full pytest re-run | PASS with one KNOWN, EXPLAINED failure | `cd biospectral && python -m pytest -q` : **139 passed, 1 failed in 195 s** (verifier's own run; matches 06_FIX_LOG) |
| 1a | The one red test is a correct statement of a false scientific fact | CONFIRMED | `test_stage2_ipr_ratio_vs_equal_volume_random_not_just_median` asserts that 0% of 20 random smooth baselines reach the optimised kappa=100 IPR. Observed 25% (5 of 20; best 33.2 vs optimised 22.86). The optimiser, under the 1% eigenvalue constraint, converges to IPR 22.7-23.0 across soft-island variants (06 D5), so this is a property of the constrained problem, not a code bug. Test left unedited, not skipped, not xfailed. The software reports it: kappa=100 `localized_claim_valid=False`. |
| 2 | Fixer test edit `test_cap_mutation_after_construction_caught` | PASS (legitimate, strengthened) | Old body assigned `m.pore_cap_um = 10.0` and expected success, which contradicts the requirement of an immutable cap. New body requires the assignment to raise, checks the cap unchanged, keeps `pore_size <= d - margin`, and adds a forced-bypass (`object.__setattr__`) check that `pore_size` still raises. No threshold touched; strictly more assertions. |
| 2 | Fixer test edit `test_stage1b_csv_recompute` | PASS with a minor caveat | Hard-coded `w.sum() == 26` became `== summary["window_all"]["n_window"]`. The structural check (`cond == in_window`, recomputed from raw CSV columns) is unchanged, and the change was forced by the D4 definition change. Caveat: the count is now compared to a saved file rather than a constant. Verifier cross-check: summary says 19 and 19 of 2000 is what the docs now quote. It is a mild weakening of a pin, not of a scientific criterion. |
| 2 | Fixer numerics change in `degradation.py` | PASS | Mass change computed as `sum(1 - X) h^2` instead of `X0_mass - X.sum() h^2`. Identical mathematically because X starts as `np.ones_like(s)`. Avoids cancellation; ledger relative difference 4.4e-15. Minor cleanliness note: variable `X0_mass` is now unused and the form silently assumes X0 = 1. |
| 3 | Headline numbers vs saved results | PASS (see 2) | all values below match `results/*/summary.json` |
| 3a | Superseded numbers still quoted | FLAG | `docs/04_BUILD_NOTES.md` (0.02%/0.21%, 26/2000, 875 s) already carries a SUPERSEDED banner. `docs/05_TEST_REPORT.md` quotes pre-fix numbers (5.19%, 26/2000, 131/9); the verifier added a SUPERSEDED banner. `docs/01_PLAN.md` and `02_DESIGN.md` contain no stale result numbers (grep). |
| 4 | Literature claims | PARTIAL (see 3) | 2 mis-cited arXiv items found, 1 unsupported claim in 00_CONTEXT, several unverified |
| 5 | Wording rules | PASS | grep of README and 07 for novel/first/proven/treatment finds only negations or the phrase "not a medical device"; docs 00-06 use "could not find prior work" |
| 6 | Not committed or pushed | PASS | verifier ran no git write commands |

## 2. Headline numbers cross-checked against saved results

| item | value in results | notes |
|---|---|---|
| Stage 1 targets | Rx 63.18, Ry 40.44 um | `results/stage1/summary.json` |
| Stage 1 reach error by grid | N=80 2.43%, 160 1.80%, 320 1.71%, 640 1.62% (max axis); converged 1.6% | successive changes 0.61%, 0.09%, 0.09%; criterion 5% PASS |
| Stage 1 uniform baseline | best uniform error 21.95% at s=0.491 | margin over 20% criterion is 1.95 points |
| Stage 1b window | 19 / 2000 admissible = 0.95%, CI 0.6-1.4%; thin L=400 um scaffold 133/2000 = 6.65% | 634 squeeze failures, 1865 viability failures; binding constraint viability |
| Stage 1b reduced vs 2D | R error <= 0.5% in sampled rows, nutrient fraction difference 0.01 | uniform fields only |
| Stage 2 kappa=3 | IPR 3.75, `localized_claim_valid` False | beats random (max 2.6) but below the absolute IPR threshold of 6 |
| Stage 2 kappa=10 | IPR 6.97, valid True | best random 3.02 smooth, 3.27 blocks |
| Stage 2 kappa=100 | IPR 22.86, valid False | 25% smooth and 5% block baselines >= optimised; best random 33.2 and 27.0; localised-vs-median-only would be True |
| Stage 2 4N check | max eigenvalue error 0.55%, 0.35%, 0.41% (kappa 3, 10, 100); IPR within 1.1% | |
| Scale check | f_11 numeric 2236.01 Hz vs analytic 2236.07 Hz (2.5e-5) at G=10 kPa, L=1 mm | zeta 0.14 at eta=0.2 Pa s, 1.39 at 2 Pa s |
| Stage 3 | breach at 925 s (feedback on), 905 s (off); ledger 4.4e-15; dt-halving 0.13% | sweep range 338 s to 9019 s over source rate and binding; fast corner 88 s |

## 3. Literature verification

Method: web search plus page fetch from this session. Hosts pmc.ncbi.nlm.nih.gov and rupress.org did not resolve from this session (network allowlist), so those sources were checked only through search-result text, not by reading the paper.

Status codes: VERIFIED = bibliographic record and the specific claim seen in a fetched page or search excerpt this session; PARTIAL = existence confirmed, specific number not confirmed; UNVERIFIED = not checked or could not be found; MISCITED = real item that does not support the claim it was cited for.

| # | source | URL | status | what was seen |
|---|---|---|---|---|
| 1 | Heyden and Ortiz, "Oncotripsy: Targeting cancer cells selectively via resonant harmonic excitation", arXiv 1512.03320 | https://arxiv.org/abs/1512.03320 | VERIFIED (existence and claim); no frequency number on abstract page | Theory/simulation: modal analysis finds a spectral gap between healthy and cancerous cell frequencies. The 80 kHz figure was not seen by this verifier and stays UNVERIFIED. |
| 2 | Schibber, Mittelstein, Gharib, Shapiro, Lee, Ortiz, "A Dynamical Model of Oncotripsy by Mechanical Cell Fatigue: Selective Cancer Cell Ablation by LIPUS", arXiv 1911.12407 | https://arxiv.org/abs/1911.12407 | VERIFIED. arXiv page lists related DOI 10.1098/rspa.2019.0692, so the published version is probably in Proc. R. Soc. A; journal ref not seen on the page | Models trends in experiments on cells in suspension. Note: authors are Schibber et al. with Ortiz as last author; it is not a Heyden-Ortiz paper (00_CONTEXT calls it a follow-up, acceptable, but do not attribute authorship to Heyden). |
| 3 | Mittelstein et al., "Selective ablation of cancer cells with low intensity pulsed ultrasound", Appl. Phys. Lett. 2020, DOI 10.1063/1.5128627 | https://authors.library.caltech.edu/records/tnhgj-me123 | VERIFIED (existence, DOI, 0.5-0.67 MHz, >20 ms pulses, cells in suspension). Volume/article number (116, 013701) not confirmed from results | Press text: standing waves and cavitation necessary but not sufficient; less effective in solid gels. Source for the "less effective in gels" statement is press coverage (e.g. https://bbe.caltech.edu/news/ultrasound-can-selectively-kill-cancer-cells), not the paper itself. |
| 4 | Micalet, Moeendarbary, Cheema, "3D In Vitro Models for Investigating the Role of Stiffness in Cancer Invasion", ACS Biomater. Sci. Eng., DOI 10.1021/acsbiomaterials.0c01530 | https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10336749/ | VERIFIED via search excerpt (64% promote, 36% opposite; epithelial cancers, 3D in vitro). Dates inconsistent: online 2021, print volume 9(7):3729-3741 appears to be 2023; cite as "2021 (online)". 03_PARAMETERS gives PubMed 34081437, not re-checked | Authors attribute spread to unseparated stiffness and porosity. |
| 5 | Wolf et al., "Physical limits of cell migration...", J Cell Biol 201(7):1069-1084, 2013 | https://rupress.org/jcb/article/201/7/1069/37186/Physical-limits-of-cell-migration-Control-by-ECM | VERIFIED via search excerpt (PMID 23798731): MMP-independent migration arrests at about 10% of nuclear cross-section; residual migration under confinement depends on MMP cleavage and actomyosin force | Supports "small pores need proteases". Does NOT give a single 3-5 um squeeze threshold. |
| 6 | Squeeze threshold "~3-5 um" (00_CONTEXT) | none | UNVERIFIED as a number | Wolf gives an area criterion (about 7 um^2 for tumour cells), 03 gives 2.5-3 um as evidence-based. Stays a swept range 2-7 um. |
| 7 | arXiv 2509.12413 (cited for D_mmp low end 0.8 um^2/s) | https://arxiv.org/abs/2509.12413 | UNVERIFIED | Abstract fetched mentions matrix-degrading enzymes but no diffusion coefficient. Treat the 0.8 um^2/s as an assumption. |
| 8 | arXiv 2606.04004 (cited for 6.7e-17 mol/cell/s O2 consumption, "Wagner et al. 2011") | https://arxiv.org/abs/2606.04004 | MISCITED / UNVERIFIED | The paper is Albanese, Chiari, Delitala on oxygenation and radiotherapy protocols; the abstract gives no per-cell consumption rate and no Wagner attribution seen. Replace with a primary source. |
| 9 | arXiv 2606.18028 (cited for Bruggeman exponent) | https://arxiv.org/abs/2606.18028 | MISCITED | Paper is on ion-exchange membrane modelling (Lettner, Schwab, Horstmann); abstract does not mention tortuosity or Bruggeman. Remove. The COMSOL documentation link in 03 is still a lead only. |
| 10 | Remaining 03_PARAMETERS URLs (PMC3638538, PMC3071535, PMC4448765, PMC6735613, PMC3010216, PMC4623072, PMC12734296, PMC8207502, PMC3541683, RSC d2sm01215d, par.nsf.gov 10125375, Wikipedia hypoxia, COMSOL, nrc.2016.42) | as listed in 03_PARAMETERS.md | UNVERIFIED | Not opened by this verifier (PMC unreachable). 03 itself labels them "candidate". Do not cite them as support until read. |
| 11 | "selectivity weaker than predicted" (00_CONTEXT) | none | UNSUPPORTED | No source found by Biochemist or verifier; the only related text is that the effect is weaker in solid gels. Reword or remove. |
| 12 | "binding slows molecules by orders of magnitude" | none | UNSUPPORTED quantitatively | Mechanism qualitative only. |
| 13 | "Cell-scale rhythms 0.1-100 Hz" | none | UNVERIFIED | Framing assumption. |
| 14 | "No prior work combining Laplacian-eigenvalue scaffold design with cancer migration" | none | NOT RE-SEARCHED to exhaustion | Phrase only as "we could not find prior work". |

## 4. Limitations

Passive barrier only; scalar anti-plane model (not full elasticity); homogenised pores (nm mesh and um pores not resolved); no active cell remodelling; no biology validation of any kind. 46 catalogued parameters: 30 are labelled assumptions, 16 are partial, none verified at full-text level; stage 1b flags 24 as unverified inputs. Squeeze threshold, MMP decay, binding constants, viscosity, k_cat substrate and cell density are the dominant unverified drivers. Window fractions are fractions of an unverified parameter box with an arbitrary 50 um target. Stage 1b pore size does not enter transport (decoupled by construction). Stage 1b reduction validated on uniform fields only. Stage 2 localisation is a single soft island, valid only at kappa=10; at kappa=100 random disorder matches or beats it. Stage 3 times are not physical predictions. Stage 1b sensitivity panel is a rank correlation, not a global sensitivity analysis. The (kT/G)^(1/3) mesh relation is unconfirmed. Stage 1 uniform-baseline margin (21.95% vs 20%) is thin. Oncotripsy-type resonance evidence is theory plus cells in suspension and does not apply to a gel scaffold without further evidence.

## 5. Reproduction commands

```
cd /home/user/GeoMarineAnalysis/biospectral
python -m pytest -q                       # expect: 139 passed, 1 failed (known, see section 1a), about 3-4 min
python -m pytest -q tests/test_adv_results.py -k "ipr_ratio_vs_equal_volume" -s   # prints the 0.25 fraction
PYTHONPATH=src python -m bsp.cli stage1  --out results   # about minutes
PYTHONPATH=src python -m bsp.cli stage1b --out results
PYTHONPATH=src python -m bsp.cli stage2  --out results   # about 47 min on the reference machine
PYTHONPATH=src python -m bsp.cli scale   --out results
PYTHONPATH=src python -m bsp.cli stage3  --out results
PYTHONPATH=src python -m bsp.cli all --quick --out /tmp/bsp_smoke   # smoke run
```
Versions used for saved results: python 3.13, numpy 2.5.3, scipy 1.18.1, matplotlib 3.11.2 (`results/*/run_meta.json`). `PYTHONPATH=src` follows `tests/conftest.py`, which adds `src` to the path; the `--out` flag is as defined in `src/bsp/cli.py`. The exact CLI invocation was not re-run by the verifier beyond the pytest CLI smoke tests, which pass.

## 6. Recommendation

**GO, conditional**, for sharing as a research-simulation prototype and honest negative/partial-result exploration, provided that:
1. README.md and this file travel with the code and the "not a medical device / no statement about cancer efficacy" label stays on figures.
2. The red test is explained as in section 1a (it is, in README and 06) and not hidden.
3. The two mis-cited arXiv entries (2606.04004, 2606.18028) and the unsupported "selectivity weaker than predicted" line in 00_CONTEXT.md are corrected before any citation list is published (verifier did not edit these files; 03_PARAMETERS.md and 00_CONTEXT.md still contain them).

NO-GO for any use that implies biological or clinical relevance, for quoting the stage 1b window fraction or stage 3 times as predictions, and for claiming localisation at kappa=100.
